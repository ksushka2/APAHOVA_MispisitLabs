# Правила работы с IT-Школой

Стек: Python 3.11, Django 5.2.20, PostgreSQL 18, серверные шаблоны и локальный Bootstrap.
Код: core/models.py, forms.py, views.py; маршруты и настройки: it_school; схема: core/release_migrations; страницы: core/templates/core; документация: docs.

Готовый образ: `docker compose up -d`, http://localhost:8080. Разработка: `docker compose -f docker-compose.local.yml up -d --build`, http://localhost:8087. Сборка: `docker build --platform linux/amd64 -t ksushkaap/mispisit-lab1:0.0.7 .`.

Проверки: `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test core --noinput` внутри app; затем docs/testing.md. Команды разработки подробно в docs/development.md.

- Не удалять существующие файлы и пользовательские данные без прямого поручения.
- Схему менять только новой миграцией; прежние миграции и теги образов не перезаписывать.
- Не публиковать Git/образы, Issues и сообщения без прямого поручения автора.
- Не добавлять .env, SQL-копии, реальные пароли и персональные данные в Git.
- Владелец заявки задаётся сервером; родитель видит свои записи, администратор — общий реестр. Проверять права на сервере, включая прямые URL и POST.
- Сохранять голубой фон, бургунди-элементы и простой интерфейс.
- После изменения обновлять необходимые документы, CHANGELOG и проходить проверки. Результаты проверок не выдумывать.
