"""Typed configuration + run summary — Pydantic v2 models.

Two models with different roles:
  - Settings:    config (same every run; loaded at module init)
  - RunSummary:  observation (one row per execution; produced at run end)
"""
from __future__ import annotations
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load .env once, before any Settings() is constructed, so the defaults below
# can read OPENAI_API_KEY / USE_FAKE from it.
load_dotenv()


def _env_bool(name: str, default: bool) -> bool:
    """Read a boolean from the environment; fall back to `default` if unset."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _default_use_fake() -> bool:
    """Fake LLM unless a real key is available. USE_FAKE overrides either way."""
    return _env_bool("USE_FAKE", default=not os.getenv("OPENAI_API_KEY"))


class Settings(BaseModel):
    """Runtime configuration. Validated at construction."""

    questions_csv: Path  = Path("data/questions.csv")
    results_json:  Path  = Path("results.json")
    results_db:    Path  = Path("results.db")
    batch_size:    int   = Field(5,   gt=0, le=20)
    fail_rate:     float = Field(0.0, ge=0.0, le=1.0)
    model:         str   = Field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    use_fake:      bool  = Field(default_factory=_default_use_fake)


class RunSummary(BaseModel):
    """One row per pipeline execution. Persisted to the `runs` table."""

    started_at:       float
    elapsed_seconds:  float = Field(ge=0.0)
    n_questions:      int   = Field(ge=0)
    n_succeeded:      int   = Field(ge=0)
    n_retries_total:  int   = Field(ge=0)
    total_cost_usd:   float = Field(ge=0.0)
    fail_rate:        float = Field(ge=0.0, le=1.0)
    use_fake:         bool