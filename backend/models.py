from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Integer, DateTime, 
    Boolean, ForeignKey, JSON
)

from sqlalchemy import (
    Column, String, Float, Integer, Boolean, ForeignKey
)

from sqlalchemy.orm import relationship

from backend.database import Base

from sqlalchemy import Column, String, Float, Integer, Boolean
from backend.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False)
    cuisine = Column(String, nullable=False)
    description = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    rating = Column(Float)
    open_hours = Column(String)
    is_open = Column(Boolean, default=True)
    price_band = Column(Integer)
    dishes = relationship("Dish", back_populates="restaurant")


from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True)
    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer)
    allergens = Column(JSON)
    price = Column(Float, nullable=False)
    prep_minutes = Column(Integer)
    rating = Column(Float)

    restaurant = relationship("Restaurant", back_populates="dishes")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)

    diet = Column(String, nullable=False)
    allergens = Column(JSON, default=list)
    city = Column(String, nullable=False)
    address = Column(String, nullable=True)
    budget = Column(Float, default=500)

class AuthToken(Base):
    __tablename__ = "auth_tokens"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    token_hash = Column(String, unique=True, nullable=False)

    expires_at = Column(DateTime, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    created_at = Column(DateTime, default=datetime.utcnow)

class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, index=True)

    cart_id = Column(
        Integer,
        ForeignKey("carts.id"),
        nullable=False
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(Integer, default=1)

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    total_amount = Column(Float, nullable=False)

    status = Column(
        String,
        default="PLACED",
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    confirmation_hash = Column(
        String,
        unique=True,
        nullable=False
    )

    total_amount = Column(Float, nullable=False)

    cart_signature = Column(String, nullable=False)

    expires_at = Column(DateTime, nullable=False)

    used = Column(Boolean, default=False)