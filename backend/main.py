import secrets
from pydantic import Field
from sqlalchemy import Column, Integer, String, Float, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base
from sqlalchemy import DateTime, ForeignKey
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Depends, Header, Query
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
import hashlib
from fastapi import Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from backend.database import SessionLocal
from backend.models import User, AuthToken, Restaurant, Dish, Cart, CartItem, Order, OrderConfirmation
from backend.security import hash_password, verify_password, generate_token

app = FastAPI(title="Twiggy Genie API")
security = HTTPBearer()


def matches_diet(diet, dish):
    veg_type = (dish.veg_type or "").strip().lower()

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return veg_type == "veg" and dish.jain_friendly is True

    if diet == "eggetarian":
        return veg_type in ["veg", "egg"]

    if diet == "nonveg":
        return True

    return False


def has_allergen_conflict(user_allergens, dish_allergens):
    user_set = {
        str(item).strip().lower()
        for item in (user_allergens or [])
    }

    dish_set = {
        str(item).strip().lower()
        for item in (dish_allergens or [])
    }

    return bool(user_set.intersection(dish_set))


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    diet: str
    allergens: list[str] = []
    city: str
    address: str | None = None
    budget: float = 500

@app.post("/api/auth/register")
def register_user(data: RegisterRequest):


    db = SessionLocal()

    try:
        existing_user = db.query(User).filter(
            User.email == data.email
        ).first()

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

        allowed_diets = ["veg", "jain", "eggetarian", "nonveg"]

        if data.diet not in allowed_diets:
            raise HTTPException(
                status_code=400,
                detail="Invalid diet preference"
            )

        user = User(
            name=data.name,
            email=str(data.email),
            password_hash=hash_password(data.password),
            diet=data.diet,
            allergens=data.allergens,
            city=data.city,
            address=data.address,
            budget=data.budget
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return {
            "message": "Registration successful",
            "user_id": user.id
        }

    finally:
        db.close()

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@app.post("/api/auth/login")
def login_user(data: LoginRequest):

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.email == str(data.email)
        ).first()

        if not user or not verify_password(
            data.password, user.password_hash
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        token, token_hash, expires_at = generate_token()

        auth_token = AuthToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at
        )

        db.add(auth_token)
        db.commit()

        return {
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer",
            "expires_at": expires_at
        }

    finally:
        db.close()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    db = SessionLocal()

    try:
        auth_token = db.query(AuthToken).filter(
            AuthToken.token_hash == token_hash
        ).first()

        if not auth_token:
            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

        if auth_token.expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=401,
                detail="Token expired"
            )

        user = db.query(User).filter(
            User.id == auth_token.user_id
        ).first()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found"
            )

        return user

    finally:
        db.close()
from fastapi import Depends


@app.get("/api/auth/me")
def get_my_profile(user: User = Depends(get_current_user)):

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "diet": user.diet,
        "allergens": user.allergens,
        "city": user.city,
        "budget": user.budget
    }



class EvalTokenRequest(BaseModel):
    diet: str
    allergens: list[str] = []
    city: str
    budget: float = Field(default=500, gt=0)

@app.post("/api/eval/token")
def create_eval_token(data: EvalTokenRequest):

    db = SessionLocal()

    try:
        allowed_diets = ["veg", "jain", "eggetarian", "nonveg"]

        if data.diet not in allowed_diets:
            raise HTTPException(
                status_code=400,
                detail="Invalid diet preference"
            )

        user = User(
            name="Evaluation User",
            email=f"eval-{secrets.token_hex(8)}@twiggy.local",
            password_hash=hash_password(secrets.token_urlsafe(24)),
            diet=data.diet,
            allergens=data.allergens,
            city=data.city,
            budget=data.budget
        )

        db.add(user)
        db.flush()

        token, token_hash, expires_at = generate_token()

        auth_token = AuthToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at
        )

        db.add(auth_token)
        db.commit()

        return {
            "token": token
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

@app.get("/api/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0,
    is_open: bool | None = None,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        query = db.query(Restaurant)

        if city:
            query = query.filter(Restaurant.city == city)

        if cuisine:
            query = query.filter(Restaurant.cuisine == cuisine)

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

@app.get("/api/restaurants/{restaurant_id}/menu")
def get_restaurant_menu(
    restaurant_id: str,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == restaurant_id
        ).first()

        if not restaurant:
            raise HTTPException(
                status_code=404,
                detail="Restaurant not found"
            )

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
                "allergens": dish.allergens,
                "price": dish.price,
                "prep_minutes": dish.prep_minutes
            }
            for dish in dishes
        ]

    finally:
        db.close()
@app.get("/api/cart")
def view_cart(user: User = Depends(get_current_user)):

    db = SessionLocal()

    try:
        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            cart = Cart(user_id=user.id)
            db.add(cart)
            db.commit()
            db.refresh(cart)

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        cart_items = []
        total = 0

        for item in items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            subtotal = dish.price * item.quantity
            total += subtotal

            cart_items.append({
                "dish_id": dish.id,
                "dish_name": dish.name,
                "price": dish.price,
                "quantity": item.quantity,
                "subtotal": subtotal
            })

        return {
            "cart_id": cart.id,
            "items": cart_items,
            "total": total
        }

    finally:
        db.close()

class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, gt=0)


@app.post("/api/cart/items")
def add_to_cart(
    data: AddCartItemRequest,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            cart = Cart(user_id=user.id)
            db.add(cart)
            db.commit()
            db.refresh(cart)

        dish = db.query(Dish).filter(
            Dish.id == data.dish_id
        ).first()

        if not dish:
            raise HTTPException(
                status_code=404,
                detail="Dish not found"
            )

        # Check user's diet preference
        if not matches_diet(user.diet, dish):
            raise HTTPException(
                status_code=400,
                detail="Dish does not match your diet preference"
            )

        # Check allergens
        if has_allergen_conflict(user.allergens, dish.allergens):
            raise HTTPException(
                status_code=400,
                detail="Dish contains your allergen"
            )

        item = db.query(CartItem).filter(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id
        ).first()

        if item:
            item.quantity += data.quantity
        else:
            item = CartItem(
                cart_id=cart.id,
                dish_id=dish.id,
                quantity=data.quantity
            )
            db.add(item)
            db.flush()

        cart_items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        total = 0

        for cart_item in cart_items:
            cart_dish = db.query(Dish).filter(
                Dish.id == cart_item.dish_id
            ).first()

            total += cart_dish.price * cart_item.quantity

        # Check user budget
        budget_warning = None

        if total > user.budget:
            budget_warning = (
                f"Your cart total ₹{total} exceeds "
                f"your budget of ₹{user.budget}"
            )

        db.commit()

        return {
            "message": "Dish added to cart successfully",
            "dish": dish.name,
            "quantity": item.quantity,
            "cart_total": total,
            "budget": user.budget,
            "budget_warning": budget_warning
        }

    finally:
        db.close()



@app.get("/api/orders/{order_id}")
def track_order(
    order_id: int,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id
        ).first()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        return {
            "order_id": order.id,
            "total_amount": order.total_amount,
            "status": order.status,
            "created_at": order.created_at
        }

    finally:
        db.close()

@app.post("/api/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id
        ).first()

        if not order:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if order.status != "PLACED":
            raise HTTPException(
                status_code=400,
                detail="Order cannot be cancelled"
            )

        order.status = "CANCELLED"
        db.commit()

        return {
            "message": "Order cancelled successfully",
            "order_id": order.id,
            "status": order.status
        }

    finally:
        db.close()

@app.post("/api/orders/{order_id}/advance")
def advance_order(
    order_id: int,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user.id
        ).first()

        if not order:
            raise HTTPException(404, "Order not found")

        statuses = [
            "PLACED",
            "ACCEPTED",
            "PREPARING",
            "OUT_FOR_DELIVERY",
            "DELIVERED"
        ]

        if order.status not in statuses:
            raise HTTPException(400, "Order cannot be advanced")

        current_index = statuses.index(order.status)

        if current_index == len(statuses) - 1:
            raise HTTPException(400, "Order already delivered")

        order.status = statuses[current_index + 1]
        db.commit()

        return {
            "order_id": order.id,
            "status": order.status
        }

    finally:
        db.close()

@app.post("/api/orders/preview")
def preview_order(user: User = Depends(get_current_user)):

    db = SessionLocal()

    try:
        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            raise HTTPException(400, "Cart is empty")

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        if not items:
            raise HTTPException(400, "Cart is empty")

        total = 0
        cart_signature_data = []

        for item in items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish:
                raise HTTPException(400, "Dish not found")

            total += dish.price * item.quantity

            cart_signature_data.append(
                f"{dish.id}:{item.quantity}:{dish.price}"
            )

        cart_signature = "|".join(sorted(cart_signature_data))

        confirmation_id = secrets.token_urlsafe(32)

        confirmation_hash = hashlib.sha256(
            confirmation_id.encode()
        ).hexdigest()

        confirmation = OrderConfirmation(
            user_id=user.id,
            confirmation_hash=confirmation_hash,
            total_amount=total,
            cart_signature=cart_signature,
            expires_at=datetime.utcnow() + timedelta(minutes=10),
            used=False
        )

        db.add(confirmation)
        db.commit()

        return {
            "message": "Order preview created",
            "items": [
                {
                    "dish_id": item.dish_id,
                    "quantity": item.quantity
                }
                for item in items
            ],
            "total_amount": total,
            "confirmation_id": confirmation_id,
            "expires_in_minutes": 10,
            "requires_confirmation": True
        }

    finally:
        db.close()

class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    high_value_approved: bool = False

@app.post("/api/orders/place")
def place_order(
    data: PlaceOrderRequest,
    user: User = Depends(get_current_user)
):
    db = SessionLocal()

    try:
        confirmation_hash = hashlib.sha256(
            data.confirmation_id.encode()
        ).hexdigest()

        confirmation = db.query(OrderConfirmation).filter(
            OrderConfirmation.confirmation_hash == confirmation_hash,
            OrderConfirmation.user_id == user.id
        ).first()

        if not confirmation:
            raise HTTPException(400, "Invalid confirmation ID")

        if confirmation.used:
            raise HTTPException(400, "Confirmation already used")

        if confirmation.expires_at < datetime.utcnow():
            raise HTTPException(400, "Confirmation expired")

        cart = db.query(Cart).filter(
            Cart.user_id == user.id
        ).first()

        if not cart:
            raise HTTPException(400, "Cart is empty")

        items = db.query(CartItem).filter(
            CartItem.cart_id == cart.id
        ).all()

        if not items:
            raise HTTPException(400, "Cart is empty")

        total = 0
        signature_data = []

        for item in items:
            dish = db.query(Dish).filter(
                Dish.id == item.dish_id
            ).first()

            if not dish:
                raise HTTPException(400, "Dish not found")
            
            # Recheck dietary preference
            if not matches_diet(user.diet, dish):
                raise HTTPException(
                    status_code=400,
                    detail="Order contains a dish that violates your diet preference"
                )

            # Check restaurant availability
            restaurant = db.query(Restaurant).filter(
                Restaurant.id == dish.restaurant_id
            ).first()

            if not restaurant or not restaurant.is_open:
                raise HTTPException(
                    status_code=400,
                    detail=f"{restaurant.name if restaurant else 'Restaurant'} is currently closed"
                )

            # Recheck allergens before checkout
            if has_allergen_conflict(user.allergens, dish.allergens):
                raise HTTPException(
                    status_code=400,
                    detail="Order contains one of your allergens"
                )    

            total += dish.price * item.quantity

            signature_data.append(
                f"{dish.id}:{item.quantity}:{dish.price}"
            )

        current_signature = "|".join(sorted(signature_data))

        if current_signature != confirmation.cart_signature:
            raise HTTPException(
                400,
                "Cart changed. Please preview your order again"
            )

        if total != confirmation.total_amount:
            raise HTTPException(
                400,
                "Order total changed. Please preview again"
            )
        if total > 2000 and not data.high_value_approved:
            raise HTTPException(
                status_code=400,
                detail="Order exceeds ₹2,000. Additional user confirmation required."
            )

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

    finally:
        db.close()