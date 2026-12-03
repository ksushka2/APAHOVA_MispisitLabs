from urllib.parse import urlencode
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse
from django.db import connection
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .course_catalog import COURSE_CATALOG, active_courses
from .forms import RegistrationForm, RequestReviewForm, StudentRequestForm
from .models import Notification, StudentRequest


PRODUCT_NAME = "IT-Школа"
VERSION = "0.0.7"
DENIALS = {
    "age_mismatch": (
        "Возраст не подходит для курса",
        "Возраст ребёнка выходит за диапазон выбранного курса. Заявка не сохранена. Выберите подходящее направление и отправьте форму снова.", 422,
    ),
    "foreign_request": (
        "Нет доступа к заявке",
        "Эта заявка не принадлежит вашей учётной записи. Данные не предоставлены.", 403,
    ),
    "not_found": (
        "Заявка не найдена",
        "Заявки с таким номером нет. Вернитесь к списку и выберите существующую запись.", 404,
    ),
}


def _safe_next(request):
    target = request.POST.get("next") or request.GET.get("next") or reverse("request_list")
    return target if url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ) else reverse("request_list")


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("request_list")
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect(_safe_next(request))
    return _page(request, "register", "register", form=form, next=_safe_next(request),
                 status=400 if request.method == "POST" else 200)


@require_GET
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"status": "ok", "version": VERSION})


def _page(request, template, active_nav, *, status=200, **context):
    return render(request, f"core/{template}.html", {
        "product_name": PRODUCT_NAME, "version": VERSION, "active_nav": active_nav, **context,
    }, status=status)


def _deny(reason):
    return redirect(f"{reverse('access_denied')}?{urlencode({'reason': reason})}")


@require_GET
def home(request):
    by_name = {course.name: course for course in active_courses()}
    cards = [{**item, "course": by_name.get(item["name"])} for item in COURSE_CATALOG]
    return _page(request, "home", "home", course_cards=cards)


@require_GET
@login_required
def request_list(request):
    items = StudentRequest.objects.select_related("course").order_by("-pk")
    if not request.user.is_staff:
        items = items.filter(owner=request.user)
    return _page(request, "request_list", "list", requests=items, is_staff=request.user.is_staff)


@require_http_methods(["GET", "POST"])
@login_required
def request_create(request):
    form = StudentRequestForm(
        request.POST if request.method == "POST" else None,
        initial={"course": request.GET.get("course"), "parent_email": request.user.email},
    )
    if request.method == "POST" and form.is_valid():
        record = form.save(commit=False)
        if not record.course.min_age <= record.child_age <= record.course.max_age:
            return _deny("age_mismatch")
        # Временное уникальное значение нужно только внутри транзакции.
        # Окончательный номер строится по выданному PostgreSQL id.
        record.public_number = f"TMP-{uuid4().hex[:12]}"
        record.owner = request.user
        with transaction.atomic():
            record.save()
            record.public_number = f"{record.pk:03d}"
            record.save(update_fields=["public_number"])
            Notification.objects.create(
                request=record,
                event_type=Notification.EventType.REQUEST_CREATED,
                message=f"Поступила заявка {record.public_number} на курс «{record.course.name}».",
            )
        return redirect("request_detail", pk=record.pk)
    return _page(request, "request_form", "new", form=form,
                 status=400 if request.method == "POST" else 200)


@require_GET
@login_required
def request_detail(request, pk):
    record = StudentRequest.objects.select_related("course", "owner", "reviewed_by").filter(pk=pk).first()
    if record is None:
        return _deny("not_found")
    if not request.user.is_staff and record.owner_id != request.user.pk:
        return _deny("foreign_request")
    return _page(request, "request_detail", "list", item=record, is_staff=request.user.is_staff)


@require_http_methods(["GET", "POST"])
@login_required
def request_review(request, pk):
    if not request.user.is_staff:
        return _page(request, "access_denied", "denied", status=403,
                     reason_title="Действие доступно администратору",
                     detail="Родитель может просматривать свои заявки и ответы. Изменение статуса доступно сотруднику.",
                     is_demo=False)
    if request.method == "POST":
        with transaction.atomic():
            record = get_object_or_404(StudentRequest.objects.select_for_update(), pk=pk)
            form = RequestReviewForm(request.POST, instance=record)
            if form.is_valid():
                record = form.save(commit=False)
                record.reviewed_at = timezone.now()
                record.reviewed_by = request.user
                record.save(update_fields=["review_status", "staff_reply", "reviewed_at", "reviewed_by"])
                messages.success(request, "Статус и ответ сохранены.")
                return redirect("request_detail", pk=pk)
    else:
        record = get_object_or_404(StudentRequest, pk=pk)
        form = RequestReviewForm(instance=record)
    return _page(request, "request_review", "list", item=record, form=form,
                 status=400 if request.method == "POST" else 200)


@require_GET
@login_required
def notification_list(request):
    items = Notification.objects.select_related("request")
    if not request.user.is_staff:
        items = items.filter(request__owner=request.user)
    return _page(
        request, "notification_list", "notifications", notifications=items,
        has_pending=items.filter(status=Notification.Status.NEW).exists(),
        mailpit_url=settings.MAILPIT_URL if request.user.is_staff else None,
    )


@require_GET
def access_denied(request):
    reason = request.GET.get("reason", "")
    denial = DENIALS.get(reason)
    title, detail, status = denial or (
        "Как проверить отказ",
        "Откройте форму и укажите возраст, который не входит в диапазон курса. Например, выберите Scratch и укажите 12 лет. Новая запись не появится в списке.", 200,
    )
    return _page(request, "access_denied", "denied", status=status,
                 reason_title=title, detail=detail, reason_code=reason, is_demo=denial is None)



@require_GET
def dashboard(request):
    # Прежние ссылки ведут на главную, отдельной страницы больше нет.
    return redirect("home")
