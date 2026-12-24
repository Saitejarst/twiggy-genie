
import asyncio
import getpass
import json
import re

from agent.llm import ask_llm
from agent.tools import mcp_connection, call_mcp_tool


async def genie_agent(user_request, session):

    print("\nGenie is understanding your request...")

    prompt = f"""
Extract these details from the customer request:
- city
- minimum restaurant rating
- cuisine

Return only one JSON object.

Example:
{{
    "city": "Bengaluru",
    "min_rating": 4,
    "cuisine": "South Indian"
}}

Customer request:
{user_request}
"""

    response = ask_llm(prompt)

    try:
        match = re.search(r"\{.*?\}", response, re.DOTALL)

        if not match:
            print("Invalid LLM response.")
            return

        filters = json.loads(match.group())

    except json.JSONDecodeError:
        print("Could not understand request.")
        return

    # Current demo preferences
    user_diet = "veg"
    user_allergens = ["peanut"]
    budget = 300
    minimum_spice = 3

    print("\nSearching restaurants...")

    restaurants = await call_mcp_tool(
        session,
        "search_restaurants",
        {
            "city": filters.get("city", "Bengaluru"),
            "min_rating": float(filters.get("min_rating", 0)),
            "cuisine": filters.get("cuisine", ""),
            "is_open": True
        }
    )

    if not restaurants:
        print("No restaurants found.")
        return

    print("\nMatching restaurants:")

    for restaurant in restaurants:
        print(restaurant["id"], "-", restaurant["name"])

    all_recommendations = []

    for restaurant in restaurants:

        print("\nChecking menu:", restaurant["name"])

        menu = await call_mcp_tool(
            session,
            "get_menu",
            {"restaurant_id": restaurant["id"]}
        )

        for dish in menu:

            if user_diet == "veg" and dish["veg_type"] != "veg":
                continue

            if set(user_allergens).intersection(
                dish.get("allergens", [])
            ):
                continue

            if dish["price"] > budget:
                continue

            if dish["spice_level"] < minimum_spice:
                continue

            all_recommendations.append({
                "restaurant": restaurant["name"],
                "restaurant_id": restaurant["id"],
                "dish_id": dish["id"],
                "name": dish["name"],
                "price": dish["price"],
                "spice_level": dish["spice_level"],
                "allergens": dish.get("allergens", [])
            })

    print("\nGENIE RECOMMENDATIONS")
    print("=" * 50)

    if not all_recommendations:
        print("No dishes match all your requirements.")
        return

    for number, dish in enumerate(all_recommendations, start=1):
        print(
            f"\n{number}. {dish['name']}"
            f"\n   Restaurant: {dish['restaurant']}"
            f"\n   Price: ₹{dish['price']}"
            f"\n   Spice level: {dish['spice_level']}"
        )

    # Select dish and quantity
    try:
        choice = int(input("\nSelect a dish number: "))

        if choice < 1 or choice > len(all_recommendations):
            print("Invalid dish selection.")
            return

        quantity = int(input("Enter quantity: "))

        if quantity < 1:
            print("Quantity must be at least 1.")
            return

    except ValueError:
        print("Please enter a valid number.")
        return

    selected_dish = all_recommendations[choice - 1]

    # Add dish to cart
    print("\nAdding dish to cart...")

    add_result = await call_mcp_tool(
        session,
        "add_to_cart",
        {
            "dish_id": selected_dish["dish_id"],
            "quantity": quantity
        }
    )

    print(json.dumps(add_result, indent=2))

    if any(
        isinstance(item, dict) and "error" in item
        for item in add_result
    ):
        print("Could not add dish to cart.")
        return

    # View cart
    print("\nYOUR CART")
    print("=" * 50)

    cart = await call_mcp_tool(session, "view_cart")
    print(json.dumps(cart, indent=2))

    # Preview order
    print("\nCreating order preview...")

    preview_result = await call_mcp_tool(
        session,
        "preview_order"
    )

    if not preview_result:
        print("Could not create order preview.")
        return

    preview = preview_result[0]

    if "error" in preview:
        print("Order preview failed:", preview["error"])
        return

    confirmation_id = preview.get("confirmation_id")

    if not confirmation_id:
        print("Confirmation ID missing. Cannot place order.")
        return

    print("\nORDER PREVIEW")
    print("=" * 50)

    for item in preview.get("items", []):
        print(
            f"\nDish: {item['dish_name']}"
            f"\nQuantity: {item['quantity']}"
            f"\nPrice: ₹{item['price']}"
            f"\nSubtotal: ₹{item['subtotal']}"
        )

    total = sum(
        float(item["subtotal"])
        for item in preview.get("items", [])
    )

    print("\nCalculated preview total: ₹", total)
    print("\nTotal amount: ₹", total)
    print("Confirmation expires in 10 minutes.")

    # Explicit customer confirmation
    approval = input(
        "\nDo you want to place this order? Type YES to confirm: "
    ).strip().upper()

    if approval != "YES":
        print("Order not placed. Your cart is unchanged.")
        return

    # Additional approval for orders above ₹2,000
    high_value_approved = False

    if total > 2000:
        print("\nThis order exceeds ₹2,000.")

        second_approval = input(
            "Type YES again to approve this high-value order: "
        ).strip().upper()

        if second_approval != "YES":
            print("High-value order not approved. Order not placed.")
            return

        high_value_approved = True

    # Place order
    print("\nPlacing your order...")

    order_result = await call_mcp_tool(
        session,
        "place_order",
        {
            "confirmation_id": confirmation_id,
            "high_value_approved": high_value_approved
        }
    )

    print("\nORDER RESULT")
    print("=" * 50)
    print(json.dumps(order_result, indent=2))

    # Track order after successful placement
    if order_result and isinstance(order_result[0], dict):

        order_id = order_result[0].get("order_id")

        if order_id and not order_result[0].get("error"):

            track_now = input(
                "\nTrack this order now? Type YES: "
            ).strip().upper()

            if track_now == "YES":

                print("\nTracking your order...")

                tracking = await call_mcp_tool(
                    session,
                    "track_order",
                    {"order_id": int(order_id)}
                )

                print("\nORDER TRACKING")
                print("=" * 50)
                print(json.dumps(tracking, indent=2))

            else:
                print("You can track your order later.")

        else:
            print("Order was not placed successfully.")

    else:
        print("Could not verify the order result.")


async def main():

    token = getpass.getpass("Enter bearer token: ")

    request = input("\nWhat food are you looking for? ")

    async with mcp_connection(token) as session:
        await genie_agent(request, session)


if __name__ == "__main__":
    asyncio.run(main())
