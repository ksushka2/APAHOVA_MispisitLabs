# IT-Школа

Информационная система детской IT-школы. Назначение проекта — приём и учёт заявок на курсы программирования для детей.

Версия: **0.0.1**. Автор: Апахова Ксения, ИСТбд-41.

## Возможности

| Возможность | Описание |
| --- | --- |
| Главная страница `/` | Название и описание системы. |

## Технологии и данные

Python 3.11, Django 4.2.16, Gunicorn и Docker.

## Запуск

Репозиторий: [APAHOVA_MispisitLabs](https://github.com/ksushka2/APAHOVA_MispisitLabs).  
Ветка: `lab1`.  
Образ: `ksushkaap/mispisit-lab1:0.0.1`.  
Docker Hub: [образ версии 0.0.1](https://hub.docker.com/r/ksushkaap/mispisit-lab1/tags?name=0.0.1).

Нужен Docker; на Windows запустите Docker Desktop. Порт 8080 должен быть свободен. Скачайте готовый образ и запустите контейнер:

```cmd
docker pull ksushkaap/mispisit-lab1:0.0.1
docker run --rm -p 8080:8080 ksushkaap/mispisit-lab1:0.0.1
```

Откройте [http://localhost:8080](http://localhost:8080). Для остановки нажмите `Ctrl+C` в терминале, где запущен контейнер.
