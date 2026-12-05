from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0001_lab5_baseline")]
    operations = [
        migrations.AddField(
            model_name="studentrequest",
            name="comment",
            field=models.CharField(blank=True, default="Не указан", max_length=500, verbose_name="Комментарий"),
        ),
    ]
