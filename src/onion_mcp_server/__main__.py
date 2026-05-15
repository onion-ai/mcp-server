"""
onion-mcp-server 启动入口

使用方式:
  uvx onion-mcp-server
  python -m onion_mcp_server

环境变量:
  ONION_MCP_API_KEY     API Key（AI 工具必填）
  ONION_MCP_BASE_URL    API Base URL（默认 OpenAI）
  ONION_MCP_MODEL       模型名称（默认 gpt-4o-mini）
  ONION_MCP_MAX_TOKENS  最大输出 Token（默认 4096）
"""

import asyncio
import sys


def main():
    # Python 3.10+ 在 Windows 上需要指定事件循环策略
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    from onion_mcp_server.server import main as _main
    asyncio.run(_main())


if __name__ == "__main__":
    main()