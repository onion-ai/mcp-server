"""
data 工具组 - 标准库 + 可选 pyyaml

工具:
  data_json_query   JSONPath 风格查询（简化版，用 jmespath 语法）
  data_csv_analyze  分析 CSV，输出统计摘要
  data_table_format 将列表数据格式化为 Markdown 表格
  data_convert      数据格式互转：JSON ↔ CSV ↔ YAML ↔ TOML
"""

import csv
import io
import json
import mcp.types as types


DATA_TOOLS: list[types.Tool] = [
    types.Tool(
        name="data_json_query",
        description=(
            "用简单路径表达式查询 JSON 数据。\n"
            "路径语法: 用 . 分隔键名，用 [N] 访问数组元素。\n"
            "示例: 'users[0].name'  'data.items[*].id'"
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "json_text": {"type": "string", "description": "JSON 字符串"},
                "path":      {"type": "string", "description": "查询路径，如 users[0].name"},
            },
            "required": ["json_text", "path"],
        },
    ),
    types.Tool(
        name="data_csv_analyze",
        description="分析 CSV 数据，输出列信息、行数、数值列统计等摘要。",
        inputSchema={
            "type": "object",
            "properties": {
                "csv_text":  {"type": "string", "description": "CSV 文本内容"},
                "delimiter": {
                    "type": "string", "description": "分隔符（默认逗号）", "default": ",",
                },
                "max_rows":  {
                    "type": "integer", "description": "预览行数（默认 5）", "default": 5,
                },
            },
            "required": ["csv_text"],
        },
    ),
    types.Tool(
        name="data_table_format",
        description="将 JSON 数组数据格式化为 Markdown 表格。",
        inputSchema={
            "type": "object",
            "properties": {
                "data": {
                    "type":        "string",
                    "description": "JSON 数组字符串，每个元素为一行数据（对象或数组）",
                },
                "headers": {
                    "type":        "array",
                    "items":       {"type": "string"},
                    "description": "表头列表（留空则自动从数据推断）",
                    "default":     [],
                },
                "align": {
                    "type":        "string",
                    "description": "对齐方式: left / center / right（默认 left）",
                    "enum":        ["left", "center", "right"],
                    "default":     "left",
                },
            },
            "required": ["data"],
        },
    ),
    types.Tool(
        name="data_convert",
        description="在 JSON、CSV、YAML、TOML 格式之间互相转换。",
        inputSchema={
            "type": "object",
            "properties": {
                "text":        {"type": "string", "description": "源数据文本"},
                "from_format": {
                    "type": "string", "enum": ["json", "csv", "yaml", "toml"],
                    "description": "源格式",
                },
                "to_format": {
                    "type": "string", "enum": ["json", "csv", "yaml", "toml"],
                    "description": "目标格式",
                },
            },
            "required": ["text", "from_format", "to_format"],
        },
    ),
]


async def handle_data(name: str, arguments: dict) -> list[types.TextContent]:
    handlers = {
        "data_json_query":   _json_query,
        "data_csv_analyze":  _csv_analyze,
        "data_table_format": _table_format,
        "data_convert":      _data_convert,
    }
    fn = handlers.get(name)
    if fn is None:
        raise ValueError(f"未知 data 工具: {name}")
    return fn(arguments)


def _json_query(args: dict) -> list[types.TextContent]:
    json_text = args["json_text"]
    path      = args["path"]
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as e:
        return [types.TextContent(type="text", text=f"❌ JSON 解析失败: {e}")]

    # 简单路径解析：支持 key.key[N].key
    from typing import Any
    import re
    tokens = re.split(r"\.(?![^\[]*\])", path)
    result: Any = data
    try:
        for token in tokens:
            if not token:
                continue
            m = re.match(r"^(\w+)\[(\d+|\*)\]$", token)
            if m:
                key, idx = m.group(1), m.group(2)
                if key:
                    result = result[key]
                if idx == "*":
                    # 返回所有元素
                    result = list(result)
                else:
                    result = result[int(idx)]
            else:
                result = result[token]
    except (KeyError, IndexError, TypeError) as e:
        return [types.TextContent(type="text", text=f"❌ 路径 '{path}' 不存在: {e}")]

    output = json.dumps(result, ensure_ascii=False, indent=2)
    return [types.TextContent(type="text", text=f"```json\n{output}\n```")]


def _csv_analyze(args: dict) -> list[types.TextContent]:
    csv_text  = args["csv_text"]
    delimiter = args.get("delimiter", ",")
    max_rows  = int(args.get("max_rows", 5))

    reader = csv.DictReader(io.StringIO(csv_text), delimiter=delimiter)
    rows   = list(reader)

    if not rows:
        return [types.TextContent(type="text", text="❌ CSV 为空或格式错误")]

    headers = list(rows[0].keys())
    lines   = [
        "📊 CSV 分析\n",
        f"总行数: {len(rows)}",
        f"列数:   {len(headers)}",
        f"列名:   {', '.join(headers)}\n",
        f"**前 {min(max_rows, len(rows))} 行预览:**",
    ]

    # Markdown 表格预览
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows[:max_rows]:
        lines.append("| " + " | ".join(str(row.get(h, "")) for h in headers) + " |")

    # 数值列统计
    num_stats = []
    for h in headers:
        vals = []
        for row in rows:
            try:
                vals.append(float(row.get(h, "")))
            except (ValueError, TypeError):
                pass
        if len(vals) > len(rows) * 0.5:  # 超过一半是数值
            num_stats.append(
                f"  {h}: min={min(vals):.2f}  max={max(vals):.2f}  "
                f"avg={sum(vals)/len(vals):.2f}"
            )

    if num_stats:
        lines.append("\n**数值列统计:**")
        lines.extend(num_stats)

    return [types.TextContent(type="text", text="\n".join(lines))]


def _table_format(args: dict) -> list[types.TextContent]:
    try:
        data = json.loads(args["data"])
    except json.JSONDecodeError as e:
        return [types.TextContent(type="text", text=f"❌ JSON 解析失败: {e}")]

    if not isinstance(data, list) or not data:
        return [types.TextContent(type="text", text="❌ 数据必须是非空 JSON 数组")]

    headers = args.get("headers", [])
    align   = args.get("align", "left")

    # 自动推断表头
    if not headers:
        if isinstance(data[0], dict):
            headers = list(data[0].keys())
        else:
            headers = [f"列{i+1}" for i in range(len(data[0]))]

    align_char = {"left": ":---", "center": ":---:", "right": "---:"}.get(align, ":---")

    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join([align_char] * len(headers)) + " |",
    ]
    for row in data:
        if isinstance(row, dict):
            cells = [str(row.get(h, "")) for h in headers]
        else:
            cells = [str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")

    return [types.TextContent(type="text", text="\n".join(lines))]


def _data_convert(args: dict) -> list[types.TextContent]:
    text        = args["text"]
    from_format = args["from_format"]
    to_format   = args["to_format"]

    if from_format == to_format:
        return [types.TextContent(type="text", text=text)]

    # 解析源数据
    try:
        if from_format == "json":
            data = json.loads(text)
        elif from_format == "csv":
            reader = csv.DictReader(io.StringIO(text))
            data   = list(reader)
        elif from_format == "yaml":
            import yaml
            data = yaml.safe_load(text)
        elif from_format == "toml":
            import tomllib
            data = tomllib.loads(text)
        else:
            return [types.TextContent(type="text", text=f"❌ 不支持的源格式: {from_format}")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ 解析 {from_format} 失败: {e}")]

    # 序列化目标格式
    try:
        if to_format == "json":
            result = json.dumps(data, ensure_ascii=False, indent=2)
            return [types.TextContent(type="text", text=f"```json\n{result}\n```")]
        elif to_format == "csv":
            if not isinstance(data, list):
                data = [data]
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=list(data[0].keys()))
            writer.writeheader()
            writer.writerows(data)
            return [types.TextContent(type="text", text=buf.getvalue())]
        elif to_format == "yaml":
            import yaml
            result = yaml.dump(data, allow_unicode=True, default_flow_style=False)
            return [types.TextContent(type="text", text=f"```yaml\n{result}\n```")]
        elif to_format == "toml":
            try:
                import tomli_w
                if not isinstance(data, dict):
                    data = {"data": data}
                result = tomli_w.dumps(data)
            except ImportError:
                return [types.TextContent(type="text",
                    text="❌ 需要安装 tomli-w: pip install tomli-w")]
            return [types.TextContent(type="text", text=f"```toml\n{result}\n```")]
        else:
            return [types.TextContent(type="text", text=f"❌ 不支持的目标格式: {to_format}")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ 转换为 {to_format} 失败: {e}")]