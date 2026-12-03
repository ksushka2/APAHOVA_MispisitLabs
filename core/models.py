from django.db import models
from django.conf import settings

class Course(models.Model):
    name = models.CharField(max_length=255, verbose_name="Название курса")
    min_age = models.IntegerField(verbose_name="Минимальный возраст")
    max_age = models.IntegerField(verbose_name="Максимальный возраст")

    def __str__(self):
        return self.name

class StudentRequest(models.Model):
    class ReviewStatus(models.TextChoices):
        NEW = "new", "Новая"
        IN_REVIEW = "in_review", "На рассмотрении"
        REVIEWED = "reviewed", "Рассмотрена"

    public_number = models.CharField(max_length=20, unique=True, verbose_name="Номер заявки")
    child_full_name = models.CharField(max_length=255, verbose_name="ФИО ребенка")
    child_age = models.IntegerField(verbose_name="Возраст ребенка")
    parent_full_name = models.CharField(max_length=255, verbose_name="ФИО родителя")
    parent_phone = models.CharField(max_length=50, verbose_name="Телефон родителя")
    parent_email = models.CharField(max_length=254, verbose_name="Email родителя")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, verbose_name="Выбранный курс")
    comment = models.CharField(max_length=500, blank=True, default="Не указан", verbose_name="Комментарий")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="school_requests", verbose_name="Владелец заявки",
    )
    review_status = models.CharField(
        max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.NEW,
        verbose_name="Статус рассмотрения",
    )
    staff_reply = models.CharField(max_length=2000, blank=True, default="", verbose_name="Ответ администратора")
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="Время изменения ответа")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="reviewed_school_requests", verbose_name="Ответил",
    )

    def __str__(self):
        return f"{self.public_number} - {self.child_full_name}"


class Notification(models.Model):
    class EventType(models.TextChoices):
        REQUEST_CREATED = "request_created", "Создана заявка"

    class Status(models.TextChoices):
        NEW = "new", "Новое"
        SENT = "sent", "Отправлено"

    request = models.ForeignKey(
        StudentRequest, on_delete=models.PROTECT, related_name="notifications",
        verbose_name="Заявка",
    )
    event_type = models.CharField(max_length=32, choices=EventType.choices)
    message = models.CharField(max_length=512, verbose_name="Сообщение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Время")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)

    class Meta:
        db_table = "core_notification"
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["request", "event_type"], name="unique_request_notification_event",
            ),
        ]

    def __str__(self):
        return self.message


class SupportProgram(models.Model):
    name = models.CharField(max_length=160, unique=True)
    min_experience = models.PositiveSmallIntegerField()

    def __str__(self):
        return f"{self.name} (стаж от {self.min_experience} лет)"


class TeacherRequest(models.Model):
    full_name = models.CharField(max_length=160)
    organization = models.CharField(max_length=160)
    email = models.EmailField()
    experience = models.PositiveSmallIntegerField()
    program = models.ForeignKey(SupportProgram, on_delete=models.PROTECT)
    owner_session = models.CharField(max_length=40, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def public_number(self):
        return f"DO-{self.pk:04d}"
