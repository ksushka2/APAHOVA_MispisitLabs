from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0002_studentrequest_comment"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="studentrequest", name="owner",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name="school_requests", to=settings.AUTH_USER_MODEL,
                                    verbose_name="Владелец заявки"),
        ),
        migrations.AddField(
            model_name="studentrequest", name="review_status",
            field=models.CharField(choices=[("new", "Новая"), ("in_review", "На рассмотрении"),
                                            ("reviewed", "Рассмотрена")],
                                   default="new", max_length=20, verbose_name="Статус рассмотрения"),
        ),
        migrations.AddField(
            model_name="studentrequest", name="staff_reply",
            field=models.CharField(blank=True, default="", max_length=2000, verbose_name="Ответ администратора"),
        ),
        migrations.AddField(
            model_name="studentrequest", name="reviewed_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="Время изменения ответа"),
        ),
        migrations.AddField(
            model_name="studentrequest", name="reviewed_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="reviewed_school_requests", to=settings.AUTH_USER_MODEL,
                                    verbose_name="Ответил"),
        ),
    ]
