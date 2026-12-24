
import asyncio
import getpass
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


MCP_URL = "http://127.0.0.1:8001/mcp"


def print_result(title, result):
    print("\n" + "=" * 50)
    print(title)
    print("=" * 50)

    for item in result.content:
        if hasattr(item, "text"):
            try:
                print(json.dumps(
                    json.loads(item.text),
                    indent=2
                ))
            except json.JSONDecodeError:
                print(item.text)

    if result.isError:
        print("Tool returned an error.")


def extract_json(result):
    for item in result.content:
        if hasattr(item, "text"):
            try:
                return json.loads(item.text)
            except json.JSONDecodeError:
                continue
    return {}


async def main():

    print("\nTWIGGY GENIE - MCP AUTH TEST")
    print("=" * 50)

    # Enter your backend token locally.
    token = getpass.getpass("Enter your bearer token: ")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, get_session_id):

        async with ClientSession(read, write) as session:

            # 1. Initialize MCP
            await session.initialize()
            print("\nMCP initialized successfully.")

            # 2. List all available tools
            tools = await session.list_tools()

            print("\nAvailable MCP tools:")
            for tool in tools.tools:
                print("-", tool.name)

            # 3. View cart
            cart = await session.call_tool(
                "view_cart",
                {}
            )
            print_result("View cart", cart)

            # 4. Search restaurants
            restaurants = await session.call_tool(
                "search_restaurants",
                {
                    "city": "Bengaluru",
                    "min_rating": 4,
                    "is_open": True
                }
            )
            print_result("Search restaurants", restaurants)

            # 5. Get restaurant menu
            menu = await session.call_tool(
                "get_menu",
                {
                    "restaurant_id": "R001"
                }
            )
            print_result("Get menu", menu)

            # 6. Add to cart (optional)
            add_item = input(
                "\nDo you want to add another dish? (YES/NO): "
            ).strip().upper()

            if add_item == "YES":

                dish_id = input("Enter dish ID: ").strip()

                try:
                    quantity = int(
                        input("Enter quantity: ").strip()
                    )
                except ValueError:
                    print("Invalid quantity. Skipping add to cart.")
                    quantity = 0

                if quantity > 0:
                    added = await session.call_tool(
                        "add_to_cart",
                        {
                            "dish_id": dish_id,
                            "quantity": quantity
                        }
                    )
                    print_result("Add to cart", added)

            # 7. Preview order
            preview = await session.call_tool(
                "preview_order",
                {}
            )
            print_result("Order preview", preview)

            preview_data = extract_json(preview)

            confirmation_id = preview_data.get(
                "confirmation_id"
            )

            if preview.isError or not confirmation_id:
                print("\nOrder preview failed.")
                return

            print("\nConfirmation ID generated successfully.")

            # 8. Ask for user approval
            approval = input(
                "\nType YES to place this order: "
            ).strip()

            if approval != "YES":
                print("\nOrder cancelled by user.")
                return

            # 9. Place order
            order = await session.call_tool(
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "high_value_approved": False
                }
            )

            print_result("Place order", order)

            if order.isError:
                print("\nOrder placement failed.")
                return

            order_data = extract_json(order)

            order_id = order_data.get("order_id")

            if not order_id:
                print("\nCould not retrieve order ID.")
                return

            # 10. Track order
            tracking = await session.call_tool(
                "track_order",
                {
                    "order_id": order_id
                }
            )

            print_result("Track order", tracking)

            # 11. Ask before cancelling
            cancel_approval = input(
                "\nDo you want to cancel this order? (YES/NO): "
            ).strip()

            if cancel_approval == "YES":

                cancellation = await session.call_tool(
                    "cancel_order",
                    {
                        "order_id": order_id
                    }
                )

                print_result(
                    "Cancel order",
                    cancellation
                )

            else:
                print("\nOrder cancellation skipped.")

            print("\n" + "=" * 50)
            print("MCP TEST COMPLETED")
            print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
