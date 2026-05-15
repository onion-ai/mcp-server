# ════════════════════════════════════════════════════════════════
# src/onion_mcp_server/tools/code.py （续完）
# ════════════════════════════════════════════════════════════════

import mcp.types as types
from onion_mcp_server.tools._llm import llm_call

CODE_TOOLS: list[types.Tool] = [
    types.Tool(
        name="code_explain",
        description="解释代码的功能和逻辑，支持所有主流编程语言。",
        inputSchema={
            "type": "object",
            "properties": {
                "code":     {"type": "string", "description": "要解释的代码"},
                "language": {"type": "string", "description": "编程语言（可选，自动检测）", "default": ""},
                "detail":   {
                    "type": "string",
                    "enum": ["brief", "normal", "detailed"],
                    "default": "normal",
                },
            },
            "required": ["code"],
        },
    ),
    types.Tool(
        name="code_review",
        description="审查代码，找出 Bug、安全漏洞、性能问题和代码风格问题。",
        inputSchema={
            "type": "object",
            "properties": {
                "code":     {"type": "string", "description": "要审查的代码"},
                "language": {"type": "string", "description": "编程语言", "default": ""},
                "focus":    {
                    "type":    "array",
                    "items":   {"type": "string", "enum": ["bug", "security", "performance", "style", "all"]},
                    "default": ["all"],
                },
            },
            "required": ["code"],
        },
    ),
    types.Tool(
        name="code_generate",
        description="根据自然语言描述生成代码。",
        inputSchema={
            "type": "object",
            "properties": {
                "description": {"type": "string", "description": "功能描述"},
                "language":    {"type": "string", "default": "Python"},
                "style":       {
                    "type": "string",
                    "enum": ["simple", "production"],
                    "default": "simple",
                },
            },
            "required": ["description"],
        },
    ),
    types.Tool(
        name="code_convert",
        description="将代码从一种编程语言转换为另一种语言。",
        inputSchema={
            "type": "object",
            "properties": {
                "code":          {"type": "string"},
                "from_language": {"type": "string"},
                "to_language":   {"type": "string"},
            },
            "required": ["code", "from_language", "to_language"],
        },
    ),
    types.Tool(
        name="code_fix",
        description="修复代码中的错误，可提供错误信息以提高准确性。",
        inputSchema={
            "type": "object",
            "properties": {
                "code":          {"type": "string"},
                "error_message": {"type": "string", "default": ""},
                "language":      {"type": "string", "default": ""},
            },
            "required": ["code"],
        },
    ),
    types.Tool(
        name="code_docstring",
        description="为函数、类或模块生成文档注释（docstring）。",
        inputSchema={
            "type": "object",
            "properties": {
                "code":     {"type": "string"},
                "language": {"type": "string", "default": "Python"},
                "style":    {
                    "type": "string",
                    "enum": ["google", "numpy", "sphinx", "jsdoc"],
                    "default": "google",
                },
            },
            "required": ["code"],
        },
    ),
]


async def handle_code(name: str, arguments: dict) -> list[types.TextContent]:
    a = arguments

    if name == "code_explain":
        detail_map = {"brief": "用一两句话简短", "detailed": "非常详细地", "normal": ""}
        detail_str = detail_map.get(a.get("detail", "normal"), "")
        lang       = a.get("language", "") or "（自动检测）"
        prompt = (
            f"请{detail_str}解释以下 {lang} 代码的功能和逻辑，"
            f"包括：整体作用、关键步骤、重要变量/函数的含义。\n\n"
            f"```\n{a['code']}\n```"
        )

    elif name == "code_review":
        focus     = a.get("focus", ["all"])
        focus_str = "所有方面（Bug、安全、性能、代码风格）" if "all" in focus else "、".join(focus)
        lang      = a.get("language", "") or ""
        prompt = (
            f"请对以下 {lang} 代码进行代码审查，重点关注：{focus_str}。\n"
            f"请按以下格式输出：\n"
            f"1. 问题列表（严重程度 + 描述 + 修复建议）\n"
            f"2. 整体评分（1-10）\n"
            f"3. 改进后的代码（如有必要）\n\n"
            f"```\n{a['code']}\n```"
        )

    elif name == "code_generate":
        style_map = {
            "simple":     "简洁易读",
            "production": "生产级别（含完整错误处理、日志、类型注解）",
        }
        style_str = style_map.get(a.get("style", "simple"), "简洁易读")
        lang      = a.get("language", "Python")
        prompt = (
            f"请用 {lang} 编写以下功能的代码，风格要求：{style_str}。\n"
            f"只输出代码和必要的注释，不需要额外解释。\n\n"
            f"需求：{a['description']}"
        )

    elif name == "code_convert":
        prompt = (
            f"请将以下 {a['from_language']} 代码转换为 {a['to_language']}。\n"
            f"要求：保持逻辑完全一致，使用目标语言的惯用写法，只输出转换后的代码。\n\n"
            f"```{a['from_language'].lower()}\n{a['code']}\n```"
        )

    elif name == "code_fix":
        err_part = f"\n\n错误信息：\n```\n{a['error_message']}\n```" if a.get("error_message") else ""
        lang     = a.get("language", "") or ""
        prompt = (
            f"请修复以下 {lang} 代码中的错误。\n"
            f"要求：输出修复后的完整代码，并在代码前简要说明修复了什么问题。\n\n"
            f"```\n{a['code']}\n```{err_part}"
        )

    elif name == "code_docstring":
        style    = a.get("style", "google")
        language = a.get("language", "Python")
        prompt = (
            f"请为以下 {language} 代码生成 {style} 风格的文档注释（docstring）。\n"
            f"要求：为每个函数/类/方法添加完整的参数说明、返回值说明、异常说明（如有）。\n"
            f"只输出添加了文档注释的完整代码。\n\n"
            f"```\n{a['code']}\n```"
        )

    else:
        raise ValueError(f"未知 code 工具: {name}")

    reply = await llm_call(prompt)
    return [types.TextContent(type="text", text=reply)]

