"""Структура версии 0.0.5. Существующая база принимается через --fake-initial."""
from django.db import migrations, models
import django.db.models.deletion


def seed_programs(apps, schema_editor):
    programs = apps.get_model("core", "SupportProgram").objects.using(schema_editor.connection.alias)
    for name, min_experience in (
        ("Цифровые инструменты для занятий", 0),
        ("Проектное обучение в объединении", 1),
        ("Наставничество педагогов", 3),
    ):
        programs.get_or_create(name=name, defaults={"min_experience": min_experience})


def seed_courses(apps, schema_editor):
    courses = apps.get_model("core", "Course").objects.using(schema_editor.connection.alias)
    # Existing courses and applications from lab 3 are left as they are.
    if not courses.exists():
        for name, min_age, max_age in (
            ("Scratch для начинающих", 7, 9),
            ("Python Junior (Робототехника)", 10, 13),
            ("Web-разработка (HTML/CSS)", 14, 17),
        ):
            courses.create(name=name, min_age=min_age, max_age=max_age)


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Course",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255, verbose_name="Название курса")),
                ("min_age", models.IntegerField(verbose_name="Минимальный возраст")),
                ("max_age", models.IntegerField(verbose_name="Максимальный возраст")),
            ],
        ),
        migrations.CreateModel(
            name="StudentRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_number", models.CharField(max_length=20, unique=True, verbose_name="Номер заявки")),
                ("child_full_name", models.CharField(max_length=255, verbose_name="ФИО ребенка")),
                ("child_age", models.IntegerField(verbose_name="Возраст ребенка")),
                ("parent_full_name", models.CharField(max_length=255, verbose_name="ФИО родителя")),
                ("parent_phone", models.CharField(max_length=50, verbose_name="Телефон родителя")),
                ("parent_email", models.CharField(max_length=254, verbose_name="Email родителя")),
                ("course", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.course", verbose_name="Выбранный курс")),
            ],
        ),

        migrations.CreateModel(
            name="SupportProgram",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=160, unique=True)),
                ("min_experience", models.PositiveSmallIntegerField()),
            ],
        ),
        migrations.CreateModel(
            name="TeacherRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("full_name", models.CharField(max_length=160)),
                ("organization", models.CharField(max_length=160)),
                ("email", models.EmailField(max_length=254)),
                ("experience", models.PositiveSmallIntegerField()),
                ("owner_session", models.CharField(editable=False, max_length=40)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("program", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="core.supportprogram")),
            ],
        ),
        migrations.RunPython(seed_programs, migrations.RunPython.noop),
        migrations.CreateModel(
            name="Notification",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_type", models.CharField(choices=[("request_created", "Создана заявка")], max_length=32)),
                ("message", models.CharField(max_length=512, verbose_name="Сообщение")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Время")),
                ("status", models.CharField(choices=[("new", "Новое"), ("sent", "Отправлено")], default="new", max_length=16)),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="notifications", to="core.studentrequest", verbose_name="Заявка")),
            ],
            options={
                "db_table": "core_notification",
                "ordering": ["-created_at", "-pk"],
                "constraints": [models.UniqueConstraint(fields=("request", "event_type"), name="unique_request_notification_event")],
            },
        ),
        migrations.RunPython(seed_courses, migrations.RunPython.noop),
    ]
