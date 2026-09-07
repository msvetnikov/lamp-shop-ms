# Сервис товаров

Микросервис на FastAPI для управления товарами.

## Установка

1. Создайте виртуальное окружение и установите зависимости:

```
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

2. Задайте переменные окружения.

```
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/products_db
JWT_SECRET=dev-secret
JWT_ALGORITHM=HS256
```

## Миграции

```
alembic upgrade head
```

Для заполнения пустой базы установите переменную SEED_CATALOG=1 и выполните `python -m app.seed`. Повторный запуск оставляет каталог без изменений.

3. Запустите сервис.

```
uvicorn app.main:app --reload --port 8001
```

## Docker

Из корня репозитория:

```
docker compose up --build
```

## Каталог

Публичная витрина видит только активные товары. Если передать токен администратора, можно просматривать скрытые позиции. Поля socket, watts и kelvin необязательны. Для изменения товаров нужна роль admin, для внутренних запросов нужна роль service.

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
