# Микросервисы магазина ламп

Три микросервиса на FastAPI: товары, заказы и auth.

## Быстрый старт (Docker)

```
docker compose up --build
```

Товары: http://localhost:8001
Заказы: http://localhost:8002
Auth: http://localhost:8000

## Локальный запуск

В каждом сервисе есть свой README с шагами настройки.

## Миграции

Запускать из папки каждого сервиса:

```
alembic upgrade head
```
