from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, conint, field_validator

StockValue = conint(ge=0, le=2_147_483_647)
QuantityValue = conint(gt=0)


class Specifications(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    socket: str | None = Field(None, min_length=1, max_length=16)
    watts: Decimal | None = Field(None, gt=0, max_digits=6, decimal_places=2)
    kelvin: int | None = Field(None, gt=0, le=100000)

    @field_validator("socket")
    @classmethod
    def normalize_socket(cls, value):
        return value.upper() if value else value


class ProductBase(Specifications):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=100)
    description: str | None = None
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    stock: StockValue
    image_url: str | None = None
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(Specifications):
    name: str | None = Field(None, min_length=1, max_length=200)
    sku: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None
    price: Decimal | None = Field(None, gt=0, max_digits=12, decimal_places=2)
    stock: StockValue | None = None
    image_url: str | None = None
    is_active: bool | None = None

    @field_validator("name", "sku", "price", "stock", "is_active")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value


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
