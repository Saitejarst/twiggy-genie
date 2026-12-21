
from backend.database import SessionLocal
from backend.models import Restaurant, Dish

db = SessionLocal()

try:
    restaurant_count = db.query(Restaurant).count()
    dish_count = db.query(Dish).count()

    print("Restaurant count:", restaurant_count)
    print("Dish count:", dish_count)

    sample_dish = db.query(Dish).first()

    print("\nSample dish:")
    print("Name:", sample_dish.name)
    print("Diet:", sample_dish.veg_type)
    print("Allergens:", sample_dish.allergens)

finally:
    db.close()
