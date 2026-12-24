
import asyncio
import getpass
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_URL = "http://127.0.0.1:8001/mcp"
ORDER_ID = 7


def show_result(title, result):
    print("\n" + "=" * 45)
    print(title)
    print("=" * 45)

    for item in result.content:
        if hasattr(item, "text"):
            try:
                print(json.dumps(json.loads(item.text), indent=2))
            except json.JSONDecodeError:
                print(item.text)

    if result.isError:
        print("Tool returned an error.")


async def main():
    token = getpass.getpass("Enter your bearer token: ")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, get_session_id):

        async with ClientSession(read, write) as session:

            await session.initialize()
            print("\nMCP authentication successful.")

            # Test tracking
            tracking = await session.call_tool(
                "track_order",
                {"order_id": ORDER_ID}
            )

            show_result("TRACK ORDER", tracking)

            # Ask before cancellation
            approval = input(
                "\nType YES to cancel Order 7: "
            ).strip()

            if approval == "YES":

                cancellation = await session.call_tool(
                    "cancel_order",
                    {"order_id": ORDER_ID}
                )

                show_result("CANCEL ORDER", cancellation)

            else:
                print("\nCancellation skipped.")

asyncio.run(main())
