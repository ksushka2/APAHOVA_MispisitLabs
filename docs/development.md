# Разработка IT-Школы

## Стек и структура

Python 3.11, Django 5.2.20, PostgreSQL 18. Зависимости закреплены в requirements.txt. `core/models.py` — данные, `forms.py` — проверка ввода, `views.py` — операции и права, `templates/core` — страницы, `static/core` — локальные стили. `it_school` — настройки и маршруты. `core/release_migrations` — действующие миграции. `notifications.py` и management/commands/process_notifications.py — отправка событий. `docs` — документация, `docs/images` — снимки приложения.

Родитель — обычный активный User, администратор — активный User с is_staff=True. Самостоятельная регистрация не принимает служебные признаки. Владелец задаётся сервером; чтение проверяет owner, обработка — is_staff. Будущий преподаватель требует отдельных разрешений; выдавать ему is_staff как замену роли нельзя. Старые заявки без owner остаются административными. Письмо о подаче не следует смешивать с ответом администратора.

## Локальная разработка

Без установки библиотек в системный Python:

```cmd
docker compose -f docker-compose.local.yml up -d --build
docker compose -f docker-compose.local.yml exec app python manage.py createsuperuser --username admin --email admin@example.test
```

Адреса 8087 и 8028; это отдельный проект и том. После изменения кода повторите первый вызов. Тесты:

```cmd
docker compose -f docker-compose.local.yml exec -T app python manage.py check
docker compose -f docker-compose.local.yml exec -T app python manage.py makemigrations --check --dry-run
docker compose -f docker-compose.local.yml exec -T app python manage.py test core --noinput
```

Тесты создают отдельную test_app и не используют рабочие заявки. Сценарий и назначение тестов — в [testing.md](testing.md). При изменении данных добавляйте новую миграцию командой `python manage.py makemigrations core`; прежние не правьте.

## Сборка и выпуск

```cmd
docker build --platform linux/amd64 -t ksushkaap/mispisit-lab1:0.0.7 .
```

Образ для публикации собирают из окончательных файлов. По явному решению автора: `docker login -u ksushkaap`, затем `docker push ksushkaap/mispisit-lab1:0.0.7`. В основном Compose нет build. Предыдущие теги 0.0.1–0.0.6 не перезаписывают. Запуск готовой шестой версии сохранён в docker-compose.lab6-local.yml без build, чтобы новый код не попал в старый тег.

## Ветки, коммиты, PR и ошибки

Работа лабораторной — ветка lab7 и PR в main. Последующие изменения: отдельная ветка от актуального состояния, осмысленные коммиты с описанием результата. Перед PR проходят testing.md, тесты, проверяют миграции и обновляют затронутые документы и CHANGELOG. В PR указывают проблему, поведение после изменения и проверки. Ветки лабораторных после слияния сохраняют.

Ошибки и предложения — [GitHub Issues](https://github.com/ksushka2/APAHOVA_MispisitLabs/issues): версия, шаги, ожидаемое и фактическое поведение. Пароли, SQL-копии и персональные данные в публичную задачу не прикладывают. У задач развития должны быть цель, критерии готовности и оценка. Заготовки двух задач находятся в docs/issues и публикуются автором самостоятельно.
