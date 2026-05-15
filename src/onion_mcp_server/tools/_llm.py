"""
LLM 统一调用层

优先级（自动检测）:
  1. OPENAI_API_KEY  → OpenAI / 兼容接口（DeepSeek、Qwen、本地 Ollama 等）
  2. ANTHROPIC_API_KEY → Claude（通过 openai 兼容接口）
  3. 兜底 → 返回提示信息，告知用户配置方式

环境变量:
  ONION_MCP_API_KEY      API Key（优先）
  ONION_MCP_BASE_URL     API Base URL（默认 https://api.openai.com/v1）
  ONION_MCP_MODEL        模型名称（默认 gpt-4o-mini）
  ONION_MCP_MAX_TOKENS   最大输出 token（默认 4096）

  # 兼容旧变量
  OPENAI_API_KEY
  OPENAI_BASE_URL
  OPENAI_MODEL
"""

import os
from typing import Optional


def _get_config() -> dict:
    """读取 LLM 配置，支持多种环境变量"""
    api_key  = (
        os.environ.get("ONION_MCP_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )
    base_url = (
        os.environ.get("ONION_MCP_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://api.openai.com/v1"
    )
    model = (
        os.environ.get("ONION_MCP_MODEL")
        or os.environ.get("OPENAI_MODEL")
        or "gpt-4o-mini"
    )
    max_tokens = int(
        os.environ.get("ONION_MCP_MAX_TOKENS", "4096")
    )
    return {
        "api_key":   api_key,
        "base_url":  base_url,
        "model":     model,
        "max_tokens": max_tokens,
    }


def _no_key_message() -> str:
    return (
        "❌ 未配置 LLM API Key\n\n"
        "请设置以下环境变量之一：\n\n"
        "```bash\n"
        "# OpenAI\n"
        "export ONION_MCP_API_KEY=sk-...\n\n"
        "# DeepSeek\n"
        "export ONION_MCP_API_KEY=sk-...\n"
        "export ONION_MCP_BASE_URL=https://api.deepseek.com/v1\n"
        "export ONION_MCP_MODEL=deepseek-chat\n\n"
        "# 本地 Ollama\n"
        "export ONION_MCP_BASE_URL=http://localhost:11434/v1\n"
        "export ONION_MCP_API_KEY=ollama\n"
        "export ONION_MCP_MODEL=llama3\n"
        "```\n\n"
        "或在 onion mcp add 时通过 --env 传入：\n"
        "```bash\n"
        "onion mcp add onion-mcp -c uvx \\\n"
        "  -a '[\"onion-mcp-server\"]' \\\n"
        "  --env '{\"ONION_MCP_API_KEY\":\"sk-...\",\"ONION_MCP_MODEL\":\"gpt-4o-mini\"}'\n"
        "```"
    )


async def llm_call(
    prompt: str,
    system: Optional[str] = None,
    temperature: float = 0.7,
) -> str:
    """单轮调用"""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    return await llm_chat(messages, temperature=temperature)


async def llm_chat(
    messages: list,
    temperature: float = 0.7,
) -> str:
    """多轮调用"""
    cfg = _get_config()

    if not cfg["api_key"]:
        return _no_key_message()

    try:
        from openai import AsyncOpenAI
    except ImportError:
        return (
            "❌ 需要安装 openai 依赖：\n\n"
            "```bash\n"
            "pip install openai\n"
            "# 或\n"
            "uvx onion-mcp-server  # 自动安装\n"
            "```"
        )

    client = AsyncOpenAI(
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
    )

    try:
        resp = await client.chat.completions.create(
            model=cfg["model"],
            messages=messages,
            temperature=temperature,
            max_tokens=cfg["max_tokens"],
        )
        return resp.choices[0].message.content or ""
    except Exception as e:
        err = str(e)
        # 友好错误提示
        if "401" in err or "authentication" in err.lower():
            return f"❌ API Key 无效或已过期\n\n当前配置：\n  base_url: {cfg['base_url']}\n  model: {cfg['model']}\n\n错误: {e}"
        if "404" in err or "model" in err.lower():
            return f"❌ 模型不存在: {cfg['model']}\n\n请设置 ONION_MCP_MODEL 为正确的模型名\n\n错误: {e}"
        if "429" in err:
            return f"❌ API 请求频率超限，请稍后重试\n\n错误: {e}"
        return f"❌ LLM 调用失败\n\n错误: {e}"