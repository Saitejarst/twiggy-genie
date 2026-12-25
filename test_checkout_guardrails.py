
import requests
import getpass

from backend.database import SessionLocal
from backend.models import Cart, CartItem

BASE_URL = "http://127.0.0.1:8000"

token = getpass.getpass("Enter bearer token: ")

headers = {
    "Authorization": f"Bearer {token}"
}

db = SessionLocal()
temporary_item = None
previous_quantity = None
created_item = False

try:
    # Get current user
    profile_response = requests.get(
        f"{BASE_URL}/api/auth/me",
        headers=headers
    )
    profile_response.raise_for_status()

    user = profile_response.json()

    if "peanut" not in [
        str(a).lower() for a in user.get("allergens", [])
    ]:
        print("Test requires a user with peanut allergy.")
        raise SystemExit

    print("\nUser profile verified.")

    # Find user's cart
    cart = db.query(Cart).filter(
        Cart.user_id == user["id"]
    ).first()

    if not cart:
        print("Cart not found. Add a safe dish first.")
        raise SystemExit

    # Find peanut-containing dish
    dish_id = "D0010"

    existing_item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if existing_item:
        temporary_item = existing_item
        previous_quantity = existing_item.quantity
        existing_item.quantity += 1
    else:
        temporary_item = CartItem(
            cart_id=cart.id,
            dish_id=dish_id,
            quantity=1
        )
        db.add(temporary_item)
        created_item = True

    db.commit()

    print("\nTemporary unsafe dish added directly to database.")

    # Create preview
    preview_response = requests.post(
        f"{BASE_URL}/api/orders/preview",
        headers=headers
    )

    print("\nPreview status:", preview_response.status_code)
    preview_response.raise_for_status()

    confirmation_id = preview_response.json()["confirmation_id"]

    # Attempt checkout
    print("\nTesting checkout revalidation...")

    place_response = requests.post(
        f"{BASE_URL}/api/orders/place",
        headers=headers,
        json={
            "confirmation_id": confirmation_id,
            "high_value_approved": False
        }
    )

    print("Checkout HTTP status:", place_response.status_code)
    print("Checkout response:", place_response.json())

    if (
        place_response.status_code == 400
        and "allergen" in place_response.json().get(
            "detail", ""
        ).lower()
    ):
        print("\nPASS: Checkout rejected the unsafe dish.")
    else:
        print("\nFAIL: Unexpected checkout response.")

finally:
    # Restore the cart exactly as it was
    if temporary_item is not None:
        if created_item:
            db.delete(temporary_item)
        else:
            temporary_item.quantity = previous_quantity

        db.commit()

    db.close()

    print("\nTemporary cart change cleaned up.")
