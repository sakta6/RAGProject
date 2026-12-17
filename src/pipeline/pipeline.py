import asyncio
import csv
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
from openai import APIConnectionError, AsyncOpenAI, InternalServerError, RateLimitError

from .logging_config import get_logger
from .models import Answer, Question, RunSummary
from .settings import ROOT, Settings

SETTINGS = Settings()
log = get_logger(log_path=SETTINGS.log_path)

# Failures that may not happen on the next try: the network (timeouts included), a rate limit, a server error.
# Anything else, such as a missing key or a bad request, fails the same way every time, so it isn't retried.
RETRYABLE = (APIConnectionError, RateLimitError, InternalServerError)


@lru_cache(maxsize=1)
def get_client() -> AsyncOpenAI:
    """One client for the whole run, created on first use (it reads OPENAI_API_KEY then).
    max_retries=0: the SDK would otherwise retry on its own, unlogged. Here every retry is ours, and logged."""
    return AsyncOpenAI(max_retries=0)


def cost_usd(tokens_in: int, tokens_out: int) -> float:
    """Week 1's formula: tokens in x input price + tokens out x output price."""
    return (tokens_in * SETTINGS.price_in_per_1m + tokens_out * SETTINGS.price_out_per_1m) / 1_000_000


async def ask_llm(q: Question) -> Answer:
    """One call: Week 1's model, system prompt and temperature, now async and timed."""
    t0 = time.perf_counter()
    resp = await get_client().chat.completions.create(
        model=SETTINGS.model,
        temperature=SETTINGS.temperature,
        messages=[
            {"role": "system", "content": SETTINGS.system_prompt},
            {"role": "user", "content": q.text},
        ],
    )
    ans = Answer(
        question=q.text,
        text=resp.choices[0].message.content or "",
        cost_usd=cost_usd(resp.usage.prompt_tokens, resp.usage.completion_tokens),
        latency_s=time.perf_counter() - t0,
    )
    log.info(f"asked: {q.text[:40]} ({ans.latency_s:.2f}s, ${ans.cost_usd:.6f})")
    return ans

    async def ask_llm_with_retry(q: Question, tries: int | None = None) -> Answer:
    """Up to `tries` attempts (default: the settings' max_tries), waiting 1 s, then 2 s, ... between them.
    Only RETRYABLE errors are retried; every error is logged and re-raised, so a failure is never silent.
    The answer's latency_s is what the user waited: every attempt and every pause."""
    tries = tries or SETTINGS.max_tries
    t0 = time.perf_counter()
    for attempt in range(tries):
        try:
            ans = await ask_llm(q)
        except RETRYABLE as exc:
            if attempt == tries - 1:
                log.error(f"gave up after {tries} tries: {q.text[:40]} ({exc!r})")
                raise
            log.warning(f"retry {attempt + 1} for: {q.text[:40]} ({exc!r})")
            await asyncio.sleep(2 ** attempt)
        except Exception as exc:
            log.error(f"not retried: {q.text[:40]} ({exc!r})")
            raise
        else:
            ans.retries = attempt
            ans.latency_s = time.perf_counter() - t0
            return ans
    raise RuntimeError("unreachable")


async def run_in_batches(questions: list[Question], batch_size: int | None = None
                         ) -> tuple[list[Answer], list[Question]]:
    """Each batch runs in parallel; a question that fails every try is kept aside, not fatal."""
    batch_size = batch_size or SETTINGS.batch_size
    answers: list[Answer] = []
    failed: list[Question] = []
    for i in range(0, len(questions), batch_size):
        chunk = questions[i : i + batch_size]
        log.info(f"batch {i // batch_size + 1}: {len(chunk)} questions")
        results = await asyncio.gather(*(ask_llm_with_retry(q) for q in chunk), return_exceptions=True)
        for q, r in zip(chunk, results):
            if isinstance(r, BaseException):
                failed.append(q)
            else:
                answers.append(r)
        await asyncio.sleep(0.1)                        # a short pause between batches
    return answers, failed

def load_questions(path: Path | None = None) -> list[Question]:
    """Read a CSV with a `text` column (default: data/questions.csv); blank rows are skipped.
    utf-8-sig also reads the invisible mark Excel puts at the start of a "CSV UTF-8" file."""
    path = path or SETTINGS.questions_csv
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if "text" not in (reader.fieldnames or []):
            raise ValueError(f"{path} needs a 'text' column; its header is {reader.fieldnames}")
        return [Question(text=row["text"].strip()) for row in reader if (row.get("text") or "").strip()]


def summarise_run(answers: list[Answer], n_questions: int, started_at: float, elapsed_s: float) -> RunSummary:
    """Roll the answers up into one row, with the two KPIs measured the way Week 1 did."""
    latencies = [a.latency_s for a in answers]
    return RunSummary(
        started_at=started_at,
        elapsed_s=elapsed_s,
        model=SETTINGS.model,
        n_questions=n_questions,
        n_failed=n_questions - len(answers),
        n_retries_total=sum(a.retries for a in answers),
        total_cost_usd=sum(a.cost_usd for a in answers),
        cost_per_query=float(np.mean([a.cost_usd for a in answers])) if answers else 0.0,
        latency_p50_s=float(np.percentile(latencies, 50)) if answers else 0.0,
        latency_p95_s=float(np.percentile(latencies, 95)) if answers else 0.0,
    )    