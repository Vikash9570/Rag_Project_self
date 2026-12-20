from mcp.server.mcpserver import MCPServer
from backend.app.mcp.tools_server import ask_rag

mcp_server = MCPServer("tradition RAG Server")

# insted of writing @mcptool for tools to mount we can also wite here
mcp_server.tool()(ask_rag)

mcp_app = mcp_server.streamable_http_app()

