
import json
from contextlib import asynccontextmanager

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

MCP_URL = "http://127.0.0.1:8001/mcp"


@asynccontextmanager
async def mcp_connection(token):
    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, get_session_id):

        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Connected to Genie MCP server.")
            yield session


async def call_mcp_tool(session, tool_name, arguments=None):
    result = await session.call_tool(
        tool_name,
        arguments or {}
    )

    output = []

    for item in result.content:
        if hasattr(item, "text"):
            try:
                data = json.loads(item.text)

                if isinstance(data, list):
                    output.extend(data)
                else:
                    output.append(data)

            except json.JSONDecodeError:
                output.append(item.text)

    return output
