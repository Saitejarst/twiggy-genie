from sqlalchemy import (
    Column, String, Float, Integer,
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
