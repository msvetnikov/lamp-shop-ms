from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, conint

StockValue = conint(ge=0)
QuantityValue = conint(gt=0)


class ProductBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=100)
    description: str | None = None
    price: Decimal = Field(gt=0)
    stock: StockValue
    image_url: str | None = None
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    sku: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None
    price: Decimal | None = Field(None, gt=0)
    stock: StockValue | None = None
    image_url: str | None = None
    is_active: bool | None = None


class ProductOut(ProductBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StockUpdate(BaseModel):
    stock: StockValue


class StockItem(BaseModel):
    product_id: UUID
    quantity: QuantityValue


class StockReservationRequest(BaseModel):
    items: list[StockItem] = Field(min_length=1)


class ProductLookupRequest(BaseModel):
    ids: list[UUID] = Field(min_length=1)


class ProductLookupOut(BaseModel):
    id: UUID
    name: str
    price: Decimal
    stock: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
