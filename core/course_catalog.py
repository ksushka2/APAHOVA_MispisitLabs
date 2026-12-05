from .models import Course


COURSE_CATALOG = (
    {"name": "Python", "min_age": 10, "max_age": 13, "description": "Основы программирования, задачи и небольшие проекты."},
    {"name": "C#", "min_age": 12, "max_age": 17, "description": "Основы C# и объектно-ориентированного программирования."},
    {"name": "Unity", "min_age": 12, "max_age": 17, "description": "Создание сцен, игровых механик и небольших игр."},
    {"name": "Робототехника", "min_age": 8, "max_age": 12, "description": "Сборка моделей, работа с датчиками и программирование."},
    {"name": "Scratch", "min_age": 7, "max_age": 9, "description": "Первые алгоритмы и игры в блочном редакторе."},
)


def active_courses():
    return Course.objects.filter(name__in=[item["name"] for item in COURSE_CATALOG])


def ensure_course_catalog():
    created = 0
    legacy_names = {
        "Python": ("Python Junior (Робототехника)", "Python Junior"),
        "Scratch": ("Scratch для начинающих",),
    }
    for item in COURSE_CATALOG:
        # Существующие курсы, возрастные настройки и старые заявки сохраняются.
        if not Course.objects.filter(name=item["name"]).exists():
            legacy = Course.objects.filter(name__in=legacy_names.get(item["name"], ())).order_by("pk").first()
            if legacy is not None:
                # Меняется только подпись курса, его id и связи заявок сохраняются.
                legacy.name = item["name"]
                legacy.save(update_fields=["name"])
            else:
                Course.objects.create(name=item["name"], min_age=item["min_age"], max_age=item["max_age"])
                created += 1
    return created
