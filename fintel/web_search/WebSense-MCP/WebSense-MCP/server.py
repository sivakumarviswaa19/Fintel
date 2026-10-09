#!/usr/bin/env python3

"""
WebMCP Server - MCP 2.x compatible web search server.

Provides:
- web_search
- url_info
- web://search/{query} resource
- search_prompt
"""

import re
from typing import Any, Dict

import aiohttp
from bs4 import BeautifulSoup
from ddgs import DDGS

from mcp.server.mcpserver import MCPServer


# Create MCP server
mcp = MCPServer("WebMCP")


async def fetch_page_content(
    session: aiohttp.ClientSession,
    url: str,
    max_length: int = 2000
) -> str:
    """Fetch and extract the main text content from a webpage."""

    try:
        async with session.get(url) as response:

            if response.status != 200:
                return f"HTTP {response.status}"

            content_type = response.headers.get(
                "content-type",
                ""
            ).lower()

            if "text/html" not in content_type:
                return "Non-HTML content"

            html = await response.text()

            soup = BeautifulSoup(
                html,
                "html.parser"
            )

            # Remove unnecessary elements
            for element in soup(["script", "style", "noscript"]):
                element.decompose()

            # Try to locate the main content
            main_content = (
                soup.find("main")
                or soup.find("article")
                or soup.find(
                    "div",
                    class_=re.compile(
                        r"content|main|article",
                        re.IGNORECASE
                    )
                )
                or soup.body
            )

            if main_content:
                text = main_content.get_text(
                    separator=" ",
                    strip=True
                )
            else:
                text = soup.get_text(
                    separator=" ",
                    strip=True
                )

            # Clean whitespace
            text = re.sub(
                r"\s+",
                " ",
                text
            ).strip()

            # Limit content size
            if len(text) > max_length:
                text = text[:max_length] + "..."

            return text

    except Exception as e:
        return f"Content extraction failed: {str(e)}"


@mcp.tool()
async def web_search(
    query: str,
    limit: int = 5,
    include_content: bool = True
) -> Dict[str, Any]:
    """
    Search the web.

    Args:
        query: Search query string.
        limit: Maximum number of results.
        include_content: Whether to fetch page content.

    Returns:
        Dictionary containing search results.
    """

    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=30),
        headers={
            "User-Agent": (
                "Mozilla/5.0 "
                "(Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 "
                "(KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        }
    ) as session:

        try:

            # Use DDGS for web search.
            search_results = DDGS().text(
                query,
                region="us-en",
                max_results=limit
            )

            results = []

            for item in search_results:

                title = item.get(
                    "title",
                    ""
                )

                url = item.get(
                    "href",
                    ""
                )

                snippet = item.get(
                    "body",
                    ""
                )

                # Search result itself is always preserved.
                result_item = {
                    "title": title,
                    "url": url,
                    "snippet": snippet
                }

                # Optionally fetch the actual webpage.
                if include_content and url:

                    content = await fetch_page_content(
                        session,
                        url
                    )

                    # Only include content if extraction
                    # actually succeeded.
                    if not content.startswith(
                        (
                            "HTTP ",
                            "Content extraction failed:",
                            "Non-HTML content"
                        )
                    ):
                        result_item["content"] = content

                results.append(result_item)

            return {
                "query": query,
                "results_count": len(results),
                "results": results
            }

        except Exception as e:

            return {
                "error": f"Search failed: {str(e)}"
            }


@mcp.tool()
async def url_info(
    url: str
) -> Dict[str, Any]:
    """
    Get information about a specific URL.

    Args:
        url: URL to analyze.

    Returns:
        Dictionary containing URL metadata and content preview.
    """

    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=30),
        headers={
            "User-Agent": (
                "Mozilla/5.0 "
                "(Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 "
                "(KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        }
    ) as session:

        try:

            async with session.head(
                url,
                allow_redirects=True
            ) as response:

                headers = dict(
                    response.headers
                )

                status = response.status
                final_url = str(response.url)

            content_info = {
                "url": final_url,
                "status_code": status,
                "content_type": headers.get(
                    "content-type",
                    "unknown"
                ),
                "content_length": headers.get(
                    "content-length",
                    "unknown"
                ),
                "server": headers.get(
                    "server",
                    "unknown"
                ),
                "last_modified": headers.get(
                    "last-modified",
                    "unknown"
                )
            }

            # Get content preview if the URL is HTML.
            if (
                "text/html"
                in content_info["content_type"].lower()
            ):

                content = await fetch_page_content(
                    session,
                    final_url,
                    max_length=500
                )

                # Only include preview if extraction succeeded.
                if not content.startswith(
                    (
                        "HTTP ",
                        "Content extraction failed:",
                        "Non-HTML content"
                    )
                ):
                    content_info["content_preview"] = content

            return content_info

        except Exception as e:

            return {
                "error": f"URL analysis failed: {str(e)}"
            }


@mcp.resource("web://search/{query}")
async def search_resource(
    query: str
) -> str:
    """
    Provide search results as a resource.
    """

    return (
        f"Search results for: {query}\n\n"
        "Use the web_search tool for actual "
        "search functionality."
    )


@mcp.prompt()
async def search_prompt(
    topic: str
) -> str:
    """
    Create a search and analysis prompt.
    """

    return f"""
Please search for information about "{topic}"
and provide a comprehensive analysis.

Use the web_search tool to gather current information, then:

1. Summarize the key findings.
2. Identify important trends or developments.
3. Provide relevant context and implications.
4. Suggest additional areas for investigation.

Focus on recent and authoritative sources
to ensure accuracy.
"""


if __name__ == "__main__":
    mcp.run()