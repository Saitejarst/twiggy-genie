
import asyncio
from agent.tools import mcp_connection, call_mcp_tool

TOKEN = input("Enter your bearer token: ")

async def main():
    async with mcp_connection(TOKEN) as session:

        restaurants = await call_mcp_tool(
            session,
            "search_restaurants",
            {
                "city": "Bengaluru",
                "min_rating": 0,
                "is_open": True
            }
        )

        print("\nRESTAURANTS:", len(restaurants))

        for restaurant in restaurants[:2]:
            print("\nRestaurant:", restaurant["name"])

            menu = await call_mcp_tool(
                session,
                "get_menu",
                {"restaurant_id": restaurant["id"]}
            )

            print("Menu count:", len(menu))
            print("First dish:", menu[0] if menu else "No dishes")

asyncio.run(main())

