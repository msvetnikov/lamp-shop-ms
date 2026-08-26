# Сервис заказов

Микросервис на FastAPI для управления заказами.

## Установка

1. Создайте виртуальное окружение и установите зависимости:

```
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

2. Задайте переменные окружения (см. .env.example):

```
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/orders_db
PRODUCTS_BASE_URL=http://localhost:8001
```

## Миграции

```
alembic upgrade head
```

3. Запустите сервис:

```
uvicorn app.main:app --reload --port 8002
```

## Docker

Из корня репозитория:

```
docker compose up --build
```

## Эндпоинты

- POST /orders
- GET /orders
- GET /orders/{id}
- PATCH /orders/{id}/status
- DELETE /orders/{id}
