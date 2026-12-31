"""tests/test_pipeline.py — REFERENCE for Week 3 Lab Step 2.

Two mocked unit tests. We mock the LLM boundary and verify behaviour of the
wrappers above it.

Works whether Settings.use_fake is True or False:
  - test_ask_llm_calls_once   patches the OpenAI client create() call
  - test_retry_three_times    patches ask_llm itself (what ask_llm_with_retry calls)

Run with:
    pytest tests/test_pipeline.py -v
"""
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from src.pipeline.fake_llm import FakeLLMError


# ─────────────────────────────────────────────────────────────────────────────
# 2b — ask_llm calls the LLM exactly once and returns the right shape
# ─────────────────────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_ask_llm_calls_fake_once():
    """ask_llm should invoke the underlying LLM call exactly once per call."""
    # Build a fake OpenAI chat-completion response shape
    mock_choice = MagicMock()
    mock_choice.message.content = "Mocked answer."
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]

    with patch(
        "src.pipeline.pipeline._client.chat.completions.create",
        AsyncMock(return_value=mock_response),
    ) as m:
        from src.pipeline.pipeline import ask_llm, Question
        result = await ask_llm(Question(text="What is RAG?"))

    assert m.call_count == 1
    assert result.text == "Mocked answer."


# ─────────────────────────────────────────────────────────────────────────────
# 2c — ask_llm_with_retry hits 3 times on persistent failure
# ─────────────────────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_retry_three_times_on_failure():
    """ask_llm_with_retry should attempt 3 times before giving up.

    We mock ask_llm (the function ask_llm_with_retry calls) to always raise,
    and mock asyncio.sleep so the test doesn't wait for real backoff delays.
    """
    with patch(
        "src.pipeline.pipeline.ask_llm",
        AsyncMock(side_effect=FakeLLMError("simulated")),
    ) as m_call, patch(
        "src.pipeline.pipeline.asyncio.sleep",
        AsyncMock(),
    ):
        from src.pipeline.pipeline import ask_llm_with_retry, Question
        with pytest.raises(FakeLLMError):
            await ask_llm_with_retry(Question(text="What is RAG?"), tries=3)

    assert m_call.call_count == 3