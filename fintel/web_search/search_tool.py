from fastmcp import Client
import asyncio
from pathlib import Path

SERVER_PATH = (
    Path(__file__).parent
    / "WebSense-MCP"
    / "WebSense-MCP"
    / "server.py"
)

web_client=Client(SERVER_PATH)

async def list_tools():
    async with web_client:
        response=await web_client.list_tools()

        for i in response:
            print(i)

async def web_search(query):
    async with web_client:
        result=await web_client.call_tool(
            "web_search",
            {
                "query": query,
                "limit":5,
                "include_content": True
            }
        )
        return result.data.result
