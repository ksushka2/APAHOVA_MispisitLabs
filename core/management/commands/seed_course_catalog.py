from django.core.management.base import BaseCommand

from core.course_catalog import ensure_course_catalog


class Command(BaseCommand):
    help = "Добавляет отсутствующие курсы IT-школы, сохраняя существующие данные."

    def handle(self, *args, **options):
        created = ensure_course_catalog()
        self.stdout.write(f"Каталог IT-школы готов. Добавлено курсов: {created}.")
