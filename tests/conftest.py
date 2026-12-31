"""tests/conftest.py — make the project root importable for tests.

Adds the repo root (the directory containing this `tests/` folder's parent)
to `sys.path` so tests can do `from src.pipeline.pipeline import ...` and
`from api.main import app` from anywhere.

It also pins the LLM mode for the test session. `test_pipeline.py` patches
`src.pipeline.pipeline._client`, which only exists on the real-OpenAI branch,
so the suite runs with `USE_FAKE=false` and a placeholder key. Nothing reaches
the network: every LLM boundary in the suite is mocked.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ["USE_FAKE"] = "false"
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-used-network-is-mocked")