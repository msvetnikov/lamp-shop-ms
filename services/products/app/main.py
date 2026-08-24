from decimal import Decimal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Product
from . import schemas

app = FastAPI(title="Products Service")


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health_check():
    return {"status": "ok"}


def _aggregate_items(items: list[schemas.StockItem]) -> dict[UUID, int]:
    totals: dict[UUID, int] = {}
    for item in items:
        totals[item.product_id] = totals.get(item.product_id, 0) + item.quantity
    return totals


@app.get("/products", response_model=list[schemas.ProductOut])
def list_products(
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    is_active: bool | None = None,
    q: str | None = None,
):
    query = db.query(Product)

    if is_active is not None:
        query = query.filter(Product.is_active == is_active)

    if min_price is not None:
        query = query.filter(Product.price >= Decimal(str(min_price)))

    if max_price is not None:
        query = query.filter(Product.price <= Decimal(str(max_price)))

    if q:
        query = query.filter(
            or_(Product.name.ilike(f"%{q}%"), Product.sku.ilike(f"%{q}%"))
        )

    return query.order_by(Product.created_at.desc()).offset(offset).limit(limit).all()


@app.get("/products/{product_id}", response_model=schemas.ProductOut)
def get_product(product_id: UUID, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products", response_model=schemas.ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Product SKU already exists")
    db.refresh(product)
    return product


@app.put("/products/{product_id}", response_model=schemas.ProductOut)
def update_product(
    product_id: UUID, payload: schemas.ProductUpdate, db: Session = Depends(get_db)
):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for key, value in payload.model_dump().items():
        setattr(product, key, value)

    db.commit()
    db.refresh(product)
    return product


@app.patch("/products/{product_id}/stock", response_model=schemas.ProductOut)
def update_stock(
    product_id: UUID, payload: schemas.StockUpdate, db: Session = Depends(get_db)
):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.stock = payload.stock
    db.commit()
    db.refresh(product)
    return product


@app.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: UUID, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.is_active = False
    db.commit()
    return None


@app.post("/internal/products/lookup", response_model=list[schemas.ProductLookupOut])
def lookup_products(payload: schemas.ProductLookupRequest, db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.id.in_(payload.ids)).all()
    return products


@app.post("/internal/stock/reserve")
def reserve_stock(payload: schemas.StockReservationRequest, db: Session = Depends(get_db)):
    items_by_id = _aggregate_items(payload.items)
    product_ids = list(items_by_id.keys())

    products = (
        db.query(Product)
        .filter(Product.id.in_(product_ids))
        .with_for_update()
        .all()
    )

    if len(products) != len(product_ids):
        raise HTTPException(status_code=404, detail="Product not found")

    product_map = {product.id: product for product in products}

    for product_id, quantity in items_by_id.items():
        product = product_map[product_id]
        if not product.is_active:
            raise HTTPException(status_code=409, detail="Product is inactive")
        if product.stock < quantity:
            raise HTTPException(status_code=409, detail="Insufficient stock")

    for product_id, quantity in items_by_id.items():
        product_map[product_id].stock -= quantity

    db.commit()
    return {"status": "reserved"}


@app.post("/internal/stock/release")
def release_stock(payload: schemas.StockReservationRequest, db: Session = Depends(get_db)):
    items_by_id = _aggregate_items(payload.items)
    product_ids = list(items_by_id.keys())

    products = (
        db.query(Product)
        .filter(Product.id.in_(product_ids))
        .with_for_update()
        .all()
    )

    if len(products) != len(product_ids):
        raise HTTPException(status_code=404, detail="Product not found")

    product_map = {product.id: product for product in products}

    for product_id, quantity in items_by_id.items():
        product_map[product_id].stock += quantity

    db.commit()
    return {"status": "released"}
