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

async def web_search(query, timeout=25):

    async def execute_search():
        async with web_client:
            result = await web_client.call_tool(
                "web_search",
                {
                    "query": query,
                    "limit": 3,
                    "include_content": False
                }
            )

            if getattr(result, "isError", False):
                raise RuntimeError("Web search MCP returned an error")

            return result.data.result

    try:
        return await asyncio.wait_for(execute_search(),timeout=timeout)

    except asyncio.TimeoutError:
        print(f"[WEB SEARCH] Timeout after {timeout}s: {query}")
        return None

    except Exception as e:
        print(f"[WEB SEARCH] Failed: {query} | {e}")
        return None
