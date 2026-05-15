"""
text 工具组 - 纯标准库，无外部依赖

工具:
  text_format   Markdown/JSON/YAML 格式化
  text_diff     对比两段文本差异
  text_template 简单模板渲染（{变量} 语法）
  text_count    统计字数/行数/字符数
  text_clean    清理文本（去空行/去重/strip）
"""

import difflib
import json
import re
import mcp.types as types


TEXT_TOOLS: list[types.Tool] = [
    types.Tool(
        name="text_format",
        description="格式化文本内容，支持 JSON、YAML（需 pyyaml）、去除多余空白。",
        inputSchema={
            "type": "object",
            "properties": {
                "text":   {"type": "string", "description": "要格式化的文本"},
                "format": {
                    "type":    "string",
                    "description": "格式类型: json / yaml / plain（去除多余空白）",
                    "enum":    ["json", "yaml", "plain"],
                    "default": "plain",
                },
                "indent": {
                    "type":    "integer",
                    "description": "缩进空格数（json/yaml 有效，默认 2）",
                    "default": 2,
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="text_diff",
        description="对比两段文本的差异，输出 unified diff 格式。",
        inputSchema={
            "type": "object",
            "properties": {
                "text_a":    {"type": "string", "description": "原始文本"},
                "text_b":    {"type": "string", "description": "修改后文本"},
                "label_a":   {"type": "string", "description": "原始文本标签", "default": "原始"},
                "label_b":   {"type": "string", "description": "修改后标签",   "default": "修改后"},
                "context":   {
                    "type":    "integer",
                    "description": "显示上下文行数（默认 3）",
                    "default": 3,
                },
            },
            "required": ["text_a", "text_b"],
        },
    ),
    types.Tool(
        name="text_template",
        description="简单模板渲染，将 {变量名} 替换为对应值。",
        inputSchema={
            "type": "object",
            "properties": {
                "template": {"type": "string", "description": "模板文本，用 {变量名} 标记变量"},
                "variables": {
                    "type":        "object",
                    "description": "变量键值对，如 {\"name\": \"Alice\", \"age\": \"30\"}",
                },
                "strict": {
                    "type":        "boolean",
                    "description": "严格模式：缺少变量时报错（默认 false，保留原占位符）",
                    "default":     False,
                },
            },
            "required": ["template", "variables"],
        },
    ),
    types.Tool(
        name="text_count",
        description="统计文本的字数、行数、字符数、段落数等信息。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "要统计的文本"},
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="text_clean",
        description="清理文本：去除多余空行、首尾空白、重复行等。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "要清理的文本"},
                "remove_blank_lines": {
                    "type": "boolean", "description": "删除空行（默认 true）", "default": True,
                },
                "remove_duplicates": {
                    "type": "boolean", "description": "删除重复行（默认 false）", "default": False,
                },
                "strip_lines": {
                    "type": "boolean", "description": "去除每行首尾空白（默认 true）", "default": True,
                },
                "normalize_spaces": {
                    "type": "boolean", "description": "将连续空格压缩为单个（默认 false）", "default": False,
                },
            },
            "required": ["text"],
        },
    ),
]


async def handle_text(name: str, arguments: dict) -> list[types.TextContent]:
    handlers = {
        "text_format":   _text_format,
        "text_diff":     _text_diff,
        "text_template": _text_template,
        "text_count":    _text_count,
        "text_clean":    _text_clean,
    }
    fn = handlers.get(name)
    if fn is None:
        raise ValueError(f"未知 text 工具: {name}")
    return fn(arguments)


def _text_format(args: dict) -> list[types.TextContent]:
    text   = args["text"]
    fmt    = args.get("format", "plain")
    indent = int(args.get("indent", 2))

    if fmt == "json":
        try:
            parsed = json.loads(text)
            result = json.dumps(parsed, ensure_ascii=False, indent=indent)
            return [types.TextContent(type="text", text=f"```json\n{result}\n```")]
        except json.JSONDecodeError as e:
            return [types.TextContent(type="text", text=f"❌ JSON 解析失败: {e}")]

    if fmt == "yaml":
        try:
            import yaml
            parsed = yaml.safe_load(text)
            result = yaml.dump(parsed, allow_unicode=True,
                               default_flow_style=False, indent=indent)
            return [types.TextContent(type="text", text=f"```yaml\n{result}\n```")]
        except ImportError:
            return [types.TextContent(type="text",
                text="❌ 需要安装 pyyaml: pip install pyyaml")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ YAML 解析失败: {e}")]

    # plain: 去除多余空白
    lines  = [line.strip() for line in text.splitlines()]
    result = "\n".join(line for line in lines if line)
    return [types.TextContent(type="text", text=result)]


def _text_diff(args: dict) -> list[types.TextContent]:
    a       = args["text_a"].splitlines(keepends=True)
    b       = args["text_b"].splitlines(keepends=True)
    label_a = args.get("label_a", "原始")
    label_b = args.get("label_b", "修改后")
    context = int(args.get("context", 3))

    diff = list(difflib.unified_diff(
        a, b,
        fromfile=label_a, tofile=label_b,
        n=context,
    ))

    if not diff:
        return [types.TextContent(type="text", text="✅ 两段文本完全相同，无差异")]

    # 统计变更
    added   = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))

    result = "".join(diff)
    return [types.TextContent(type="text", text=(
        f"📝 差异对比  新增 {added} 行 / 删除 {removed} 行\n\n"
        f"```diff\n{result}\n```"
    ))]


def _text_template(args: dict) -> list[types.TextContent]:
    template  = args["template"]
    variables = args.get("variables", {})
    strict    = bool(args.get("strict", False))

    # 找出所有占位符
    placeholders = set(re.findall(r"\{(\w+)\}", template))
    missing      = placeholders - set(variables.keys())

    if strict and missing:
        return [types.TextContent(type="text", text=(
            f"❌ 严格模式：缺少变量 {', '.join(sorted(missing))}\n"
            f"需要变量: {', '.join(sorted(placeholders))}"
        ))]

    try:
        result = template.format_map({
            k: variables.get(k, f"{{{k}}}") for k in placeholders
        })
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ 模板渲染失败: {e}")]

    return [types.TextContent(type="text", text=result)]


def _text_count(args: dict) -> list[types.TextContent]:
    text  = args["text"]
    lines = text.splitlines()

    # 中英文字数统计
    cn_chars = len(re.findall(r"[\u4e00-\u9fff]", text))
    en_words = len(re.findall(r"\b[a-zA-Z]+\b", text))
    blank    = sum(1 for line in lines if not line.strip())
    paras    = len([p for p in text.split("\n\n") if p.strip()])

    return [types.TextContent(type="text", text=(
        f"📊 文本统计\n\n"
        f"总字符数:   {len(text)}\n"
        f"总行数:     {len(lines)}\n"
        f"空行数:     {blank}\n"
        f"段落数:     {paras}\n"
        f"中文字符:   {cn_chars}\n"
        f"英文单词:   {en_words}\n"
        f"预估 Token: ~{len(text) // 4}"
    ))]


def _text_clean(args: dict) -> list[types.TextContent]:
    text              = args["text"]
    remove_blank      = bool(args.get("remove_blank_lines",  True))
    remove_duplicates = bool(args.get("remove_duplicates",   False))
    strip_lines       = bool(args.get("strip_lines",         True))
    normalize_spaces  = bool(args.get("normalize_spaces",    False))

    lines = text.splitlines()

    if strip_lines:
        lines = [line.strip() for line in lines]
    if remove_blank:
        lines = [line for line in lines if line]
    if normalize_spaces:
        lines = [re.sub(r" +", " ", line) for line in lines]
    if remove_duplicates:
        seen  = set()
        dedup = []
        for line in lines:
            if line not in seen:
                seen.add(line)
                dedup.append(line)
        lines = dedup

    result = "\n".join(lines)
    return [types.TextContent(type="text", text=result)]
