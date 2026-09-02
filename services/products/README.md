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
JWT_SECRET=dev-secret
JWT_ALGORITHM=HS256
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
- POST /products (JWT)
- PUT /products/{id} (JWT)
- PATCH /products/{id} (JWT)
- PATCH /products/{id}/stock (JWT)
- DELETE /products/{id} (JWT)
- POST /internal/products/lookup (JWT)
- POST /internal/stock/reserve (JWT)
- POST /internal/stock/release (JWT)
