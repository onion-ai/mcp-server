"""
onion MCP Server - 主体

30 个工具，6 个分组:
  ai      - AI 对话/翻译/摘要/改写/提取/分类
  code    - 代码解释/审查/生成/转换/修复/文档
  text    - 文本格式化/对比/模板/统计/清理
  data    - JSON查询/CSV分析/表格/格式转换
  web     - 网页抓取/搜索/提取
  system  - 时间/UUID/Hash/Base64/URL编码/JSON验证
"""

import logging
import sys

from mcp.server        import Server, NotificationOptions
from mcp.server.models import InitializationOptions
from mcp.server.stdio  import stdio_server
import mcp.types as types

from onion_mcp_server.tools.ai     import AI_TOOLS,     handle_ai
from onion_mcp_server.tools.code   import CODE_TOOLS,   handle_code
from onion_mcp_server.tools.text   import TEXT_TOOLS,   handle_text
from onion_mcp_server.tools.data   import DATA_TOOLS,   handle_data
from onion_mcp_server.tools.web    import WEB_TOOLS,    handle_web
from onion_mcp_server.tools.system import SYSTEM_TOOLS, handle_system

# ── 日志 → stderr，不干扰 stdio 协议 ─────────────────────────
logging.basicConfig(
    stream=sys.stderr,
    level=logging.WARNING,
    format="[onion-mcp] %(levelname)s %(message)s",
)
log = logging.getLogger("onion-mcp")

# ── Server 实例 ───────────────────────────────────────────────
server = Server("onion-mcp-server")

ALL_TOOLS: list[types.Tool] = [
    *AI_TOOLS,
    *CODE_TOOLS,
    *TEXT_TOOLS,
    *DATA_TOOLS,
    *WEB_TOOLS,
    *SYSTEM_TOOLS,
]

# ── 路由表 ────────────────────────────────────────────────────
_HANDLERS: dict = {}
for _t in AI_TOOLS:     
    _HANDLERS[_t.name] = handle_ai
for _t in CODE_TOOLS:   
    _HANDLERS[_t.name] = handle_code
for _t in TEXT_TOOLS:   
    _HANDLERS[_t.name] = handle_text
for _t in DATA_TOOLS:   
    _HANDLERS[_t.name] = handle_data
for _t in WEB_TOOLS:    
    _HANDLERS[_t.name] = handle_web
for _t in SYSTEM_TOOLS: 
    _HANDLERS[_t.name] = handle_system


# ══════════════════════════════════════════════════════════════
# MCP 协议处理器
# ══════════════════════════════════════════════════════════════

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return ALL_TOOLS


@server.call_tool()
async def call_tool(
    name: str,
    arguments: dict,
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    log.warning("call: %s %s", name, arguments)
    handler = _HANDLERS.get(name)
    if handler is None:
        raise ValueError(
            f"未知工具: {name}\n"
            f"可用工具: {', '.join(_HANDLERS.keys())}"
        )
    try:
        return await handler(name, arguments)
    except Exception as e:
        log.error("工具 %s 失败: %s", name, e, exc_info=True)
        return [types.TextContent(
            type="text",
            text=f"❌ {name} 执行失败\n{type(e).__name__}: {e}",
        )]


# ══════════════════════════════════════════════════════════════
# 启动
# ══════════════════════════════════════════════════════════════

async def main():
    log.warning(
        "onion-mcp-server 启动  工具数=%d", len(ALL_TOOLS)
    )
    async with stdio_server() as (read, write):
        await server.run(
            read, write,
            InitializationOptions(
                server_name="onion-mcp-server",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )