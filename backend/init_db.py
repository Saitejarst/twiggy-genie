from backend.database import engine, Base
from backend.models import Restaurant, Dish, User, AuthToken, Cart, CartItem, Order

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")