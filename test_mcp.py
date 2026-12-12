"""Contract test with a local test server, no game connection."""

from mcp.server.fastmcp import FastMCP
from mcp_check import inspect_game
import asyncio, sys

app = FastMCP("contract")


@app.tool()
def native_status() -> str:
    return "test status"


@app.tool()
def native_inspect() -> str:
    return "test inspect"


if __name__ == "__main__":
    if len(sys.argv) > 1:
        app.run()
    else:
        asyncio.run(inspect_game([sys.executable, __file__, "serve"]))
