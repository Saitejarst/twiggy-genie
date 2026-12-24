
import requests
import getpass
import json

BASE_URL = "http://127.0.0.1:8000"

token = getpass.getpass("Enter bearer token: ")

order_id = int(input("Enter order ID to cancel: "))

headers = {
    "Authorization": f"Bearer {token}"
}

print("\nChecking order before cancellation...")

check = requests.get(
    f"{BASE_URL}/api/orders/{order_id}",
    headers=headers
)

print("Order details:")
print(json.dumps(check.json(), indent=2))

if check.status_code != 200:
    print("Could not find this order.")
    exit()

status = check.json().get("status")

if status != "PLACED":
    print("\nCancellation is only allowed for PLACED orders.")
    exit()

confirm = input(
    "\nDo you want to cancel this order? Type YES: "
).strip().upper()

if confirm != "YES":
    print("Cancellation stopped.")
    exit()

print("\nCancelling order...")

response = requests.post(
    f"{BASE_URL}/api/orders/{order_id}/cancel",
    headers=headers
)

print("\nCANCELLATION RESULT")
print("=" * 40)
print("HTTP status:", response.status_code)
print(json.dumps(response.json(), indent=2))
