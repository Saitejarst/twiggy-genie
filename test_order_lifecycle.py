import requests
import getpass
import json

BASE_URL = "http://127.0.0.1:8000"

token = getpass.getpass("Enter bearer token: ")

order_id = int(input("Enter order ID to test (10): ") or "10")

headers = {
    "Authorization": f"Bearer {token}"
}

print("\nStarting order lifecycle test...")

for step in range(5):

    response = requests.post(
        f"{BASE_URL}/api/orders/{order_id}/advance",
        headers=headers
    )

    print(f"\nStep {step + 1}")
    print("HTTP status:", response.status_code)

    try:
        result = response.json()
    except ValueError:
        print(response.text)
        break

    print(json.dumps(result, indent=2))

    if response.status_code != 200:
        print("Could not advance order.")
        break

    if result.get("status") == "DELIVERED":
        print("\nOrder successfully delivered!")
        break