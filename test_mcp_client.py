
import sys
from pathlib import Path
import anyio

from mcp import Client, StdioServerParameters

PROJECT_ROOT = Path(__file__).resolve().parent

server_parameters = StdioServerParameters(
    command=sys.executable,
    args=[
        str(PROJECT_ROOT / "mcp_server" / "server.py")
    ]
)


async def main():

    print("Connecting to LeadPilot MCP Server...")

    async with Client(server_parameters) as client:

        print("\nMCP connection successful!")

        # Discover available MCP tools
        tools_result = await client.list_tools()

        print("\nAvailable MCP Tools:")

        for tool in tools_result.tools:
            print(f"- {tool.name}: {tool.description}")

        # Test retrieving saved leads
        print("\nTesting get_all_saved_leads...")

        result = await client.call_tool(
            "get_all_saved_leads",
            {}
        )

        print("\nMCP Tool Response:")

        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)

        if result.is_error:
            print("\nThe MCP tool returned an error.")


if __name__ == "__main__":
    anyio.run(main)
