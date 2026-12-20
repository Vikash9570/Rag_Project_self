import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main():
    url = "http://127.0.0.1:8000/mcp"
    question = input("Ask a question: ").strip()
    if not question:
        raise ValueError("Question cannot be empty.")

    async with streamable_http_client(url) as (
        read_stream,
        write_stream,
    ):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:
            #  Initializing MCP connection
            await session.initialize()

            # discover available tools

            response = await session.list_tools()

            print("\navailable MCP tools:")

            for tool in response.tools:
                print(f"-{tool.name}")
                print(f"Discription:{tool.description}")

            result = await session.call_tool(
                "ask_rag",
                arguments={"question": question},
            )

            print("\nAPI response:")
            for content in result.content:
                if hasattr(content, "text"):
                    print(content.text)


if __name__=="__main__":
    asyncio.run(main())
