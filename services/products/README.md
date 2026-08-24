# Сервис товаров

Микросервис на FastAPI для управления товарами.

## Установка

1. Создайте виртуальное окружение и установите зависимости:

```
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

2. Задайте переменные окружения (см. .env.example):

```
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/products_db
```

## Миграции

```
alembic upgrade head
```

3. Запустите сервис:

```
uvicorn app.main:app --reload --port 8001
```

## Docker

Из корня репозитория:

```
docker compose up --build
```

## Эндпоинты

- GET /products
- GET /products/{id}
- POST /products
- PUT /products/{id}
- PATCH /products/{id}/stock
- DELETE /products/{id}
- POST /internal/products/lookup
- POST /internal/stock/reserve
- POST /internal/stock/release
