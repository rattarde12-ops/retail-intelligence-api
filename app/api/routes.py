from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.retail import Product, RetailSummary, TopProduct
from app.services.retail_service import (
    get_low_stock_products,
    get_retail_summary,
    get_top_products,
)

router = APIRouter(prefix="/api/v1/retail", tags=["retail"])


@router.get("/summary", response_model=RetailSummary)
def retail_summary(db: Session = Depends(get_db)) -> RetailSummary:
    return get_retail_summary(db)


@router.get("/low-stock", response_model=list[Product])
def low_stock(
    db: Session = Depends(get_db),
    threshold: int = Query(
        default=10, ge=0, description="Include stock below this value."
    ),
) -> list[Product]:
    return get_low_stock_products(db, threshold)


@router.get("/top-products", response_model=list[TopProduct])
def top_products(
    db: Session = Depends(get_db),
    limit: int = Query(
        default=5, gt=0, le=100, description="Maximum products to return."
    ),
) -> list[TopProduct]:
    return get_top_products(db, limit)