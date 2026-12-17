"""wk02_helpers.py — the fake model for Week 2's demos.

Both Week 2 notebooks import this file; keep it next to them in notebooks/. You read it; you never run it on its own.

Why a fake? The demos are about timing and failure, so they need a model that is free, needs no key,
takes a known time, and fails exactly when we ask it to. The fake has the same shape as a real reply:
text plus token counts, so the cost formula from Week 1 works on it unchanged. Your capstone code never
uses it: `src/pipeline/` always calls the real model.
"""
import asyncio
import random
import time
from dataclasses import dataclass

import httpx
import openai

DEMO_QUESTIONS = [
    "What is retrieval-augmented generation in one sentence?",
    "Name three real-world uses of vector databases.",
    "Why might an LLM produce confident but incorrect answers?",
    "What is a Pydantic BaseModel and when would you use one?",
    "Explain async and await in plain language.",
    "What is the difference between a chatbot and an agent?",
    "List three common chunking strategies for documents.",
    "Why do we use exponential backoff for retries?",
    "Give a one-line definition of an embedding.",
    "When would you choose fine-tuning over RAG?",
    "What is the role of a system prompt?",
    "Explain what asyncio.gather does in one sentence.",
    "What is the purpose of a .env file?",
    "Why is structured logging useful for AI systems?",
    "Name two trade-offs of long-context prompting.",
    "What is the role of a retriever in a RAG pipeline?",
    "Give one example of when NOT to use an LLM.",
    "What does temperature do in an LLM call?",
    "What is the difference between sync and async I/O?",
    "What is the difference between batching and streaming?",
]

_CANNED = {
    "retrieval-augmented": "RAG retrieves passages from your documents and gives them to the model, so answers rest on your sources.",
    "vector database": "Semantic search, the retrieval step of RAG, and recommendations.",
    "pydantic": "A typed Python class that validates data when it is created; use it for inputs, settings and model outputs.",
    "backoff": "Each retry waits twice as long as the last, so a struggling service gets time to recover.",
    "gather": "It runs many coroutines at once and returns their results in the order you passed them.",
    "async": "While one call waits on the network, the program gets on with other calls instead of standing still.",
    "temperature": "It sets how much the wording varies: 0 for the most likely answer, higher for more variety.",
}


class FakeLLMError(openai.APIConnectionError):
    """What the fake raises when it is told to fail: a connection error, the kind of failure worth retrying."""

    def __init__(self, message: str):
        super().__init__(message=message, request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"))


@dataclass
class FakeReply:
    """The parts of a real reply the demos use: the text and the two token counts."""
    text: str
    prompt_tokens: int
    completion_tokens: int


_rng = random.Random()


def seed(n: int) -> None:
    """Make the fake's random latencies and failures repeat exactly from here on."""
    _rng.seed(n)


def _reply(question: str) -> FakeReply:
    q = question.lower()
    text = next((a for k, a in _CANNED.items() if k in q), f"(fake answer) A short reply to: {question}")
    return FakeReply(text=text, prompt_tokens=len(question) // 4 + 12, completion_tokens=len(text) // 4)


async def fake_ask_llm(question: str, *, latency: float | None = None, fail_rate: float = 0.0) -> FakeReply:
    """Wait `latency` seconds (default: random 0.3–1.5 s), then fail with probability `fail_rate`, else reply."""
    await asyncio.sleep(_rng.uniform(0.3, 1.5) if latency is None else latency)
    if fail_rate and _rng.random() < fail_rate:
        raise FakeLLMError(f"simulated failure: {question[:30]}")
    return _reply(question)


def fake_ask_llm_sync(question: str, *, latency: float = 0.5) -> FakeReply:
    """The same fake, written the ordinary (blocking) way, for the sync-vs-async comparison."""
    time.sleep(latency)
    return _reply(question)


def make_flaky(fails: int):
    """An async fake that fails `fails` times, then succeeds: retry behaviour you can predict exactly."""
    calls = {"n": 0}

    async def flaky(question: str) -> FakeReply:
        calls["n"] += 1
        await asyncio.sleep(0.1)
        if calls["n"] <= fails:
            raise FakeLLMError(f"simulated failure {calls['n']} of {fails}")
        return _reply(question)

    return flaky
