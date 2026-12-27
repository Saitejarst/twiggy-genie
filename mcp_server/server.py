import sys
from pathlib import Path
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import secrets
import hashlib
from mcp.server.auth.provider import TokenVerifier, AccessToken
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from sqlalchemy.orm import Session
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from backend.models import AuthToken
from datetime import datetime, timedelta, timezone
from backend.database import SessionLocal
from backend.models import Restaurant, User, Dish, Cart, CartItem, Order, OrderConfirmation


class DatabaseTokenVerifier:

    async def verify_token(self, token: str) -> AccessToken | None:
        db = SessionLocal()

        try:
            token_hash = hashlib.sha256(
                token.encode()
            ).hexdigest()

            record = db.query(AuthToken).filter(
                AuthToken.token_hash == token_hash
            ).first()

            if not record:
                return None

            if record.expires_at <= datetime.utcnow():
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=["user"],
                subject=str(record.user_id),
                expires_at=int(
                    record.expires_at.replace(
                        tzinfo=timezone.utc
                    ).timestamp()
                )
            )

        finally:
            db.close()

# Create MCP server
mcp = FastMCP(
    "Twiggy Genie",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8001)),
    token_verifier=DatabaseTokenVerifier(),
    auth=AuthSettings(
        issuer_url="https://twiggy-genie-mcp-3k72.onrender.com",
        resource_server_url=None,
        required_scopes=["user"],
        validate_token_resource=False
    ),
    transport_security=TransportSecuritySettings(
        allowed_hosts=["twiggy-genie-mcp-3k72.onrender.com"]
    )
)

def get_authenticated_user(db):
    access_token = get_access_token()

    if not access_token or not access_token.subject:
        return None

    try:
        user_id = int(access_token.subject)
    except (ValueError, TypeError):
        return None

    return db.query(User).filter(
        User.id == user_id
    ).first()

# Register restaurant search tool
@mcp.tool()
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0,
    is_open: bool | None = None
) -> list[dict]:
    """Search restaurants by city, cuisine, rating and availability."""

    db: Session = SessionLocal()

    try:
        query = db.query(Restaurant)

        if city:
            query = query.filter(Restaurant.city == city)

        if cuisine:
            query = query.filter(
                Restaurant.cuisine.ilike(f"%{cuisine.strip()}%")
            )

        query = query.filter(Restaurant.rating >= min_rating)

        if is_open is not None:
            query = query.filter(Restaurant.is_open == is_open)

        restaurants = query.limit(50).all()

        return [
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "cuisine": r.cuisine,
                "rating": r.rating,
                "is_open": r.is_open
            }
            for r in restaurants
        ]

    finally:
        db.close()


@mcp.tool()
def get_menu(restaurant_id: str) -> list[dict]:
    """Get all dishes available at a restaurant."""

    db = SessionLocal()

    try:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            return []

        dishes = db.query(Dish).filter(
            Dish.restaurant_id == restaurant_id
        ).all()

        return [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens or [],
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating
            }
            for dish in dishes
        ]

    finally:
        db.close()

@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    allergen_acknowledged: bool = False
) -> dict:
    """Add a dish to the authenticated user's cart."""

    db = SessionLocal()

    try:
        if quantity < 1:
            return {"error": "Quantity must be at least 1"}

        user = get_authenticated_user(db)

        if not user:
            return {"error": "Authenticated user not found"}

        dish = db.query(Dish).filter(
            Dish.id == dish_id
        ).first()

        if not dish:
            return {"error": "Dish not found"}

        if user.diet == "veg" and dish.veg_type != "veg":
            return {"error": "Dish does not match your diet"}

        if user.diet == "jain" and not dish.jain_friendly:
            return {"error": "Dish is not Jain-friendly"}

        if user.diet == "eggetarian" and dish.veg_type == "nonveg":
            return {"error": "Dish does not match your diet"}

        user_allergens = {
            str(a).strip().lower()
            for a in (user.allergens or [])
        }

        dish_allergens = {
            str(a).strip().lower()
            for a in (dish.allergens or [])
        }

        matched_allergens = user_allergens.intersection(dish_allergens)

        if matched_allergens and not allergen_acknowledged:
            return {
                "warning": True,
                "requires_acknowledgement": True,
                "message": "This dish contains allergens in your profile.",
                "allergens": sorted(matched_allergens),
                "dish": dish.name
            }

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            cart = Cart(user_id=user.id)
            db.add(cart)
            db.flush()

        item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id
        ).first()

        if item:
            item.quantity += quantity
        else:
            item = CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=quantity
            )
            db.add(item)

        db.commit()

        return {
            "message": "Dish added to cart successfully",
            "dish": dish.name,
            "quantity": item.quantity,
            "price": dish.price,
            "subtotal": dish.price * item.quantity
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()



@mcp.tool()
def view_cart() -> dict:
    """View the authenticated user's cart."""
    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        if not user:
            return {"error": "Authenticated user not found"}

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            return {
                "cart_id": None,
                "items": [],
                "total": 0
            }

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        cart_items = []
        total = 0

        # Get user's saved allergens
        user_allergens = {
            str(a).strip().lower()
            for a in (user.allergens or [])
        }

        for item in items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish:
                continue

            subtotal = dish.price * item.quantity
            total += subtotal

            # Get dish allergens
            dish_allergens = {
                str(a).strip().lower()
                for a in (dish.allergens or [])
            }

            # Find matching allergens
            matched_allergens = user_allergens.intersection(
                dish_allergens
            )

            cart_items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "price": dish.price,
                "quantity": item.quantity,
                "subtotal": subtotal,
                "allergens": dish.allergens or [],
                "matched_allergens": sorted(matched_allergens)
            })

        return {
            "cart_id": cart.id,
            "items": cart_items,
            "total": total
        }

    finally:
        db.close()




@mcp.tool()
def preview_order() -> dict:
    """Preview the authenticated user's order with allergen information."""
    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        if not user:
            return {"error": "Authentication required"}

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            return {"error": "Cart is empty"}

        cart_items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        if not cart_items:
            return {"error": "Cart is empty"}

        # Get user's saved allergens
        user_allergens = {
            str(a).strip().lower()
            for a in (user.allergens or [])
        }

        items = []
        total = 0

        for item in cart_items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish:
                return {"error": f"Dish {item.dish_id} not found"}

            subtotal = dish.price * item.quantity
            total += subtotal

            # Get dish allergens
            dish_allergens = {
                str(a).strip().lower()
                for a in (dish.allergens or [])
            }

            # Find matching allergens
            matched_allergens = user_allergens.intersection(
                dish_allergens
            )

            items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": item.quantity,
                "price": dish.price,
                "subtotal": subtotal,
                "allergens": dish.allergens or [],
                "matched_allergens": sorted(matched_allergens)
            })

        confirmation_id = secrets.token_urlsafe(32)

        cart_signature = "|".join(
            sorted(
                f"{item['dish_id']}:{item['quantity']}:{item['price']}"
                for item in items
            )
        )

        confirmation = OrderConfirmation(
            user_id=user.id,
            confirmation_hash=hashlib.sha256(
                confirmation_id.encode()
            ).hexdigest(),
            total_amount=total,
            cart_signature=cart_signature,
            expires_at=datetime.utcnow() + timedelta(minutes=10),
            used=False
        )

        db.add(confirmation)
        db.commit()

        return {
            "items": items,
            "total": total,
            "confirmation_id": confirmation_id,
            "expires_in_minutes": 10,
            "requires_confirmation": True
        }

    finally:
        db.close()



@mcp.tool()
def place_order(
    confirmation_id: str,
    high_value_approved: bool = False,
    allergen_acknowledged: bool = False
) -> dict:
    """Place an order for the authenticated user using a valid confirmation ID."""

    db = SessionLocal()

    try:
        # Authenticate the user using this database session
        user = get_authenticated_user(db)

        if not user:
            return {"error": "Authentication required"}

        # Find confirmation
        confirmation_hash = hashlib.sha256(
            confirmation_id.encode()
        ).hexdigest()

        confirmation = db.query(OrderConfirmation).filter(
            OrderConfirmation.confirmation_hash == confirmation_hash,
            OrderConfirmation.user_id == user.id
        ).first()

        if not confirmation:
            return {"error": "Invalid confirmation ID"}

        if confirmation.used:
            return {"error": "Confirmation already used"}

        if confirmation.expires_at < datetime.utcnow():
            return {"error": "Confirmation expired"}

        # Get cart
        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            return {"error": "Cart is empty"}

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        if not items:
            return {"error": "Cart is empty"}

        total = 0
        signature_data = []

        # Validate cart items
        for item in items:

            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish:
                return {"error": "Dish not found"}

            if user.diet == "veg" and dish.veg_type != "veg":
                return {
                    "error": "Dish violates vegetarian preference"
                }

            if user.diet == "jain":
                if dish.veg_type != "veg" or not dish.jain_friendly:
                    return {
                        "error": "Dish is not Jain-friendly"
                    }

            if user.diet == "eggetarian":
                if dish.veg_type not in ["veg", "egg"]:
                    return {
                        "error": "Dish violates eggetarian preference"
                    }

            user_allergens = {
                str(a).strip().lower()
                for a in (user.allergens or [])
            }

            dish_allergens = {
                str(a).strip().lower()
                for a in (dish.allergens or [])
            }

            matched_allergens = user_allergens.intersection(dish_allergens)

            if matched_allergens and not allergen_acknowledged:
                return {
                    "warning": True,
                    "requires_acknowledgement": True,
                    "message": "Your order contains dishes with allergens in your profile.",
                    "dish": dish.name,
                    "allergens": sorted(matched_allergens)
                }


            restaurant = db.query(Restaurant).filter(
                Restaurant.id == dish.restaurant_id
            ).first()

            if not restaurant or not restaurant.is_open:
                return {
                    "error": "Restaurant is currently closed"
                }

            total += dish.price * item.quantity

            signature_data.append(
                f"{dish.id}:{item.quantity}:{dish.price}"
            )

        # Validate confirmation signature
        current_signature = "|".join(sorted(signature_data))

        if current_signature != confirmation.cart_signature:
            return {
                "error": "Cart changed. Please preview again"
            }

        if total != confirmation.total_amount:
            return {
                "error": "Order total changed. Please preview again"
            }

        if total > 2000 and not high_value_approved:
            return {
                "error": "Order exceeds ₹2,000. Additional confirmation required."
            }

        # Create order
        order = Order(
            user_id=user.id,
            total_amount=total,
            status="PLACED"
        )

        db.add(order)

        confirmation.used = True

        db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).delete()

        db.commit()
        db.refresh(order)

        return {
            "message": "Order placed successfully",
            "order_id": order.id,
            "total_amount": total,
            "status": order.status
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()


@mcp.tool()
def track_order(order_id: int) -> dict:
    """Track the authenticated user's order."""

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        if not user:
            return {"error": "Authentication required"}

        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id
        ).first()

        if not order:
            return {"error": "Order not found"}

        return {
            "order_id": order.id,
            "total_amount": order.total_amount,
            "status": order.status,
            "created_at": order.created_at.isoformat()
        }

    finally:
        db.close()

@mcp.tool()
def cancel_order(order_id: int) -> dict:
    """Cancel an order belonging to the authenticated user."""

    db = SessionLocal()

    try:
        user = get_authenticated_user(db)

        if not user:
            return {"error": "Authentication required"}

        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id
        ).first()

        if not order:
            return {"error": "Order not found"}

        if order.status != "PLACED":
            return {"error": "Order cannot be cancelled"}

        order.status = "CANCELLED"
        db.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "status": order.status
        }

    except Exception as e:
        db.rollback()
        return {"error": str(e)}

    finally:
        db.close()

# Start server AFTER registering tools
if __name__ == "__main__":
    import os

    port = int(os.environ.get("PORT", 8001))

    mcp.settings.host = "0.0.0.0"
    mcp.settings.port = port

    mcp.run(transport="streamable-http")
