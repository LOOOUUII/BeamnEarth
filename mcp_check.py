"""Read-only smoke test for eric-rolph/beamng-mcp."""

import asyncio, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def inspect_game(command):
    async with stdio_client(
        StdioServerParameters(command=command[0], args=command[1:])
    ) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            names = {tool.name for tool in (await client.list_tools()).tools}
            for name in ("native_status", "native_inspect"):
                if name not in names:
                    raise RuntimeError("Tool fehlt: " + name)
                result = await client.call_tool(name, {})
                print(result.model_dump_json())
                if result.isError:
                    raise RuntimeError(name)


if __name__ == "__main__":
    asyncio.run(
        asyncio.wait_for(
            inspect_game(
                sys.argv[1:] or ["beamng-mcp", "serve", "--transport", "stdio"]
            ),
            45,
        )
    )
