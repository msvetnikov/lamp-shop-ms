from datetime import datetime
from decimal import Decimal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import schemas
from .clients import ProductsClientError, lookup_products, release_stock, reserve_stock
from .db import Base, engine, get_db
from .models import Order, OrderItem
from .security import require_jwt

app = FastAPI(title="Orders Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check():
    return {"status": "ok"}


def _aggregate_items(items: list[schemas.OrderItemCreate]) -> dict[UUID, int]:
    totals: dict[UUID, int] = {}
    for item in items:
        totals[item.product_id] = totals.get(item.product_id, 0) + item.quantity
    return totals


def _load_products_map(product_ids: list[UUID]) -> dict[UUID, dict]:
    try:
        products = lookup_products([str(product_id) for product_id in product_ids])
    except ProductsClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)

    product_map: dict[UUID, dict] = {}
    for product in products:
        product_map[UUID(product["id"])] = product

    return product_map


def _reserve_products(items_by_id: dict[UUID, int]) -> None:
    items_payload = [
        {"product_id": str(product_id), "quantity": quantity}
        for product_id, quantity in items_by_id.items()
    ]
    try:
        reserve_stock(items_payload)
    except ProductsClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


def _release_products(items_by_id: dict[UUID, int]) -> None:
    items_payload = [
        {"product_id": str(product_id), "quantity": quantity}
        for product_id, quantity in items_by_id.items()
    ]
    try:
        release_stock(items_payload)
    except ProductsClientError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


def _build_order_items(
    items_by_id: dict[UUID, int], product_map: dict[UUID, dict]
) -> tuple[list[OrderItem], Decimal]:
    order_items: list[OrderItem] = []
    total_amount = Decimal("0.00")

    for product_id, quantity in items_by_id.items():
        product = product_map[product_id]
        if not product.get("is_active", True):
            raise HTTPException(status_code=409, detail="Product is inactive")

        unit_price = Decimal(str(product["price"]))
        line_total = unit_price * quantity
        total_amount += line_total

        order_items.append(
            OrderItem(
                product_id=product_id,
                product_name=product["name"],
                unit_price=unit_price,
                quantity=quantity,
                line_total=line_total,
            )
        )

    return order_items, total_amount


def _apply_status_update(
    order: Order, payload: schemas.OrderStatusUpdate, db: Session
) -> Order:
    if order.status == schemas.OrderStatusEnum.CANCELLED.value and (
        payload.status != schemas.OrderStatusEnum.CANCELLED
    ):
        raise HTTPException(status_code=409, detail="Cancelled orders cannot be reactivated")

    if payload.status == schemas.OrderStatusEnum.CANCELLED and (
        order.status != schemas.OrderStatusEnum.CANCELLED.value
    ):
        items_by_id = {item.product_id: item.quantity for item in order.items}
        _release_products(items_by_id)

    order.status = payload.status.value
    db.commit()
    db.refresh(order)
    return order


@app.post(
    "/orders",
    response_model=schemas.OrderOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_jwt)],
)
def create_order(payload: schemas.OrderCreate, db: Session = Depends(get_db)):
    items_by_id = _aggregate_items(payload.items)
    product_ids = list(items_by_id.keys())

    product_map = _load_products_map(product_ids)

    missing = [product_id for product_id in product_ids if product_id not in product_map]
    if missing:
        raise HTTPException(status_code=404, detail="Product not found")

    order_items, total_amount = _build_order_items(items_by_id, product_map)
    _reserve_products(items_by_id)

    order = Order(
        status=schemas.OrderStatusEnum.NEW.value,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        customer_email=payload.customer_email,
        delivery_address=payload.delivery_address,
        total_amount=total_amount,
    )
    order.items = order_items

    db.add(order)
    try:
        db.commit()
    except Exception:
        db.rollback()
        _release_products(items_by_id)
        raise HTTPException(status_code=500, detail="Failed to create order")

    db.refresh(order)
    return order


@app.get(
    "/orders",
    response_model=list[schemas.OrderOut],
    dependencies=[Depends(require_jwt)],
)
def list_orders(
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: schemas.OrderStatusEnum | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
):
    query = db.query(Order).order_by(Order.created_at.desc())

    if status is not None:
        query = query.filter(Order.status == status.value)

    if from_date is not None:
        query = query.filter(Order.created_at >= from_date)

    if to_date is not None:
        query = query.filter(Order.created_at <= to_date)

    return query.offset(offset).limit(limit).all()


@app.get(
    "/orders/{order_id}",
    response_model=schemas.OrderOut,
    dependencies=[Depends(require_jwt)],
)
def get_order(order_id: UUID, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.patch(
    "/orders/{order_id}",
    response_model=schemas.OrderOut,
    dependencies=[Depends(require_jwt)],
)
def update_order(
    order_id: UUID, payload: schemas.OrderStatusUpdate, db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return _apply_status_update(order, payload, db)


@app.patch(
    "/orders/{order_id}/status",
    response_model=schemas.OrderOut,
    dependencies=[Depends(require_jwt)],
)
def update_order_status(
    order_id: UUID, payload: schemas.OrderStatusUpdate, db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return _apply_status_update(order, payload, db)


@app.delete(
    "/orders/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_jwt)],
)
def cancel_order(order_id: UUID, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status != schemas.OrderStatusEnum.CANCELLED.value:
        items_by_id = {item.product_id: item.quantity for item in order.items}
        _release_products(items_by_id)
        order.status = schemas.OrderStatusEnum.CANCELLED.value
        db.commit()

    return None
