from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, conint, field_validator

QuantityValue = conint(gt=0, le=9999)


class OrderStatusEnum(str, Enum):
    NEW = "new"
    PROCESSING = "processing"
    DELIVERY = "delivery"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class OrderItemCreate(BaseModel):
    product_id: UUID
    quantity: QuantityValue


class OrderBase(BaseModel):
    customer_name: str = Field(min_length=1, max_length=200)
    customer_phone: str = Field(min_length=1, max_length=50)
    customer_email: str | None = Field(None, max_length=200)
    delivery_address: str | None = None
    payment: Literal["cash", "card"] = "card"


class OrderCreate(OrderBase):
    model_config = ConfigDict(str_strip_whitespace=True)

    items: list[OrderItemCreate] = Field(min_length=1, max_length=100)
    expected_total: Decimal | None = Field(None, gt=0, max_digits=12, decimal_places=2)
    delivery_address: str | None = Field(None, min_length=1, max_length=1000)
    customer_email: str | None = Field(None, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    @field_validator("customer_phone")
    @classmethod
    def validate_phone(cls, value):
        digits = sum(char.isdigit() for char in value)
        if not 7 <= digits <= 15 or any(char not in "0123456789 +-()" for char in value):
            raise ValueError("Invalid phone number")
        return value


class OrderItemOut(BaseModel):
    id: UUID
    product_id: UUID
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderOut(OrderBase):
    id: UUID
    status: OrderStatusEnum
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemOut]

    model_config = ConfigDict(from_attributes=True)


class OrderStatusUpdate(BaseModel):
    status: OrderStatusEnum
