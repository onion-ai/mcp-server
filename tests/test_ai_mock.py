"""
ai 工具 mock 测试

使用 unittest.mock 模拟 LLM 调用，不消耗真实 API。
"""

import pytest
from unittest.mock import AsyncMock, patch

from onion_mcp_server.tools.ai import handle_ai, AI_TOOLS


# ── 工具定义完整性 ────────────────────────────────────────────

def test_ai_tool_count():
    assert len(AI_TOOLS) == 6


def test_ai_tool_names():
    names = {t.name for t in AI_TOOLS}
    assert names == {
        "ai_chat", "ai_translate", "ai_summarize",
        "ai_rewrite", "ai_extract", "ai_classify",
    }


def test_ai_tools_required_fields():
    required_map = {
        "ai_chat":      ["message"],
        "ai_translate": ["text"],
        "ai_summarize": ["text"],
        "ai_rewrite":   ["text"],
        "ai_extract":   ["text"],
        "ai_classify":  ["text"],
    }
    for tool in AI_TOOLS:
        expected = required_map[tool.name]
        actual   = tool.inputSchema.get("required", [])
        assert actual == expected, f"{tool.name} required 字段不匹配"


# ── ai_chat ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_chat_basic():
    with patch(
        "onion_mcp_server.tools.ai.llm_chat",
        new=AsyncMock(return_value="你好！有什么可以帮你？"),
    ):
        result = await handle_ai("ai_chat", {"message": "你好"})
        assert result[0].text == "你好！有什么可以帮你？"


@pytest.mark.asyncio
async def test_ai_chat_with_system_and_history():
    mock_chat = AsyncMock(return_value="好的，我是你的助手。")
    with patch("onion_mcp_server.tools.ai.llm_chat", new=mock_chat):
        await handle_ai("ai_chat", {
            "message": "继续",
            "system":  "你是一个助手",
            "history": [
                {"role": "user",      "content": "你好"},
                {"role": "assistant", "content": "你好！"},
            ],
            "temperature": 0.5,
        })
        # 验证 messages 构建正确
        call_args = mock_chat.call_args
        messages  = call_args[0][0]
        assert messages[0]["role"]    == "system"
        assert messages[1]["role"]    == "user"
        assert messages[2]["role"]    == "assistant"
        assert messages[3]["role"]    == "user"
        assert messages[3]["content"] == "继续"
        assert call_args[1]["temperature"] == 0.5


@pytest.mark.asyncio
async def test_ai_chat_no_system():
    mock_chat = AsyncMock(return_value="ok")
    with patch("onion_mcp_server.tools.ai.llm_chat", new=mock_chat):
        await handle_ai("ai_chat", {"message": "hi"})
        messages = mock_chat.call_args[0][0]
        # 无 system 时第一条应为 user
        assert messages[0]["role"] == "user"


# ── ai_translate ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_translate_default():
    with patch(
        "onion_mcp_server.tools.ai.llm_call",
        new=AsyncMock(return_value="你好，世界"),
    ):
        result = await handle_ai("ai_translate", {"text": "Hello, world"})
        assert result[0].text == "你好，世界"


@pytest.mark.asyncio
async def test_ai_translate_prompt_contains_target():
    mock_call = AsyncMock(return_value="Bonjour")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_translate", {
            "text":            "Hello",
            "target_language": "法文",
            "style":           "casual",
        })
        prompt = mock_call.call_args[0][0]
        assert "法文" in prompt
        assert "口语" in prompt


# ── ai_summarize ──────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_summarize_bullets():
    mock_call = AsyncMock(return_value="- 要点1\n- 要点2\n- 要点3")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        result = await handle_ai("ai_summarize", {
            "text": "很长的文章...",
            "mode": "bullets",
            "max_points": 3,
        })
        prompt = mock_call.call_args[0][0]
        assert "3" in prompt
        assert result[0].text.startswith("- ")


@pytest.mark.asyncio
async def test_ai_summarize_one_line():
    mock_call = AsyncMock(return_value="这是一句话摘要。")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_summarize", {"text": "...", "mode": "one_line"})
        prompt = mock_call.call_args[0][0]
        assert "一句话" in prompt


@pytest.mark.asyncio
async def test_ai_summarize_with_language():
    mock_call = AsyncMock(return_value="Summary in English")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_summarize", {
            "text":     "中文文章...",
            "mode":     "paragraph",
            "language": "英文",
        })
        prompt = mock_call.call_args[0][0]
        assert "英文" in prompt


# ── ai_rewrite ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_rewrite_formal():
    mock_call = AsyncMock(return_value="正式改写结果")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_rewrite", {"text": "随便说说", "mode": "formal"})
        prompt = mock_call.call_args[0][0]
        assert "正式" in prompt


@pytest.mark.asyncio
async def test_ai_rewrite_concise():
    mock_call = AsyncMock(return_value="精简结果")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_rewrite", {"text": "很长的文字...", "mode": "concise"})
        prompt = mock_call.call_args[0][0]
        assert "精简" in prompt or "冗余" in prompt


@pytest.mark.asyncio
async def test_ai_rewrite_with_instruction():
    mock_call = AsyncMock(return_value="改写结果")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_rewrite", {
            "text":        "原文",
            "mode":        "formal",
            "instruction": "不超过50字",
        })
        prompt = mock_call.call_args[0][0]
        assert "不超过50字" in prompt


# ── ai_extract ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_extract_markdown():
    mock_call = AsyncMock(return_value="**人名**\n- 张三\n\n**地名**\n- 北京")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        result = await handle_ai("ai_extract", {
            "text":          "张三在北京工作",
            "fields":        ["人名", "地名"],
            "output_format": "markdown",
        })
        assert "张三" in result[0].text


@pytest.mark.asyncio
async def test_ai_extract_json():
    mock_response = '{"人名": ["张三"], "地名": ["北京"]}'
    mock_call = AsyncMock(return_value=mock_response)
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        result = await handle_ai("ai_extract", {
            "text":          "张三在北京工作",
            "fields":        ["人名", "地名"],
            "output_format": "json",
        })
        # 应被包装为代码块
        assert "```json" in result[0].text
        assert "张三" in result[0].text


@pytest.mark.asyncio
async def test_ai_extract_default_fields():
    mock_call = AsyncMock(return_value="提取结果")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_extract", {"text": "测试文本"})
        prompt = mock_call.call_args[0][0]
        # 默认字段应包含在 prompt 中
        assert "关键词" in prompt
        assert "人名" in prompt


# ── ai_classify ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_ai_classify_sentiment():
    mock_call = AsyncMock(return_value="分类结果：正面\n理由：语气积极")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        result = await handle_ai("ai_classify", {
            "text": "这个产品真的很棒！",
            "task": "sentiment",
        })
        assert "正面" in result[0].text


@pytest.mark.asyncio
async def test_ai_classify_custom_ok():
    mock_call = AsyncMock(return_value="分类结果：投诉\n理由：用户表达不满")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        prompt = mock_call.call_args[0][0]
        assert "投诉" in prompt
        assert "咨询" in prompt


@pytest.mark.asyncio
async def test_ai_classify_custom_no_labels():
    result = await handle_ai("ai_classify", {
        "text":   "测试",
        "task":   "custom",
        "labels": [],
    })
    assert "❌" in result[0].text
    assert "labels" in result[0].text


@pytest.mark.asyncio
async def test_ai_classify_no_explain():
    mock_call = AsyncMock(return_value="负面")
    with patch("onion_mcp_server.tools.ai.llm_call", new=mock_call):
        await handle_ai("ai_classify", {
            "text":    "很糟糕",
            "task":    "sentiment",
            "explain": False,
        })
        prompt = mock_call.call_args[0][0]
        assert "只输出分类结果" in prompt


# ── 未知工具名 ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_unknown_tool():
    with pytest.raises(ValueError, match="未知 ai 工具"):
        await handle_ai("ai_unknown", {})