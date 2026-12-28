from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.services import order_services as service


app = APIRouter()


class OrderStatusUpdate(BaseModel):
    status: str = Field(min_length=1)


@app.post("/orders/", response_model=schemas.OrderWithItems, status_code=201)
def create_order(order: schemas.OrderCreate, db: Session = Depends(get_db)):
    """Checkout the supplied listing quantities and persist the order."""
    return service.create_order(order=order, db=db)


@app.get("/orders/{order_id}", response_model=schemas.OrderWithItems)
def get_order(order_id: int, db: Session = Depends(get_db)):
    return service.get_order(order_id=order_id, db=db)


@app.get("/orders/", response_model=list[schemas.OrderWithItems])
def get_orders(customer_id: int, db: Session = Depends(get_db)):
    return service.get_orders_for_customer(customer_id=customer_id, db=db)


@app.patch("/orders/{order_id}/status", response_model=schemas.OrderWithItems)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
):
    return service.update_status(order_id=order_id, new_status=payload.status, db=db)


@app.post("/orders/{order_id}/cancel", response_model=schemas.OrderWithItems)
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    return service.update_status(order_id=order_id, new_status="Order Cancelled", db=db)
