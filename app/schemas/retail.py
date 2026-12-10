from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class RetailSummary(BaseModel):
    total_products: int = Field(ge=0)
    total_orders: int = Field(ge=0)
    total_revenue: Decimal = Field(ge=0)
    pending_orders: int = Field(ge=0)


class Product(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    price: Decimal
    stock: int


class TopProduct(Product):
    units_sold: int = Field(ge=0)