import sys
from pathlib import Path

# Add project root to Python path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from backend.database import SessionLocal
from backend.models import Restaurant, Dish

db = SessionLocal()

try:
    restaurants = db.query(Restaurant).filter(
        Restaurant.city == "Hyderabad",
        Restaurant.is_open == True
    ).all()

    print("Checking Hyderabad desserts...\n")

    count = 0

    for restaurant in restaurants:
        dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant.id
        ).all()

        for dish in dishes:
            if dish.veg_type == "veg" and dish.price <= 150:
                allergens = [
                    str(a).lower()
                    for a in (dish.allergens or [])
                ]

                if "tree_nut" not in allergens:
                    print(
                        dish.name,
                        "| Price:", dish.price,
                        "| Allergens:", allergens,
                        "| Restaurant:", restaurant.name
                    )
                    count += 1

    print("\nMatching dishes:", count)

finally:
    db.close()