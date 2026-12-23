from backend.database import SessionLocal
from backend.models import Dish

db = SessionLocal()

dishes = db.query(Dish).all()

for dish in dishes:
    if "peanut" in (dish.allergens or []):
        print(dish.id, dish.name, dish.veg_type, dish.allergens)
        break

db.close()