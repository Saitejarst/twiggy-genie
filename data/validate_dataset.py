
import json
import csv
from pathlib import Path

DATA_DIR = Path(__file__).parent

files = [
    "restaurants.json",
    "dishes.json",
    "intents.json"
]

for filename in files:
    file_path = DATA_DIR / filename

    print(f"\n--- {filename} ---")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("Data type:", type(data).__name__)

    if isinstance(data, list):
        print("Total records:", len(data))
        if data:
            print("First record keys:", list(data[0].keys()))

    elif isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))

print("\n========== SAMPLE DATA ==========")

for filename in files:
    file_path = DATA_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    print(f"\n### {filename}")

    if isinstance(data, list) and data:
        print(json.dumps(data[0], indent=2, ensure_ascii=False))
