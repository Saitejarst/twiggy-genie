import json
from pathlib import Path

path = Path(__file__).with_name("evaluation_results.json")

with open(path, encoding="utf-8") as file:
    report = json.load(file)

print("\nFAILED TEST DETAILS\n")

for item in report["results"]:
    if item["status"] != "PASS":
        print("=" * 60)
        print("Intent:", item["id"])
        print("Request:", item["request"])
        print("Checks:", item["checks"])
        print("Failed checks:", item.get("failed_checks"))
        print("Error:", item.get("error"))