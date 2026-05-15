"""
ai 工具组 - 依赖 LLM（通过环境变量配置）

工具:
  ai_chat        多轮对话
  ai_translate   智能翻译（40+ 语言，自动检测源语言）
  ai_summarize   长文摘要（要点/段落/一句话）
  ai_rewrite     文本改写（正式/口语/简洁/扩写）
  ai_extract     结构化信息提取
  ai_classify    文本分类
"""

import json
import mcp.types as types
from onion_mcp_server.tools._llm import llm_call, llm_chat

AI_TOOLS: list[types.Tool] = [
    types.Tool(
        name="ai_chat",
        description=(
            "与 AI 进行多轮对话。支持传入历史消息以保持上下文，"
            "支持自定义 system prompt。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "message": {
                    "type":        "string",
                    "description": "用户消息",
                },
                "system": {
                    "type":        "string",
                    "description": "系统提示词（设定 AI 角色和行为）",
                    "default":     "",
                },
                "history": {
                    "type":        "array",
                    "description": "历史消息列表，格式: [{\"role\":\"user\",\"content\":\"...\"},{\"role\":\"assistant\",\"content\":\"...\"}]",
                    "items": {
                        "type": "object",
                        "properties": {
                            "role":    {"type": "string", "enum": ["user", "assistant"]},
                            "content": {"type": "string"},
                        },
                    },
                    "default": [],
                },
                "temperature": {
                    "type":    "number",
                    "description": "温度 0.0~2.0（默认 0.7，越高越有创意）",
                    "default": 0.7,
                },
            },
            "required": ["message"],
        },
    ),
    types.Tool(
        name="ai_translate",
        description=(
            "将文本翻译为目标语言。自动检测源语言，"
            "支持中文、英文、日文、韩文、法文、德文、西班牙文等 40+ 语言。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要翻译的文本",
                },
                "target_language": {
                    "type":        "string",
                    "description": "目标语言，如：中文、英文、日文、法文、德文、西班牙文、韩文、俄文等",
                    "default":     "中文",
                },
                "style": {
                    "type":        "string",
                    "description": "翻译风格: formal（正式）/ casual（口语）/ literal（直译）",
                    "enum":        ["formal", "casual", "literal"],
                    "default":     "formal",
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="ai_summarize",
        description="对长文本进行摘要，支持要点列表、段落摘要、一句话摘要三种模式。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要摘要的文本",
                },
                "mode": {
                    "type":        "string",
                    "description": "摘要模式: bullets（要点列表）/ paragraph（段落）/ one_line（一句话）",
                    "enum":        ["bullets", "paragraph", "one_line"],
                    "default":     "bullets",
                },
                "max_points": {
                    "type":        "integer",
                    "description": "要点数量（bullets 模式有效，默认 5）",
                    "default":     5,
                },
                "language": {
                    "type":        "string",
                    "description": "输出语言（默认与原文相同）",
                    "default":     "",
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="ai_rewrite",
        description="改写文本，支持正式化、口语化、简洁化、扩写四种模式。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要改写的文本",
                },
                "mode": {
                    "type":        "string",
                    "description": "改写模式: formal（正式）/ casual（口语）/ concise（简洁）/ expand（扩写）",
                    "enum":        ["formal", "casual", "concise", "expand"],
                    "default":     "formal",
                },
                "instruction": {
                    "type":        "string",
                    "description": "额外改写要求（可选），如：'保持技术术语不变'",
                    "default":     "",
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="ai_extract",
        description=(
            "从文本中提取结构化信息，支持：人名、地名、时间、"
            "关键词、数字、邮箱、URL、自定义字段。"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要提取信息的文本",
                },
                "fields": {
                    "type":        "array",
                    "items":       {"type": "string"},
                    "description": (
                        "要提取的字段列表，如: [\"人名\",\"地名\",\"时间\",\"关键词\",\"数字\",\"邮箱\",\"URL\"] "
                        "或自定义字段如 [\"产品名\",\"价格\",\"联系方式\"]"
                    ),
                    "default":     ["关键词", "人名", "地名", "时间"],
                },
                "output_format": {
                    "type":        "string",
                    "description": "输出格式: json / markdown（默认 markdown）",
                    "enum":        ["json", "markdown"],
                    "default":     "markdown",
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="ai_classify",
        description="对文本进行分类，支持情感分析、主题分类、意图识别，或自定义分类标签。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要分类的文本",
                },
                "task": {
                    "type":        "string",
                    "description": "分类任务: sentiment（情感）/ topic（主题）/ intent（意图）/ custom（自定义）",
                    "enum":        ["sentiment", "topic", "intent", "custom"],
                    "default":     "sentiment",
                },
                "labels": {
                    "type":        "array",
                    "items":       {"type": "string"},
                    "description": "自定义分类标签（task=custom 时必填），如 [\"投诉\",\"咨询\",\"建议\"]",
                    "default":     [],
                },
                "explain": {
                    "type":        "boolean",
                    "description": "是否输出分类理由（默认 true）",
                    "default":     True,
                },
            },
            "required": ["text"],
        },
    ),
]


async def handle_ai(name: str, arguments: dict) -> list[types.TextContent]:
    a = arguments

    if name == "ai_chat":
        messages = []
        if a.get("system"):
            messages.append({"role": "system", "content": a["system"]})
        messages.extend(a.get("history", []))
        messages.append({"role": "user", "content": a["message"]})
        reply = await llm_chat(messages, temperature=float(a.get("temperature", 0.7)))
        return [types.TextContent(type="text", text=reply)]

    elif name == "ai_translate":
        style_map = {
            "formal":  "正式、专业",
            "casual":  "口语化、自然",
            "literal": "直译、忠实原文",
        }
        style_str = style_map.get(a.get("style", "formal"), "正式、专业")
        prompt = (
            f"请将以下文本翻译为{a.get('target_language', '中文')}，"
            f"翻译风格：{style_str}。\n"
            f"只输出译文，不要解释，不要保留原文。\n\n"
            f"{a['text']}"
        )
        reply = await llm_call(prompt)
        return [types.TextContent(type="text", text=reply)]

    elif name == "ai_summarize":
        mode       = a.get("mode", "bullets")
        max_points = int(a.get("max_points", 5))
        lang_str   = f"，用{a['language']}输出" if a.get("language") else ""

        if mode == "bullets":
            instruction = f"提炼出最重要的 {max_points} 个要点，用 Markdown 列表格式输出{lang_str}"
        elif mode == "paragraph":
            instruction = f"写成一段连贯的摘要段落{lang_str}"
        else:  # one_line
            instruction = f"用一句话概括核心内容{lang_str}"

        prompt = (
            f"请对以下文本进行摘要，{instruction}。\n\n"
            f"---\n{a['text']}\n---"
        )
        reply = await llm_call(prompt)
        return [types.TextContent(type="text", text=reply)]

    elif name == "ai_rewrite":
        mode_map = {
            "formal":  "改写为正式、专业的表达，适合商务或学术场景",
            "casual":  "改写为轻松、口语化的表达，适合日常对话",
            "concise": "精简改写，去除冗余，保留核心意思，尽量简短",
            "expand":  "扩写，补充细节、背景和论据，使内容更丰富",
        }
        instruction = mode_map.get(a.get("mode", "formal"), "改写为正式表达")
        extra        = f"\n额外要求：{a['instruction']}" if a.get("instruction") else ""
        prompt = (
            f"请对以下文本进行改写：{instruction}。{extra}\n"
            f"只输出改写后的文本，不要解释。\n\n"
            f"{a['text']}"
        )
        reply = await llm_call(prompt)
        return [types.TextContent(type="text", text=reply)]

    elif name == "ai_extract":
        fields     = a.get("fields", ["关键词", "人名", "地名", "时间"])
        out_format = a.get("output_format", "markdown")
        fields_str = "、".join(fields)

        if out_format == "json":
            format_instruction = (
                "以 JSON 格式输出，键为字段名，值为提取结果列表。"
                "示例：{{\"关键词\": [\"AI\", \"机器学习\"], \"人名\": [\"张三\"]}}"
            )
        else:
            format_instruction = "以 Markdown 格式输出，每个字段一个小节"

        prompt = (
            f"请从以下文本中提取这些字段的信息：{fields_str}。\n"
            f"{format_instruction}。\n"
            f"如果某字段没有相关信息，输出'无'。\n\n"
            f"---\n{a['text']}\n---"
        )
        reply = await llm_call(prompt)

        # JSON 格式时尝试包装为代码块
        if out_format == "json":
            try:
                parsed = json.loads(reply.strip().strip("```json").strip("```").strip())
                reply  = f"```json\n{json.dumps(parsed, ensure_ascii=False, indent=2)}\n```"
            except Exception:
                pass

        return [types.TextContent(type="text", text=reply)]

    elif name == "ai_classify":
        task    = a.get("task", "sentiment")
        explain = bool(a.get("explain", True))
        explain_str = "并简要说明理由" if explain else "，只输出分类结果，不需要解释"

        if task == "sentiment":
            prompt = (
                f"请对以下文本进行情感分析，判断情感倾向（正面/负面/中性）{explain_str}。\n\n"
                f"{a['text']}"
            )
        elif task == "topic":
            prompt = (
                f"请判断以下文本的主题类别（如：科技、政治、经济、体育、娱乐、教育、健康等）{explain_str}。\n\n"
                f"{a['text']}"
            )
        elif task == "intent":
            prompt = (
                f"请识别以下文本的用户意图（如：查询、投诉、购买、咨询、反馈等）{explain_str}。\n\n"
                f"{a['text']}"
            )
        elif task == "custom":
            labels = a.get("labels", [])
            if not labels:
                return [types.TextContent(type="text",
                    text="❌ task=custom 时必须提供 labels 参数")]
            labels_str = "、".join(f'"{line}"' for line in labels)
            prompt = (
                f"请将以下文本分类到这些类别之一：{labels_str}。\n"
                f"输出格式：分类结果{explain_str}。\n\n"
                f"{a['text']}"
            )
        else:
            raise ValueError(f"未知分类任务: {task}")

        reply = await llm_call(prompt)
        return [types.TextContent(type="text", text=reply)]

    raise ValueError(f"未知 ai 工具: {name}")