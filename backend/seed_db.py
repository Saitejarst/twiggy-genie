
import json
from pathlib import Path

from backend.database import SessionLocal
from backend.models import Restaurant, Dish


# Find the project data folder
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def seed_database():
    db = SessionLocal()

    try:
        # Load restaurant JSON
        with open(DATA_DIR / "restaurants.json", encoding="utf-8") as f:
            restaurants_data = json.load(f)

        # Load dish JSON
        with open(DATA_DIR / "dishes.json", encoding="utf-8") as f:
            dishes_data = json.load(f)

        # Insert restaurants
        for item in restaurants_data:
            restaurant = Restaurant(**item)
            db.merge(restaurant)

        db.commit()
        print(f"Loaded {len(restaurants_data)} restaurants")

        # Insert dishes
        for item in dishes_data:
            dish = Dish(**item)
            db.merge(dish)

        db.commit()
        print(f"Loaded {len(dishes_data)} dishes")

    except Exception as e:
        db.rollback()
        print("Seeding failed:", e)

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
