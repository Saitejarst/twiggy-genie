
import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path(__file__).parent

with open(DATA_DIR / "restaurants.json", encoding="utf-8") as f:
    restaurants = json.load(f)

with open(DATA_DIR / "dishes.json", encoding="utf-8") as f:
    dishes = json.load(f)

with open(DATA_DIR / "intents.json", encoding="utf-8") as f:
    intents = json.load(f)

print("CITIES:")
print(Counter(r["city"] for r in restaurants))

print("\nVEG TYPES:")
print(Counter(d["veg_type"] for d in dishes))

print("\nSPICE LEVELS:")
print(Counter(d["spice_level"] for d in dishes))

print("\nALLERGENS:")
print(Counter(
    a for d in dishes for a in d["allergens"]
))

print("\nJAIN-FRIENDLY DISHES:")
print(sum(d["jain_friendly"] for d in dishes))
