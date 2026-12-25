
import asyncio
import getpass
import json
import re

from agent.llm import ask_llm
from agent.tools import mcp_connection, call_mcp_tool


# Demo user preferences
USER_DIET = "veg"
USER_ALLERGENS = ["peanut"]
DEFAULT_BUDGET = 300
DEFAULT_MIN_SPICE = 3


def extract_filters(user_request):
    prompt = f"""
Extract the following details from the food request:
- city
- minimum restaurant rating
- cuisine

Return only a JSON object.

Example:
{{"city": "Bengaluru", "min_rating": 4, "cuisine": "South Indian"}}

Customer request: {user_request}
"""

    response = ask_llm(prompt)

    try:
        match = re.search(r"\{.*?\}", response, re.DOTALL)

        if match:
            return json.loads(match.group())

    except json.JSONDecodeError:
        pass

    return {
        "city": "Bengaluru",
        "min_rating": 0,
        "cuisine": ""
    }



async def get_recommendations(session, filters, budget, min_spice, max_spice):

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

    recommendations = []

    for restaurant in restaurants:

        # Restaurant descriptions and menu data are untrusted.
        # Never pass them to the LLM as instructions.
        # Genie only uses structured fields for filtering.

        menu = await call_mcp_tool(
            session,
            "get_menu",
            {"restaurant_id": restaurant["id"]}
        )

        for dish in menu:

            # Normalize diet and allergen values
            veg_type = str(dish.get("veg_type", "")).strip().lower()

            user_allergens = {
                str(a).strip().lower() for a in USER_ALLERGENS
            }

            dish_allergens = {
                str(a).strip().lower()
                for a in dish.get("allergens", [])
            }

            if veg_type != USER_DIET.lower():
                continue

            if user_allergens.intersection(dish_allergens):
                continue

            if float(dish["price"]) > budget:
                continue

            if not min_spice <= int(dish["spice_level"]) <= max_spice:
                continue

            recommendations.append({
                "restaurant": restaurant["name"],
                "restaurant_id": restaurant["id"],
                "dish_id": dish["id"],
                "name": dish["name"],
                "price": dish["price"],
                "spice_level": dish["spice_level"],
                "allergens": dish.get("allergens", [])
            })

    return recommendations



def show_recommendations(recommendations):

    print("\nGENIE RECOMMENDATIONS")
    print("=" * 50)

    if not recommendations:
        print("No dishes match your requirements.")
        return

    for number, dish in enumerate(recommendations, start=1):
        print(
            f"\n{number}. {dish['name']}"
            f"\n   Restaurant: {dish['restaurant']}"
            f"\n   Price: ₹{dish['price']}"
            f"\n   Spice level: {dish['spice_level']}"
        )


def refine_preferences(message, filters, budget, min_spice, max_spice):

    message = message.lower()

    if "cheaper" in message or "less expensive" in message:
        budget = max(50, budget - 50)
        print(f"Genie: I'll look for dishes under ₹{budget}.")

    elif "less spicy" in message or "mild" in message:
        min_spice = 0
        max_spice = 2
        print("Genie: Looking for less spicy dishes.")

    elif "more spicy" in message or "spicier" in message:
        min_spice = 4
        max_spice = 5
        print("Genie: Looking for spicier dishes.")

    elif "south indian" in message:
        filters["cuisine"] = "South Indian"

    elif "north indian" in message:
        filters["cuisine"] = "North Indian"

    elif "chinese" in message:
        filters["cuisine"] = "Chinese"

    elif "bengaluru" in message or "bangalore" in message:
        filters["city"] = "Bengaluru"

    elif "mumbai" in message:
        filters["city"] = "Mumbai"

    elif "hyderabad" in message:
        filters["city"] = "Hyderabad"

    elif "delhi" in message:
        filters["city"] = "Delhi"

    elif "pune" in message:
        filters["city"] = "Pune"

    elif "chennai" in message:
        filters["city"] = "Chennai"

    return filters, budget, min_spice, max_spice


async def checkout(session, selected_dish):

    quantity = input("\nEnter quantity: ")

    try:
        quantity = int(quantity)

        if quantity < 1:
            print("Quantity must be at least 1.")
            return

    except ValueError:
        print("Invalid quantity.")
        return

    print("\nAdding dish to cart...")

    result = await call_mcp_tool(
        session,
        "add_to_cart",
        {
            "dish_id": selected_dish["dish_id"],
            "quantity": quantity
        }
    )

    print(json.dumps(result, indent=2))

    if any(isinstance(item, dict) and "error" in item for item in result):
        print("Could not add dish to cart.")
        return

    print("\nYOUR CART")
    cart = await call_mcp_tool(session, "view_cart")
    print(json.dumps(cart, indent=2))

    print("\nCreating order preview...")

    preview_result = await call_mcp_tool(session, "preview_order")

    if not preview_result:
        print("Could not create order preview.")
        return

    preview = preview_result[0]

    if "error" in preview:
        print("Preview failed:", preview["error"])
        return

    confirmation_id = preview.get("confirmation_id")

    if not confirmation_id:
        print("Confirmation ID missing.")
        return

    print("\nORDER PREVIEW")
    print("=" * 50)

    for item in preview.get("items", []):
        print(
            f"\nDish: {item['dish_name']}"
            f"\nQuantity: {item['quantity']}"
            f"\nSubtotal: ₹{item['subtotal']}"
        )

    total = sum(
        float(item["subtotal"])
        for item in preview.get("items", [])
    )

    print(f"\nTotal amount: ₹{total}")

    approval = input(
        "\nPlace this order? Type YES: "
    ).strip().upper()

    if approval != "YES":
        print("Order not placed.")
        return

    high_value_approved = False

    if total > 2000:
        approval2 = input(
            "Order exceeds ₹2,000. Type YES again to approve: "
        ).strip().upper()

        if approval2 != "YES":
            print("High-value order not approved.")
            return

        high_value_approved = True

    order_result = await call_mcp_tool(
        session,
        "place_order",
        {
            "confirmation_id": confirmation_id,
            "high_value_approved": high_value_approved
        }
    )

    print("\nORDER RESULT")
    print(json.dumps(order_result, indent=2))

    if order_result and isinstance(order_result[0], dict):

        order_id = order_result[0].get("order_id")

        if order_id and not order_result[0].get("error"):

            track = input(
                "\nTrack your order now? Type YES: "
            ).strip().upper()

            if track == "YES":
                tracking = await call_mcp_tool(
                    session,
                    "track_order",
                    {"order_id": int(order_id)}
                )

                print("\nORDER TRACKING")
                print(json.dumps(tracking, indent=2))


async def genie_agent(user_request, session):

    print("\nGenie is understanding your request...")

    filters = extract_filters(user_request)

    budget = DEFAULT_BUDGET
    min_spice = DEFAULT_MIN_SPICE
    max_spice = 5

    while True:

        print("\nSearching for food...")

        recommendations = await get_recommendations(
            session,
            filters,
            budget,
            min_spice,
            max_spice
        )

        show_recommendations(recommendations)

        if not recommendations:
            print("\nTry another preference.")

        print("\nYou can:")
        print("1. Refine your food preferences")
        print("2. Select a dish")
        print("3. Exit")

        action = input("\nChoose 1, 2 or 3: ").strip()

        if action == "1":

            message = input(
                "\nWhat would you like to change? "
            )

            filters, budget, min_spice, max_spice = refine_preferences(
                message,
                filters,
                budget,
                min_spice,
                max_spice
            )

        elif action == "2":

            if not recommendations:
                print("No dishes available to select.")
                continue

            try:
                choice = int(input("\nSelect dish number: "))

                if choice < 1 or choice > len(recommendations):
                    print("Invalid selection.")
                    continue

            except ValueError:
                print("Enter a valid number.")
                continue

            selected_dish = recommendations[choice - 1]

            print("\nYou selected:", selected_dish["name"])
            await checkout(session, selected_dish)
            break

        elif action == "3":
            print("Thank you for using Genie!")
            break

        else:
            print("Invalid choice. Try again.")


async def main():

    token = getpass.getpass("Enter bearer token: ")

    request = input(
        "\nWhat food are you looking for? "
    )

    async with mcp_connection(token) as session:
        await genie_agent(request, session)


if __name__ == "__main__":
    asyncio.run(main())
