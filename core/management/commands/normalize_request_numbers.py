from uuid import uuid4

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from core.models import Notification, StudentRequest


class Command(BaseCommand):
    help = "Преобразует номера заявок в 001, 002 и т. д. Записи и связи не удаляет."

    def handle(self, *args, **options):
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute("LOCK TABLE core_studentrequest, core_notification IN EXCLUSIVE MODE")
            requests = list(StudentRequest.objects.select_related("course").order_by("pk"))
            changed = [item for item in requests if item.public_number != f"{item.pk:03d}"]
            # Два прохода позволяют безопасно заменить даже переставленные номера.
            for item in changed:
                StudentRequest.objects.filter(pk=item.pk).update(public_number=f"TMP-{uuid4().hex[:12]}")
            for item in changed:
                number = f"{item.pk:03d}"
                StudentRequest.objects.filter(pk=item.pk).update(public_number=number)
                Notification.objects.filter(request_id=item.pk, event_type=Notification.EventType.REQUEST_CREATED).update(
                    message=f"Поступила заявка {number} на курс «{item.course.name}»."
                )
        self.stdout.write(f"Обновлено номеров: {len(changed)}. Заявки и уведомления сохранены.")
