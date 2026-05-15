# ════════════════════════════════════════════════════════════════
# src/onion_mcp_server/tools/web.py
# ════════════════════════════════════════════════════════════════
"""
web 工具组 - 依赖: httpx, beautifulsoup4

工具:
  web_fetch    抓取网页内容，返回纯文本或 Markdown
  web_search   DuckDuckGo 搜索（无需 API Key）
  web_extract  从 URL 提取结构化信息
"""

import mcp.types as types

WEB_TOOLS: list[types.Tool] = [
    types.Tool(
        name="web_fetch",
        description="抓取指定 URL 的网页内容，返回纯文本（自动去除 HTML 标签）。",
        inputSchema={
            "type": "object",
            "properties": {
                "url":      {"type": "string", "description": "要抓取的网页 URL"},
                "max_len":  {
                    "type": "integer",
                    "description": "最大返回字符数（默认 5000）",
                    "default": 5000,
                },
                "timeout":  {
                    "type": "integer",
                    "description": "超时秒数（默认 15）",
                    "default": 15,
                },
            },
            "required": ["url"],
        },
    ),
    types.Tool(
        name="web_search",
        description="使用 DuckDuckGo 搜索，返回搜索结果列表（无需 API Key）。",
        inputSchema={
            "type": "object",
            "properties": {
                "query":    {"type": "string", "description": "搜索关键词"},
                "max_results": {
                    "type": "integer",
                    "description": "返回结果数量（默认 8，最多 20）",
                    "default": 8,
                },
                "region":   {
                    "type": "string",
                    "description": "搜索区域（如 cn-zh、us-en，默认 wt-wt 全球）",
                    "default": "wt-wt",
                },
            },
            "required": ["query"],
        },
    ),
    types.Tool(
        name="web_extract",
        description="从网页 URL 提取结构化信息：标题、描述、正文摘要、所有链接。",
        inputSchema={
            "type": "object",
            "properties": {
                "url":          {"type": "string", "description": "目标 URL"},
                "extract_links": {
                    "type": "boolean",
                    "description": "是否提取页面链接（默认 false）",
                    "default": False,
                },
                "timeout":  {"type": "integer", "default": 15},
            },
            "required": ["url"],
        },
    ),
]


async def handle_web(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "web_fetch":
        return await _web_fetch(arguments)
    elif name == "web_search":
        return await _web_search(arguments)
    elif name == "web_extract":
        return await _web_extract(arguments)
    raise ValueError(f"未知 web 工具: {name}")


async def _web_fetch(args: dict) -> list[types.TextContent]:
    url     = args["url"]
    max_len = int(args.get("max_len", 5000))
    timeout = int(args.get("timeout", 15))
    try:
        import httpx
        from bs4 import BeautifulSoup
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
        soup  = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text  = soup.get_text(separator="\n", strip=True)
        text  = "\n".join(line for line in text.splitlines() if line.strip())
        if len(text) > max_len:
            text = text[:max_len] + f"\n\n... [已截断，共 {len(text)} 字符]"
        return [types.TextContent(type="text", text=f"🌐 {url}\n\n{text}")]
    except ImportError:
        return [types.TextContent(type="text",
            text="❌ 需要安装依赖: pip install httpx beautifulsoup4")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ 抓取失败: {e}")]


async def _web_search(args: dict) -> list[types.TextContent]:
    query       = args["query"]
    max_results = min(20, int(args.get("max_results", 8)))
    region      = args.get("region", "wt-wt")
    try:
        import httpx
        # DuckDuckGo HTML 搜索（无需 API Key）
        params = {"q": query, "kl": region, "kp": "-1"}
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            resp = await client.get(
                "https://html.duckduckgo.com/html/",
                params=params, headers=headers,
            )
        from bs4 import BeautifulSoup
        soup    = BeautifulSoup(resp.text, "html.parser")
        results = []
        for r in soup.select(".result")[:max_results]:
            title_el = r.select_one(".result__title")
            url_el   = r.select_one(".result__url")
            snip_el  = r.select_one(".result__snippet")
            if title_el:
                results.append({
                    "title":   title_el.get_text(strip=True),
                    "url":     url_el.get_text(strip=True) if url_el else "",
                    "snippet": snip_el.get_text(strip=True) if snip_el else "",
                })
        if not results:
            return [types.TextContent(type="text", text=f"🔍 '{query}' 无搜索结果")]
        lines = [f"🔍 搜索: {query}  （{len(results)} 条结果）\n"]
        for i, r in enumerate(results, 1):
            lines.append(f"**{i}. {r['title']}**")
            lines.append(f"   {r['url']}")
            if r["snippet"]:
                lines.append(f"   {r['snippet']}")
            lines.append("")
        return [types.TextContent(type="text", text="\n".join(lines))]
    except ImportError:
        return [types.TextContent(type="text",
            text="❌ 需要安装依赖: pip install httpx beautifulsoup4")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ 搜索失败: {e}")]


async def _web_extract(args: dict) -> list[types.TextContent]:
    url           = args["url"]
    extract_links = bool(args.get("extract_links", False))
    timeout       = int(args.get("timeout", 15))
    try:
        import httpx
        from bs4 import BeautifulSoup
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
        soup        = BeautifulSoup(resp.text, "html.parser")
        title       = soup.title.string.strip() if soup.title and soup.title.string else "（无标题）"
        desc_tag    = soup.find("meta", attrs={"name": "description"})
        _content    = desc_tag.get("content") if desc_tag else ""
        _content    = _content[0] if isinstance(_content, list) else _content
        description = _content.strip() if _content else "（无描述）"
        # 正文摘要（取前 500 字）
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        body_text = soup.get_text(separator=" ", strip=True)[:500]
        lines = [
            f"🌐 **{title}**",
            f"URL: {url}",
            f"描述: {description}",
            f"\n**正文摘要:**\n{body_text}...",
        ]
        if extract_links:
            links = []
            for a in soup.find_all("a", href=True)[:20]:
                href = str(a["href"])
                text = a.get_text(strip=True)
                if href.startswith("http") and text:
                    links.append(f"- [{text}]({href})")
            if links:
                lines.append(f"\n**页面链接（前 {len(links)} 条）:**")
                lines.extend(links)
        return [types.TextContent(type="text", text="\n".join(lines))]
    except ImportError:
        return [types.TextContent(type="text",
            text="❌ 需要安装依赖: pip install httpx beautifulsoup4")]
    except Exception as e:
        return [types.TextContent(type="text", text=f"❌ 提取失败: {e}")]
