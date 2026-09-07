from decimal import Decimal
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import get_db
from .models import Product
from .security import can_view_hidden, require_admin, require_service
from . import schemas

app = FastAPI(title="Products Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
    show_hidden: bool = Depends(can_view_hidden),
):
    query = db.query(Product)
    if not show_hidden:
        query = query.filter(Product.is_active.is_(True))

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

    return query.order_by(Product.created_at.desc(), Product.id).offset(offset).limit(limit).all()


@app.get("/products/{product_id}", response_model=schemas.ProductOut)
def get_product(
    product_id: UUID, db: Session = Depends(get_db), show_hidden: bool = Depends(can_view_hidden)
):
    product = db.get(Product, product_id)
    if not product or (not product.is_active and not show_hidden):
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def _apply_product_updates(product: Product, payload: schemas.ProductUpdate) -> Product:
    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(product, key, value)
    return product


@app.post(
    "/products",
    response_model=schemas.ProductOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    return _save_product(Product(**payload.model_dump()), db)


def _save_product(product: Product, db: Session):
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Product SKU already exists")
    db.refresh(product)
    return product


@app.put(
    "/products/{product_id}",
    response_model=schemas.ProductOut,
    dependencies=[Depends(require_admin)],
)
@app.patch(
    "/products/{product_id}",
    response_model=schemas.ProductOut,
    dependencies=[Depends(require_admin)],
)
def patch_product(
    product_id: UUID, payload: schemas.ProductUpdate, db: Session = Depends(get_db)
):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return _save_product(_apply_product_updates(product, payload), db)


@app.patch(
    "/products/{product_id}/stock",
    response_model=schemas.ProductOut,
    dependencies=[Depends(require_admin)],
)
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


@app.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_product(product_id: UUID, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.is_active = False
    db.commit()
    return None


@app.post(
    "/internal/products/lookup",
    response_model=list[schemas.ProductLookupOut],
    dependencies=[Depends(require_service)],
)
def lookup_products(payload: schemas.ProductLookupRequest, db: Session = Depends(get_db)):
    products = db.query(Product).filter(Product.id.in_(payload.ids)).all()
    return products


@app.post("/internal/stock/reserve", dependencies=[Depends(require_service)])
def reserve_stock(payload: schemas.StockReservationRequest, db: Session = Depends(get_db)):
    items_by_id = _aggregate_items(payload.items)
    product_ids = list(items_by_id.keys())

    products = (
        db.query(Product)
        .filter(Product.id.in_(product_ids))
        .order_by(Product.id)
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


@app.post("/internal/stock/release", dependencies=[Depends(require_service)])
def release_stock(payload: schemas.StockReservationRequest, db: Session = Depends(get_db)):
    items_by_id = _aggregate_items(payload.items)
    product_ids = list(items_by_id.keys())

    products = (
        db.query(Product)
        .filter(Product.id.in_(product_ids))
        .order_by(Product.id)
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
