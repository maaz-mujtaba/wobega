from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal

class UserBase(BaseModel):
    user_id : int
    name : str
    email : str
    role : str
    phone : Optional[str] = None

class UserCreate(BaseModel):
    name : str
    email : str
    role : str
    phone : Optional[str] = None
    hash_password : str
    created_at : datetime =  datetime.now()
    updated_at : datetime =  datetime.now()
    class Config:
        from_attributes = True

class BusinessBase(BaseModel):
    business_id : int
    owner_id : int
    name : str
    email : str
    description : Optional[str] = None
    address : Optional[str] = None
    class Config :
        from_attributes = True

class BusinessCreate(BaseModel):
    owner_id : int
    name : str
    email : str
    address : Optional[str] = None
    class Config:
        from_attributes = True
class AdminBase(UserBase):
    role : str
    created_at : datetime =  datetime.now()
    updated_at : datetime =  datetime.now()
    class Config:
        from_attributes = True
class ProductBase(BaseModel):
    product_id : int
    product_name : str
    category : str
    description : Optional[str] = None
    brand : Optional[str] = None
    class Config:
        from_attributes = True

class ProductCreate(BaseModel):
    product_name : str
    category : str
    description : Optional[str] = None
    brand : Optional[str] = None
    class Config:
        from_attributes = True

class ProductListingBase(BaseModel):
    product_listing_id : int
    item_id : int
    seller_id : int
    price : float
    stock : int
    class Config:
        from_attributes = True

class ProductListingCreate(BaseModel):
    item_id : int
    seller_id : int
    price : float
    stock : int
    class Config:
        from_attributes = True

class OrderBase(BaseModel):
    order_id : int
    customer_id : int
    status : str
    total_amount : Decimal
    shipping_address : str
    model_config = ConfigDict(from_attributes=True)

class OrderItemCreate(BaseModel):
    product_listing_id: int = Field(gt=0)
    quantity: int = Field(gt=0)

class OrderCreate(BaseModel):
    customer_id: int = Field(gt=0)
    shipping_address: str = Field(min_length=1)
    items: list[OrderItemCreate] = Field(min_length=1)

class OrderItemBase(BaseModel):
    order_items_id: int
    order_id: int
    product_listing_id: int
    quantity: int
    unit_price: Decimal
    sub_total: Decimal
    model_config = ConfigDict(from_attributes=True)

class OrderWithItems(OrderBase):
    items: list[OrderItemBase] = Field(default_factory=list)

class CartBase(BaseModel):
    cart_id : int
    user_id : int
    class Config:
        from_attributes = True

class CartItemBase(BaseModel):
    cart_items_id : int
    cart_id : int
    product_listing_id : int
    quantity : int
    class Config:
        from_attributes = True
