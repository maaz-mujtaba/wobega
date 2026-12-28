from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import models, schemas


INITIAL_STATUS = "Order Confirmed"
ORDER_STATUSES = {
    "Order Confirmed",
    "Order Shipped",
    "Order Out for Delivery",
    "Order Completed",
    "Order Cancelled",
}


def _order_with_items(order: models.orders) -> dict:
    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "status": order.status,
        "total_amount": order.total_amount,
        "shipping_address": order.shipping_address,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": order.items,
    }


def create_order(order: schemas.OrderCreate, db: Session) -> dict:
    """Place an order and reserve all requested stock atomically."""
    if db.query(models.Users).filter(models.Users.user_id == order.customer_id).first() is None:
        raise HTTPException(status_code=404, detail="Customer does not exist")

    # Combine repeated listing IDs so stock is checked and changed once per listing.
    quantities: dict[int, int] = {}
    for requested in order.items:
        quantities[requested.product_listing_id] = (
            quantities.get(requested.product_listing_id, 0) + requested.quantity
        )

    try:
        listing_rows: list[tuple[models.product_listings, int]] = []
        total = Decimal("0.00")
        for listing_id, quantity in quantities.items():
            listing = (
                db.query(models.product_listings)
                .filter(models.product_listings.product_listing_id == listing_id)
                .with_for_update()
                .first()
            )
            if listing is None:
                # A common checkout mistake is sending products.product_id here.
                # The order must use a seller-specific listing because price and
                # inventory belong to product_listings, not products.
                matching_listings = (
                    db.query(models.product_listings)
                    .filter(models.product_listings.item_id == listing_id)
                    .order_by(models.product_listings.product_listing_id)
                    .all()
                )
                if matching_listings:
                    options = [
                        {
                            "product_listing_id": match.product_listing_id,
                            "price": str(match.price),
                            "stock": match.stock,
                        }
                        for match in matching_listings
                    ]
                    detail = (
                        f"{listing_id} is not a product_listing_id; it matches a product_id. "
                        f"Use one of these seller listings instead: {options}"
                    )
                else:
                    detail = f"Product listing {listing_id} does not exist"
                raise HTTPException(status_code=404, detail=detail)
            if listing.stock < quantity:
                raise HTTPException(
                    status_code=409,
                    detail=f"Insufficient stock for product listing {listing_id}; available: {listing.stock}",
                )
            listing_rows.append((listing, quantity))
            total += Decimal(listing.price) * quantity

        new_order = models.orders(
            customer_id=order.customer_id,
            status=INITIAL_STATUS,
            total_amount=total,
            shipping_address=order.shipping_address.strip(),
        )
        db.add(new_order)
        db.flush()  # obtains order_id without committing the transaction

        for listing, quantity in listing_rows:
            unit_price = Decimal(listing.price)
            db.add(
                models.order_items(
                    order_id=new_order.order_id,
                    product_listing_id=listing.product_listing_id,
                    quantity=quantity,
                    unit_price=unit_price,
                    sub_total=unit_price * quantity,
                )
            )
            listing.stock -= quantity

        db.commit()
        db.refresh(new_order)
        return _order_with_items(new_order)
    except Exception:
        db.rollback()
        raise


def get_order(order_id: int, db: Session) -> dict:
    order = db.query(models.orders).filter(models.orders.order_id == order_id).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Order does not exist")
    return _order_with_items(order)


def get_orders_for_customer(customer_id: int, db: Session) -> list[dict]:
    if db.query(models.Users).filter(models.Users.user_id == customer_id).first() is None:
        raise HTTPException(status_code=404, detail="Customer does not exist")
    orders = (
        db.query(models.orders)
        .filter(models.orders.customer_id == customer_id)
        .order_by(models.orders.created_at.desc(), models.orders.order_id.desc())
        .all()
    )
    return [_order_with_items(order) for order in orders]


def update_status(order_id: int, new_status: str, db: Session) -> dict:
    if new_status not in ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid order status")

    try:
        order = (
            db.query(models.orders)
            .filter(models.orders.order_id == order_id)
            .with_for_update()
            .first()
        )
        if order is None:
            raise HTTPException(status_code=404, detail="Order does not exist")
        if order.status == new_status:
            raise HTTPException(status_code=409, detail="Order already has this status")
        if order.status == "Order Cancelled":
            raise HTTPException(status_code=409, detail="A cancelled order cannot be changed")

        if new_status == "Order Cancelled":
            for item in order.items:
                listing = (
                    db.query(models.product_listings)
                    .filter(models.product_listings.product_listing_id == item.product_listing_id)
                    .with_for_update()
                    .first()
                )
                if listing is not None:
                    listing.stock += item.quantity

        order.status = new_status
        db.commit()
        db.refresh(order)
        return _order_with_items(order)
    except Exception:
        db.rollback()
        raise
