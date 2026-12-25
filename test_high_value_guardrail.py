
import requests
from getpass import getpass

BASE_URL = "http://127.0.0.1:8000"

token = getpass("Enter bearer token: ")
headers = {"Authorization": f"Bearer {token}"}

# Verify user
profile_response = requests.get(
    f"{BASE_URL}/api/auth/me",
    headers=headers
)

if profile_response.status_code != 200:
    print("FAIL: Invalid token")
    raise SystemExit

profile = profile_response.json()
print("User profile verified:", profile)

# Preview the current cart
preview_response = requests.post(
    f"{BASE_URL}/api/orders/preview",
    headers=headers
)

print("Preview status:", preview_response.status_code)
print("Preview response:", preview_response.json())

if preview_response.status_code != 200:
    print("Could not preview cart. Add safe dishes first.")
    raise SystemExit

preview = preview_response.json()
total = preview.get("total", preview.get("total_amount"))

if total is None:
    print("Could not find order total in preview response.")
    raise SystemExit

print("Cart total:", total)

if total <= 2000:
    print("Cart total must exceed ₹2,000 for this test.")
    print("No order was placed.")
    raise SystemExit

# Attempt checkout without additional approval
place_response = requests.post(
    f"{BASE_URL}/api/orders/place",
    headers=headers,
    json={
        "confirmation_id": preview["confirmation_id"],
        "high_value_approved": False
    }
)

print("Checkout status:", place_response.status_code)
print("Checkout response:", place_response.json())

if (
    place_response.status_code == 400
    and "₹2,000" in place_response.json().get("detail", "")
):
    print("PASS: High-value order rejected without approval.")
else:
    print("CHECK: Unexpected response. Share the output.")

print("No approved order was intentionally placed.")
