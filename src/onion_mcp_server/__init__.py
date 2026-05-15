"""
onion-mcp-server

A feature-rich MCP Server for onion-ai.
30 tools across 6 categories: AI, Code, Text, Data, Web, System.

Usage:
  uvx onion-mcp-server
  python -m onion_mcp_server
"""

__version__ = "0.1.0"
__author__  = "onion-ai"
__license__ = "MIT"

from onion_mcp_server.server import server, ALL_TOOLS

__all__ = ["server", "ALL_TOOLS", "__version__"]