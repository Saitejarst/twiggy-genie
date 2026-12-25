
import asyncio
import getpass

from agent.tools import mcp_connection, call_mcp_tool

async def main():

    token = getpass.getpass("Enter bearer token: ")

    async with mcp_connection(token) as session:

        restaurants = await call_mcp_tool(
            session,
            "search_restaurants",
            {
                "city": "Bengaluru",
                "min_rating": 0,
                "cuisine": "",
                "is_open": True
            }
        )

        print("Restaurants found:", len(restaurants))

        if not restaurants:
            print("FAIL: No restaurants returned.")
            return

        restaurant = restaurants[0]

        print("\nRestaurant information:")
        print(restaurant)

        if "description" in restaurant:
            print("FAIL: Description is exposed to the agent.")
        else:
            print("PASS: Restaurant description is not exposed.")

        menu = await call_mcp_tool(
            session,
            "get_menu",
            {"restaurant_id": restaurant["id"]}
        )

        print("\nMenu dishes:", len(menu))

        if menu:
            print("Sample dish:", menu[0])

            if "description" not in menu[0]:
                print("PASS: Menu does not expose descriptions.")
            else:
                print("CHECK: Menu contains a description field.")

asyncio.run(main())
