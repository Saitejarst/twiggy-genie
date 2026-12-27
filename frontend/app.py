import sys
from pathlib import Path
import asyncio
import requests
import streamlit as st
import traceback

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agent.agent import extract_filters, get_recommendations
from agent.tools import mcp_connection, call_mcp_tool

API_URL = "https://twiggy-genie-t909.onrender.com"

DIET_MAP = {
    "Vegetarian": "veg",
    "Jain": "jain",
    "Eggetarian": "eggetarian",
    "Non-Vegetarian": "nonveg"
}


def login_user(email, password):
    response = requests.post(
        f"{API_URL}/api/auth/login",
        json={"email": email, "password": password},
        timeout=20
    )
    if not response.ok:
        try:
            message = response.json().get("detail", "Login failed")
        except ValueError:
            message = response.text or "Login failed"
        raise Exception(message)
    return response.json()


def register_user(name, email, password, diet, city, budget, allergens):
    response = requests.post(
        f"{API_URL}/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "diet": diet,
            "city": city,
            "budget": budget,
            "allergens": allergens
        },
        timeout=20
    )
    if not response.ok:
        try:
            message = response.json().get("detail", "Registration failed")
        except ValueError:
            message = response.text or "Registration failed"
        raise Exception(message)
    return response.json()


async def search_food(prompt, token, city, diet, allergens, budget):
    filters = extract_filters(prompt)
    filters["city"] = city
    async with mcp_connection(token) as session:
        recommendations = await get_recommendations(
            session=session,
            filters=filters,
            budget=budget,
            min_spice=0,
            max_spice=5,
            diet=diet,
            allergens=allergens
        )
    return recommendations


async def add_dish_to_cart(
    token, dish_id, quantity, allergen_acknowledged=False
):
    async with mcp_connection(token) as session:
        result = await call_mcp_tool(
            session,
            "add_to_cart",
            {
                "dish_id": dish_id,
                "quantity": quantity,
                "allergen_acknowledged": allergen_acknowledged
            }
        )

        response = result
        if isinstance(response, list) and response:
            response = response[0]

        if isinstance(response, dict) and "result" in response:
            response = response["result"]

        if isinstance(response, dict) and response.get("warning"):
            return result, None

        cart = await call_mcp_tool(session, "view_cart")

    return result, cart

async def preview_checkout(token):
    async with mcp_connection(token) as session:
        return await call_mcp_tool(session, "preview_order")


async def place_checkout_order(
    token,
    confirmation_id,
    high_value_approved,
    allergen_acknowledged=False
):
    async with mcp_connection(token) as session:
        return await call_mcp_tool(
            session,
            "place_order",
            {
                "confirmation_id": confirmation_id,
                "high_value_approved": high_value_approved,
                "allergen_acknowledged": allergen_acknowledged
            }
        )

async def track_checkout_order(token, order_id):
    async with mcp_connection(token) as session:
        return await call_mcp_tool(
            session, "track_order", {"order_id": int(order_id)}
        )

async def cancel_checkout_order(token, order_id):
    async with mcp_connection(token) as session:
        return await call_mcp_tool(
            session,
            "cancel_order",
            {"order_id": int(order_id)}
        )


st.set_page_config(
    page_title="Twiggy Genie",
    page_icon="🍊",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#fffdfb;color:#29231f;}
.block-container {max-width:1180px;padding-top:1.25rem;padding-bottom:3rem;}
h1,h2,h3 {color:#29231f;letter-spacing:-.7px;}
[data-testid="stSidebar"] {background:#fff3eb;border-right:1px solid #f1dfd2;}
.stButton>button {
  background:#ed5638;color:white;border:1px solid #ed5638;
  border-radius:999px;min-height:42px;font-weight:700;padding:0 20px;
}
.stButton>button:hover {background:#d9472b;border-color:#d9472b;color:white;}
.stTextInput input {
  color:#24201e !important;background:#ffffff !important;
  caret-color:#24201e !important;border:1px solid #eadfd8 !important;
  border-radius:16px !important;min-height:48px;
}
.stTextInput input::placeholder {color:#89817c !important;opacity:1 !important;}
.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div {
  background:#fff !important;border-radius:12px;border-color:#eadfd8;
}
.hero {
  background:linear-gradient(110deg,#fff0df 0%,#ffe5d3 100%);
  border:1px solid #f4ddcd;border-radius:26px;padding:34px 36px;
  margin:10px 0 25px 0;position:relative;overflow:hidden;
}
.hero-kicker {color:#d94d30;font-size:12px;font-weight:800;letter-spacing:1.5px;margin-bottom:12px;}
.hero-title {font-size:clamp(30px,4vw,48px);line-height:1.08;font-weight:800;color:#29211d;letter-spacing:-1.8px;}
.hero-title em {font-family:Georgia,serif;color:#df5638;font-weight:500;}
.hero-copy {font-size:16px;color:#705d51;margin-top:12px;max-width:580px;}
.hero-art {font-size:86px;text-align:center;line-height:1.25;filter:drop-shadow(0 8px 10px #b9825c33);}
.section-heading {font-size:25px;font-weight:800;letter-spacing:-.8px;color:#29231f;margin:18px 0 5px;}
.section-sub {color:#81766f;font-size:14px;margin-bottom:14px;}
.cuisine-tile {
  text-align:center;background:#fff;border:1px solid #f0e5df;
  border-radius:18px;padding:14px 5px 12px;min-height:112px;
}
.cuisine-icon {font-size:35px;margin-bottom:5px;}
.cuisine-name {font-size:13px;font-weight:700;color:#302721;}
.dish-card {
  background:white;border:1px solid #f0e5df;border-radius:18px;
  padding:17px 18px;min-height:175px;box-shadow:0 3px 14px #5c34200a;
}
.dish-name {font-size:17px;font-weight:800;color:#30251f;margin-bottom:6px;}
.dish-meta {font-size:13px;color:#82736a;margin:4px 0;}
.dish-price {font-size:21px;font-weight:800;color:#df5638;margin-top:12px;}
.pill {display:inline-block;background:#fff;border:1px solid #f1d7c9;color:#c84d31;border-radius:99px;padding:6px 12px;font-size:12px;font-weight:700;margin-right:6px;}
div[data-testid="stVerticalBlockBorderWrapper"] {border-color:#f0e2d8;border-radius:16px;}
[data-testid="stMetric"] {
  background:#fff7f1 !important;border:1px solid #efcdbb !important;
  border-radius:16px;padding:15px;
}
[data-testid="stMetric"] label,
[data-testid="stMetric"] [data-testid="stMetricLabel"],
[data-testid="stMetric"] [data-testid="stMetricValue"] {
  color:#29231f !important;opacity:1 !important;
}
.total-panel {
  background:#fff2e8;border:1px solid #efcdbb;border-radius:16px;
  padding:18px 20px;margin:12px 0;color:#29231f;
}
.total-label {font-size:13px;font-weight:700;color:#7a6254;}
.total-value {font-size:32px;font-weight:900;color:#df5638;line-height:1.3;}
.track-panel {
  background:#fff7f1;border:1px solid #efdfd4;border-radius:18px;
  padding:18px;margin:12px 0;color:#29231f;
}
.track-status {font-size:23px;font-weight:900;color:#df5638;margin:4px 0;}
.track-step {padding:10px 12px;border-radius:12px;margin:7px 0;background:#fff;border:1px solid #eee2da;color:#6d625b;}
.track-step.done {background:#fff0e7;border-color:#efc5ad;color:#a83f25;font-weight:700;}
hr {border-color:#f0e5df;}

/* Force readable text on the light Twiggy theme */
.stApp, .stApp p, .stApp span, .stApp label,
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li {
  color:#29231f !important;
}
[data-testid="stSidebar"],
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
  color:#29231f !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea {
  color:#29231f !important;
  -webkit-text-fill-color:#29231f !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div {
  background:#ffffff !important;
  border:1px solid #d9c8bd !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] svg {
  fill:#51443c !important;
}
.stTextInput input {
  color:#24201e !important;
  -webkit-text-fill-color:#24201e !important;
  background:#ffffff !important;
}
.stTextInput input::placeholder {
  color:#756b65 !important;
  -webkit-text-fill-color:#756b65 !important;
  opacity:1 !important;
}
.stTextInput label, .stSelectbox label, .stNumberInput label,
.stMultiSelect label {
  color:#29231f !important;
}
::selection {
  background:#f7c8b5 !important;
  color:#29231f !important;
}
</style>
""", unsafe_allow_html=True)

# Session state
defaults = {
    "messages": [],
    "recommendations": [],
    "genie_token": None,
    "token_profile": None,
    "cart": [],
    "order_preview": None,
    "placed_order": None,
    "search_query": ""
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Login and registration gate: users must authenticate before ordering.
if not st.session_state.genie_token:
    st.markdown("# 🍊 Welcome to Twiggy Genie")
    st.caption("Sign in or create an account to start ordering.")

    login_tab, register_tab = st.tabs(["Login", "Create account"])

    with login_tab:
        with st.form("twiggy_login_form"):
            login_email = st.text_input("Email address", key="login_email")
            login_password = st.text_input(
                "Password", type="password", key="login_password"
            )
            login_submitted = st.form_submit_button("Login", use_container_width=True)

        if login_submitted:
            if not login_email.strip() or not login_password:
                st.error("Enter your email and password.")
            else:
                try:
                    with st.spinner("Signing you in..."):
                        login_result = login_user(login_email.strip(), login_password)
                    st.session_state.genie_token = login_result["access_token"]
                    st.session_state.auth_email = login_email.strip()
                    st.success("Login successful!")
                    st.rerun()
                except Exception as error:
                    st.error(str(error))

    with register_tab:
        with st.form("twiggy_register_form"):
            register_name = st.text_input("Full name", key="register_name")
            register_email = st.text_input("Email address", key="register_email")
            register_password = st.text_input(
                "Password (at least 8 characters)",
                type="password",
                key="register_password"
            )
            register_diet_label = st.selectbox(
                "Diet preference",
                ["Vegetarian", "Jain", "Eggetarian", "Non-Vegetarian"],
                key="register_diet"
            )
            register_city = st.selectbox(
                "Delivery city",
                ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune", "Chennai"],
                key="register_city"
            )
            register_budget = st.number_input(
                "Your budget (₹)", min_value=100, max_value=5000,
                value=500, step=50, key="register_budget"
            )
            register_allergens = st.multiselect(
                "Avoid these allergens",
                ["peanut", "milk", "egg", "shellfish", "soy", "tree_nut"],
                key="register_allergens"
            )
            register_submitted = st.form_submit_button(
                "Create account", use_container_width=True
            )

        if register_submitted:
            if not register_name.strip() or not register_email.strip() or not register_password:
                st.error("Please complete all required fields.")
            elif len(register_password) < 8:
                st.error("Password must contain at least 8 characters.")
            else:
                try:
                    with st.spinner("Creating your account..."):
                        register_user(
                            register_name.strip(),
                            register_email.strip(),
                            register_password,
                            DIET_MAP[register_diet_label],
                            register_city,
                            register_budget,
                            register_allergens
                        )
                    st.success("Account created. Please log in using your email and password.")
                except Exception as error:
                    st.error(str(error))

    st.stop()


# Sidebar profile
if "saved_preferences" not in st.session_state:
    st.session_state.saved_preferences = {
        "diet": "Vegetarian",
        "city": "Bengaluru",
        "budget": 500,
        "allergens": ["egg", "milk"]
    }

saved = st.session_state.saved_preferences

# Set widget defaults from saved preferences
if "pref_diet" not in st.session_state:
    st.session_state.pref_diet = saved["diet"]
if "pref_city" not in st.session_state:
    st.session_state.pref_city = saved["city"]
if "pref_budget" not in st.session_state:
    st.session_state.pref_budget = saved["budget"]
if "pref_allergens" not in st.session_state:
    st.session_state.pref_allergens = saved["allergens"]

with st.sidebar:
    st.markdown("## ⚙️ Your preferences")

    if st.session_state.get("auth_email"):
        st.caption(f"Signed in as {st.session_state.auth_email}")

    if st.button("Log out", key="logout_button",
                 use_container_width=True):
        for key in ["genie_token", "auth_email", "recommendations",
                    "cart", "order_preview", "placed_order"]:
            st.session_state[key] = (
                None if key in ["genie_token", "auth_email",
                                "order_preview", "placed_order"] else []
            )
        st.rerun()

    st.caption("Customise your food preferences.")

    with st.form("preferences_form"):
        diet = st.selectbox(
            "Diet preference",
            ["Vegetarian", "Jain", "Eggetarian", "Non-Vegetarian"],
            key="pref_diet"
        )

        city = st.selectbox(
            "Delivery city",
            ["Bengaluru", "Mumbai", "Delhi",
             "Hyderabad", "Pune", "Chennai"],
            key="pref_city"
        )

        budget = st.number_input(
            "Your budget (₹)",
            min_value=100,
            max_value=5000,
            step=50,
            key="pref_budget"
        )

        allergens = st.multiselect(
            "Avoid these allergens",
            ["peanut", "milk", "egg", "shellfish", "soy", "tree_nut"],
            key="pref_allergens"
        )

        save_preferences = st.form_submit_button(
            "Save Preferences",
            use_container_width=True
        )

    if save_preferences:
        st.session_state.saved_preferences = {
            "diet": diet,
            "city": city,
            "budget": budget,
            "allergens": allergens
        }
        st.session_state.recommendations = []
        st.session_state.order_preview = None
        st.success("Your preferences have been applied!")
        st.rerun()

    st.caption("Your saved preferences are used for food searches.")

# Header
header_left, header_right = st.columns([5, 1])
with header_left:
    st.markdown(
        '<div style="font-size:27px;font-weight:900;color:#e65335;">🍊 twiggy '
        '<span style="font-size:14px;color:#29231f;font-weight:700;">📍 '
        + city + '</span></div>',
        unsafe_allow_html=True
    )
with header_right:
    st.markdown(
        '<div style="text-align:right;padding-top:8px;font-size:20px;">📦　👤　🛍️</div>',
        unsafe_allow_html=True
    )

# Hero area
hero_left, hero_right = st.columns([4, 1.25], vertical_alignment="center")
with hero_left:
    st.markdown(
        """
        <div class="hero">
          <div class="hero-kicker">YOUR PERSONAL FOOD ASSISTANT</div>
          <div class="hero-title">What are you<br><em>craving today?</em></div>
          <div class="hero-copy">Explore local kitchens or ask Genie to pick a meal.
          Discover dishes that match your taste, dietary preferences and budget.</div>
        </div>
        """,
        unsafe_allow_html=True
    )
with hero_right:
    st.markdown(
        '<div class="hero-art">🍛🥗<br>🥘🍚</div>',
        unsafe_allow_html=True
    )

# Apply cuisine shortcuts before the search input widget is created.
# Streamlit does not allow changing a widget's session_state key after creation.
if st.session_state.get("pending_search_query"):
    st.session_state.search_query = st.session_state.pop("pending_search_query")

# Search bar
with st.form("food_search_form", clear_on_submit=False):
    search_col, button_col = st.columns([5, 1])
    with search_col:
        prompt = st.text_input(
            "Search food or places",
            placeholder="Try: spicy vegetarian food under ₹300",
            label_visibility="collapsed",
            key="search_query"
        )
    with button_col:
        submitted = st.form_submit_button("Search", use_container_width=True)

# Search execution
if submitted and prompt.strip():
    st.session_state.messages.append({"role": "user", "content": prompt.strip()})
    preferences = st.session_state.saved_preferences

    diet = preferences["diet"]
    city = preferences["city"]
    budget = preferences["budget"]
    allergens = preferences["allergens"]

    selected_diet = DIET_MAP[diet]

    try:
        with st.spinner("Genie is finding something delicious..."):
            recommendations = asyncio.run(
                search_food(
                    prompt.strip(),
                    st.session_state.genie_token,
                    city,
                    selected_diet,
                    allergens,
                    budget
                )
            )
        st.session_state.recommendations = recommendations
        st.session_state.order_preview = None
        if recommendations:
            st.success(f"Genie found {len(recommendations)} matching dishes.")
        else:
            st.info("No matching dishes found. Try another cuisine or budget.")
    except Exception as error:
        st.error(f"Genie search error: {error}")
        st.code(traceback.format_exc())

# Cuisine shortcuts
st.markdown('<div class="section-heading">Explore cuisines</div>', unsafe_allow_html=True)
st.markdown('<div class="section-sub">Choose a craving to start your search.</div>', unsafe_allow_html=True)
cuisine_data = [
    ("🍛", "North Indian", "North Indian food"),
    ("🥞", "South Indian", "South Indian food"),
    ("🍜", "Chinese", "Chinese food"),
    ("🥗", "Healthy", "healthy vegetarian food")
]
cuisine_cols = st.columns(4)
for col, (emoji, name, query) in zip(cuisine_cols, cuisine_data):
    with col:
        st.markdown(
            f'<div class="cuisine-tile"><div class="cuisine-icon">{emoji}</div>'
            f'<div class="cuisine-name">{name}</div></div>',
            unsafe_allow_html=True
        )
        if st.button(f"Explore {name}", key=f"cuisine_{name}", use_container_width=True):
            st.session_state.pending_search_query = query
            st.rerun()

st.divider()

# Recommendations
st.markdown('<div class="section-heading">Restaurants & dishes for you</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-sub">Suggestions are filtered using your diet, allergens, city and budget.</div>',
    unsafe_allow_html=True
)


if st.session_state.recommendations:
    all_dishes = st.session_state.recommendations[:20]

    st.success(
        f"Showing {len(all_dishes)} dishes out of "
        f"{len(st.session_state.recommendations)} matching dishes."
    )
    # Display every matching dish, two per row
    for start in range(0, len(all_dishes), 2):
        cols = st.columns(2, gap="medium")

        for col, dish in zip(cols, all_dishes[start:start + 2]):
            with col:
                st.markdown(
                    f"""
                    <div class="dish-card">
                      <div class="dish-name">🍽️ {dish.get('name', 'Dish')}</div>
                      <div class="dish-meta">🏪 {dish.get('restaurant', 'Restaurant')}</div>
                      <div class="dish-meta">🌶️ Spice level: {dish.get('spice_level', 'N/A')}</div>
                      <div class="dish-price">₹{dish.get('price', '—')}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # Allow selection from every matching dish
    options = all_dishes

    st.markdown("### Add a dish to your cart")

    selected_index = st.selectbox(
        "Choose a dish",
        range(len(options)),
        format_func=lambda i: (
            f"{options[i]['name']} — "
            f"{options[i]['restaurant']} — "
            f"₹{options[i]['price']}"
        )
    )

    selected_dish = options[selected_index]
    quantity = st.number_input(
        "Quantity", min_value=1, max_value=20, value=1
    )


    if st.button("Add to cart 🛒"):
        try:
            with st.spinner("Adding to cart..."):
                result, cart = asyncio.run(
                    add_dish_to_cart(
                        st.session_state.genie_token,
                        selected_dish["dish_id"],
                        quantity
                    )
                )

            response = result
            if isinstance(response, list) and response:
                response = response[0]

            if isinstance(response, dict) and "result" in response:
                response = response["result"]

            if isinstance(response, dict) and response.get("warning"):
                st.session_state.pending_allergen_add = {
                    "dish_id": selected_dish["dish_id"],
                    "quantity": quantity,
                    "warning": response
                }
                st.rerun()

            elif isinstance(response, dict) and response.get("error"):
                st.error(response["error"])

            else:
                st.session_state.cart = cart
                st.success("Dish added to your cart.")

        except Exception as error:
            st.error(f"Cart error: {error}")
            st.code(traceback.format_exc())


# Show allergen warning and acknowledgement
pending = st.session_state.get("pending_allergen_add")

if pending:
    warning = pending["warning"]

    st.warning(
        f"⚠️ Allergen warning for {warning.get('dish', 'this dish')}"
    )

    st.write(warning.get("message", "This dish contains profile allergens."))

    st.write(
        "Matched allergens: "
        + ", ".join(warning.get("allergens", []))
    )

    st.caption(
        "Please only continue if you understand and accept this allergen risk. "
        "Acknowledgement does not make the food safe."
    )

    acknowledged = st.checkbox(
        "I understand this dish contains the listed allergens and want to continue.",
        key="add_allergen_acknowledged"
    )

    if st.button(
        "Acknowledge and add to cart",
        disabled=not acknowledged
    ):
        try:
            with st.spinner("Adding acknowledged dish..."):
                result, cart = asyncio.run(
                    add_dish_to_cart(
                        st.session_state.genie_token,
                        pending["dish_id"],
                        pending["quantity"],
                        allergen_acknowledged=True
                    )
                )

            response = result
            if isinstance(response, list) and response:
                response = response[0]

            if isinstance(response, dict) and "result" in response:
                response = response["result"]

            if isinstance(response, dict) and response.get("error"):
                st.error(response["error"])

            elif isinstance(response, dict) and response.get("warning"):
                st.warning(response.get("message", "Allergen warning remains."))

            else:
                st.session_state.cart = cart
                st.session_state.pending_allergen_add = None
                st.success("Dish added to your cart.")
                st.rerun()

        except Exception as error:
            st.error(f"Cart error: {error}")
            st.code(traceback.format_exc())

# Cart
if st.session_state.cart:
    st.divider()
    st.markdown('<div class="section-heading">🛒 Your cart</div>', unsafe_allow_html=True)
    cart_data = st.session_state.cart
    if isinstance(cart_data, list) and cart_data:
        cart_data = cart_data[0]
    if isinstance(cart_data, dict) and "result" in cart_data and isinstance(cart_data["result"], dict):
        cart_data = cart_data["result"]

    if isinstance(cart_data, dict):
        cart_items = cart_data.get("items", [])
        cart_total = cart_data.get("total", cart_data.get("total_amount", 0))
        with st.container(border=True):
            if cart_items:
                for item in cart_items:
                    item_name = item.get("dish_name", item.get("name", "Dish"))
                    item_qty = item.get("quantity", 1)
                    item_price = float(item.get("price", 0))
                    item_subtotal = float(item.get("subtotal", item_price * item_qty))
                    item_col, qty_col, price_col = st.columns([4, 1, 2])
                    with item_col:
                        st.markdown(f"**🍽️ {item_name}**")
                        st.caption(f"₹{item_price:,.2f} each")
                    with qty_col:
                        st.markdown(f"**× {item_qty}**")
                    with price_col:
                        st.markdown(
                            f"<div style='text-align:right;font-size:17px;font-weight:800;color:#df5638;'>₹{item_subtotal:,.2f}</div>",
                            unsafe_allow_html=True
                        )
                    st.divider()
            else:
                st.info("Your cart is empty.")
            st.markdown(
                f"<div style='display:flex;justify-content:space-between;align-items:center;"
                f"padding:8px 2px;color:#29231f;'><span style='font-size:17px;font-weight:800;'>Total</span>"
                f"<span style='font-size:25px;font-weight:900;color:#df5638;'>₹{float(cart_total):,.2f}</span></div>",
                unsafe_allow_html=True
            )
    else:
        st.warning("Cart information could not be displayed. Please refresh your cart.")

    if st.button("Preview my order"):
        try:
            with st.spinner("Preparing your order preview..."):
                result = asyncio.run(preview_checkout(st.session_state.genie_token))
            if result and isinstance(result[0], dict):
                preview = result[0]
                if "error" in preview:
                    st.error(preview["error"])
                else:
                    st.session_state.order_preview = preview
            else:
                st.error("Could not generate order preview.")
        except Exception as error:
            st.error(f"Preview error: {error}")
            st.code(traceback.format_exc())

# Preview and confirmation
if st.session_state.order_preview:
    preview = st.session_state.order_preview
    st.markdown('<div class="section-heading">📋 Review your order</div>', unsafe_allow_html=True)
    items = preview.get("items", [])
    total = float(preview.get(
        "total",
        sum(float(item.get("subtotal", 0)) for item in items)
    ))

    with st.container(border=True):
        if items:
            for item in items:
                item_name = item.get("dish_name", item.get("name", "Dish"))
                item_qty = int(item.get("quantity", 1))
                item_price = float(item.get("price", 0))
                item_subtotal = float(
                    item.get("subtotal", item_price * item_qty)
                )
                item_col, qty_col, price_col = st.columns([4, 1, 2])
                with item_col:
                    st.markdown(f"**🍽️ {item_name}**")
                    st.caption(f"₹{item_price:,.2f} each")
                with qty_col:
                    st.markdown(f"**× {item_qty}**")
                with price_col:
                    st.markdown(
                        f"<div style='text-align:right;font-size:17px;"
                        f"font-weight:800;color:#df5638;'>₹{item_subtotal:,.2f}</div>",
                        unsafe_allow_html=True
                    )
                st.divider()
        else:
            st.info("No items were returned in this order preview.")
        st.markdown(
            f"<div style='display:flex;justify-content:space-between;"
            f"align-items:center;padding:8px 2px;color:#29231f;'>"
            f"<span style='font-size:17px;font-weight:800;'>Order total</span>"
            f"<span style='font-size:25px;font-weight:900;color:#df5638;'>"
            f"₹{total:,.2f}</span></div>",
            unsafe_allow_html=True
        )
    st.markdown(
        f'<div class="total-panel"><div class="total-label">TOTAL AMOUNT</div>'
        f'<div class="total-value">₹{total:,.2f}</div></div>',
        unsafe_allow_html=True
    )
    confirmation_id = preview.get("confirmation_id")
    if not confirmation_id:
        st.error("Order confirmation ID is missing.")
    else:
        confirmed = st.checkbox(
            "I have reviewed my order and want to place it.",
            key="order_confirmed"
        )
        high_value_approved = False
        over_budget_approved = False

        if total > float(budget):
            over_by = total - float(budget)
            st.warning(
                f"⚠️ Your cart total (₹{total:,.2f}) is above your selected "
                f"budget (₹{float(budget):,.2f}) by ₹{over_by:,.2f}. "
                "Please review your quantities or dishes before ordering."
            )
            over_budget_approved = st.checkbox(
                "I understand this order is over my budget and want to continue.",
                key="over_budget_approved"
            )

        if total > 2000:
            st.warning("Your order also exceeds ₹2,000. Additional approval is required.")
            high_value_approved = st.checkbox(
                "I approve this order above ₹2,000.",
                key="high_value_approved"
            )
        if st.button(
            "Confirm and place order",
            disabled=(
                not confirmed
                or (total > float(budget) and not over_budget_approved)
                or (total > 2000 and not high_value_approved)
            )
        ):
            try:
                with st.spinner("Placing your order..."):
                    result = asyncio.run(
                        place_checkout_order(
                            st.session_state.genie_token,
                            confirmation_id,
                            high_value_approved,
                            allergen_acknowledged=True
                        )
                    )
                if result and isinstance(result[0], dict):
                    order = result[0]
                    if "error" in order:
                        st.error(f"Order rejected: {order['error']}")
                    elif order.get("order_id"):
                        st.session_state.placed_order = order
                        st.session_state.order_preview = None
                        st.session_state.cart = []
                        st.success("🎉 Your order has been placed!")
                    else:
                        st.error("Unexpected order response.")
                        st.json(order)
                else:
                    st.error("MCP returned an empty order response.")
            except Exception as error:
                st.error(f"Order error: {error}")
                st.code(traceback.format_exc())

# Order tracking
if st.session_state.placed_order:
    order = st.session_state.placed_order
    st.divider()
    st.markdown('<div class="section-heading">🎉 Your order is confirmed</div>', unsafe_allow_html=True)
    order_id = order.get("order_id")
    order_total = order.get("total_amount", order.get("total", 0))
    order_status = str(order.get("status", "PLACED")).upper()

    st.markdown(
        f'<div class="total-panel"><div class="total-label">ORDER #{order_id} · TOTAL AMOUNT</div>'
        f'<div class="total-value">₹{float(order_total):,.2f}</div>'
        f'<div style="color:#66564d;font-weight:700;">Current status: {order_status}</div></div>',
        unsafe_allow_html=True
    )

    if order_id and st.button("Track my order"):
        try:
            with st.spinner("Checking order status..."):
                tracking_result = asyncio.run(
                    track_checkout_order(st.session_state.genie_token, order_id)
                )

            # MCP responses can be returned as a list containing a JSON object.
            tracking = tracking_result
            if isinstance(tracking, list) and tracking:
                tracking = tracking[0]
            if isinstance(tracking, dict) and "result" in tracking and isinstance(tracking["result"], dict):
                tracking = tracking["result"]

            if isinstance(tracking, dict) and tracking.get("error"):
                st.error(f"Tracking error: {tracking['error']}")
            elif isinstance(tracking, dict):
                current_status = str(
                    tracking.get("status", order_status)
                ).upper()
                tracked_total = tracking.get(
                    "total_amount", tracking.get("total", order_total)
                )
                st.markdown("### 📦 Order tracking")
                st.markdown(
                    f'<div class="track-panel">'
                    f'<div class="total-label">ORDER #{tracking.get("order_id", order_id)}</div>'
                    f'<div class="track-status">{current_status.replace("_", " ")}</div>'
                    f'<div style="font-size:18px;font-weight:800;color:#29231f;">Total: ₹{float(tracked_total):,.2f}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )

                stages = [
                    "PLACED", "ACCEPTED", "PREPARING",
                    "OUT_FOR_DELIVERY", "DELIVERED"
                ]
                if current_status in stages:
                    current_index = stages.index(current_status)
                    for index, stage in enumerate(stages):
                        done_class = "done" if index <= current_index else ""
                        marker = "✓" if index <= current_index else "○"
                        st.markdown(
                            f'<div class="track-step {done_class}">'
                            f'{marker}　{stage.replace("_", " ")}</div>',
                            unsafe_allow_html=True
                        )
                elif current_status == "CANCELLED":
                    st.warning("This order has been cancelled.")
                else:
                    st.info(f"Order status: {current_status}")
            else:
                st.warning("The tracking service returned an unexpected response.")
                st.write(tracking_result)
        except Exception as error:
            st.error(f"Tracking error: {error}")
            st.code(traceback.format_exc())


    if order_status == "PLACED":
        if st.button("Cancel Order", key="cancel_order_button"):
            try:
                with st.spinner("Cancelling order..."):
                    result = asyncio.run(
                        cancel_checkout_order(
                            st.session_state.genie_token,
                            order_id
                        )
                    )

                response = result[0] if result else {}

                if isinstance(response, dict) and response.get("status") == "CANCELLED":
                    st.session_state.placed_order["status"] = "CANCELLED"
                    st.success("Order cancelled successfully!")
                    st.rerun()
                else:
                    st.error(f"Cancellation failed: {response}")

            except Exception as error:
                st.error(f"Cancellation error: {error}")


# Ask Genie helper
with st.expander("✨ Ask Genie — chat-style search"):
    st.caption("Describe what you want in your own words.")
    genie_prompt = st.text_input(
        "Your craving",
        placeholder="Example: Show me spicy vegetarian food under ₹300",
        key="genie_chat_prompt"
    )
    if st.button("Ask Genie", key="ask_genie_button"):
        if genie_prompt.strip():
            st.session_state.pending_search_query = genie_prompt.strip()
            st.rerun()