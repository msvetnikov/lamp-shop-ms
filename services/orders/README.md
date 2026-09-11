# Сервис заказов

Микросервис на FastAPI для управления заказами.

## Установка

1. Создайте виртуальное окружение и установите зависимости:

```
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

2. Задайте переменные окружения.

```
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/orders_db
PRODUCTS_BASE_URL=http://localhost:8001
JWT_SECRET=dev-secret
JWT_ALGORITHM=HS256
SERVICE_TOKEN_SUBJECT=orders-service
SERVICE_TOKEN_TTL_SECONDS=3600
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

## Оформление

Сервис получает цены в каталоге и сам рассчитывает сумму. Если витрина передаёт expected_total и сумма изменилась, заказ отклоняется с кодом 409 до списания товара. Поле payment хранит способ оплаты при получении (card или cash). Завершённые и отменённые заказы закрыты для изменений.

## Эндпоинты

- POST /orders доступен покупателям без авторизации
- GET /orders (JWT)
- GET /orders/{id} (JWT)
- PATCH /orders/{id} (JWT)
- PATCH /orders/{id}/status (JWT)
- DELETE /orders/{id} (JWT)
