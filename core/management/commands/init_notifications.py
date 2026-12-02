from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Совместимость с версией 0.0.5: выполняет миграции Django."

    def handle(self, *args, **options):
        self.stdout.write("В версии 0.0.6 таблицами управляют миграции Django.")
        call_command("migrate", interactive=False, fake_initial=True)
