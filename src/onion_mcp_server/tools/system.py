"""
system 工具组 - 纯标准库，无外部依赖，最先可用

工具:
  sys_time       获取当前时间（支持时区）
  sys_uuid       生成 UUID（v1/v4/v7）
  sys_hash       计算 hash（md5/sha1/sha256/sha512）
  sys_base64     Base64 编解码
  sys_url_encode URL 编解码
  sys_json_valid 验证 JSON 合法性
"""

import base64
import hashlib
import json
import urllib.parse
import uuid as _uuid
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import mcp.types as types


# ══════════════════════════════════════════════════════════════
# 工具定义
# ══════════════════════════════════════════════════════════════

SYSTEM_TOOLS: list[types.Tool] = [
    types.Tool(
        name="sys_time",
        description="获取当前日期和时间，支持指定时区。",
        inputSchema={
            "type": "object",
            "properties": {
                "timezone": {
                    "type":        "string",
                    "description": "时区名称，如 Asia/Shanghai、UTC、America/New_York（默认 UTC）",
                    "default":     "UTC",
                },
                "format": {
                    "type":        "string",
                    "description": "时间格式字符串（默认 %Y-%m-%d %H:%M:%S）",
                    "default":     "%Y-%m-%d %H:%M:%S",
                },
            },
        },
    ),
    types.Tool(
        name="sys_uuid",
        description="生成 UUID。",
        inputSchema={
            "type": "object",
            "properties": {
                "version": {
                    "type":        "integer",
                    "description": "UUID 版本：1（基于时间）或 4（随机，默认）",
                    "enum":        [1, 4],
                    "default":     4,
                },
                "count": {
                    "type":        "integer",
                    "description": "生成数量（1~20，默认 1）",
                    "default":     1,
                },
                "upper": {
                    "type":        "boolean",
                    "description": "是否大写（默认 false）",
                    "default":     False,
                },
            },
        },
    ),
    types.Tool(
        name="sys_hash",
        description="计算字符串或文本的哈希值。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要计算哈希的文本",
                },
                "algorithm": {
                    "type":        "string",
                    "description": "哈希算法（默认 sha256）",
                    "enum":        ["md5", "sha1", "sha256", "sha512"],
                    "default":     "sha256",
                },
                "encoding": {
                    "type":        "string",
                    "description": "输出编码：hex（默认）或 base64",
                    "enum":        ["hex", "base64"],
                    "default":     "hex",
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="sys_base64",
        description="Base64 编码或解码文本。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要处理的文本",
                },
                "action": {
                    "type":        "string",
                    "description": "encode（编码）或 decode（解码）",
                    "enum":        ["encode", "decode"],
                    "default":     "encode",
                },
                "url_safe": {
                    "type":        "boolean",
                    "description": "是否使用 URL-safe Base64（默认 false）",
                    "default":     False,
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="sys_url_encode",
        description="URL 编码或解码文本。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要处理的文本",
                },
                "action": {
                    "type":        "string",
                    "description": "encode（编码）或 decode（解码）",
                    "enum":        ["encode", "decode"],
                    "default":     "encode",
                },
                "quote_plus": {
                    "type":        "boolean",
                    "description": "是否将空格编码为 +（默认 false，编码为 %20）",
                    "default":     False,
                },
            },
            "required": ["text"],
        },
    ),
    types.Tool(
        name="sys_json_valid",
        description="验证 JSON 字符串是否合法，并返回格式化后的结果。",
        inputSchema={
            "type": "object",
            "properties": {
                "text": {
                    "type":        "string",
                    "description": "要验证的 JSON 字符串",
                },
                "pretty": {
                    "type":        "boolean",
                    "description": "验证通过后是否返回格式化 JSON（默认 true）",
                    "default":     True,
                },
            },
            "required": ["text"],
        },
    ),
]


# ══════════════════════════════════════════════════════════════
# 处理器
# ══════════════════════════════════════════════════════════════

async def handle_system(name: str, arguments: dict) -> list[types.TextContent]:
    handlers = {
        "sys_time":       _sys_time,
        "sys_uuid":       _sys_uuid,
        "sys_hash":       _sys_hash,
        "sys_base64":     _sys_base64,
        "sys_url_encode": _sys_url_encode,
        "sys_json_valid": _sys_json_valid,
    }
    fn = handlers.get(name)
    if fn is None:
        raise ValueError(f"未知 system 工具: {name}")
    return fn(arguments)


# ── sys_time ──────────────────────────────────────────────────

def _sys_time(args: dict) -> list[types.TextContent]:
    tz_name = args.get("timezone", "UTC")
    fmt     = args.get("format", "%Y-%m-%d %H:%M:%S")

    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return [types.TextContent(
            type="text",
            text=f"❌ 未知时区: {tz_name}\n示例: Asia/Shanghai, UTC, America/New_York",
        )]

    now = datetime.now(tz)
    return [types.TextContent(type="text", text=(
        f"🕐 当前时间\n\n"
        f"时区:     {tz_name}\n"
        f"时间:     {now.strftime(fmt)}\n"
        f"UTC偏移:  {now.strftime('%z')}\n"
        f"Unix时间: {int(now.timestamp())}\n"
        f"ISO 8601: {now.isoformat()}"
    ))]


# ── sys_uuid ──────────────────────────────────────────────────

def _sys_uuid(args: dict) -> list[types.TextContent]:
    version = int(args.get("version", 4))
    count   = max(1, min(20, int(args.get("count", 1))))
    upper   = bool(args.get("upper", False))

    results = []
    for _ in range(count):
        u = _uuid.uuid1() if version == 1 else _uuid.uuid4()
        results.append(str(u).upper() if upper else str(u))

    return [types.TextContent(type="text", text="\n".join(results))]


# ── sys_hash ──────────────────────────────────────────────────

def _sys_hash(args: dict) -> list[types.TextContent]:
    text      = args["text"]
    algorithm = args.get("algorithm", "sha256")
    encoding  = args.get("encoding", "hex")

    h = hashlib.new(algorithm, text.encode("utf-8"))

    if encoding == "base64":
        result = base64.b64encode(h.digest()).decode()
    else:
        result = h.hexdigest()

    return [types.TextContent(type="text", text=(
        f"算法:   {algorithm.upper()}\n"
        f"编码:   {encoding}\n"
        f"输入:   {text[:80]}{'...' if len(text) > 80 else ''}\n"
        f"结果:   {result}"
    ))]


# ── sys_base64 ────────────────────────────────────────────────

def _sys_base64(args: dict) -> list[types.TextContent]:
    text     = args["text"]
    action   = args.get("action", "encode")
    url_safe = bool(args.get("url_safe", False))

    try:
        if action == "encode":
            data = text.encode("utf-8")
            result = (
                base64.urlsafe_b64encode(data)
                if url_safe else base64.b64encode(data)
            ).decode()
        else:
            padding = 4 - len(text) % 4
            padded  = text + ("=" * (padding % 4))
            result  = (
                base64.urlsafe_b64decode(padded)
                if url_safe else base64.b64decode(padded)
            ).decode("utf-8")
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ {action} 失败: {e}")]

    return [types.TextContent(type="text", text=result)]


# ── sys_url_encode ────────────────────────────────────────────

def _sys_url_encode(args: dict) -> list[types.TextContent]:
    text       = args["text"]
    action     = args.get("action", "encode")
    quote_plus = bool(args.get("quote_plus", False))

    try:
        if action == "encode":
            result = (
                urllib.parse.quote_plus(text)
                if quote_plus else urllib.parse.quote(text, safe="")
            )
        else:
            result = (
                urllib.parse.unquote_plus(text)
                if quote_plus else urllib.parse.unquote(text)
            )
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ {action} 失败: {e}")]

    return [types.TextContent(type="text", text=result)]


# ── sys_json_valid ────────────────────────────────────────────

def _sys_json_valid(args: dict) -> list[types.TextContent]:
    text   = args["text"]
    pretty = bool(args.get("pretty", True))

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as e:
        return [types.TextContent(type="text", text=(
            f"❌ JSON 格式错误\n\n"
            f"错误位置: 第 {e.lineno} 行，第 {e.colno} 列\n"
            f"错误信息: {e.msg}\n"
            f"上下文:   ...{text[max(0,e.pos-20):e.pos+20]}..."
        ))]

    if pretty:
        formatted = json.dumps(parsed, ensure_ascii=False, indent=2)
        return [types.TextContent(type="text", text=(
            f"✅ JSON 合法\n\n```json\n{formatted}\n```"
        ))]

    type_name = type(parsed).__name__
    return [types.TextContent(type="text", text=(
        f"✅ JSON 合法  类型: {type_name}"
    ))]