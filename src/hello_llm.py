
# %pip install -q openai python-dotenv numpy    # your own machine only

import os, sys, time
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()                                   # reads .env if there is one; a key already set (Vocareum's) wins
print("Python     :", sys.version.split()[0], "✓" if sys.version_info >= (3, 10) else "✗ (needs 3.10 or later)")
print("OpenAI key :", "set ✓" if os.environ.get("OPENAI_API_KEY") else "MISSING ✗ (see the lab guide, Troubleshooting)")
SYSTEM_PROMPT = "You are concise."
client = OpenAI()                               # reads OPENAI_API_KEY from the environment: the key never appears in code
MODEL = "gpt-4o-mini"                           # the programme's default model: fast, cheap, good enough to start
print("Model      :", MODEL)

def call(question: str, system: str = SYSTEM_PROMPT, temperature: float = 0.0):
    """Send one question to the model. Returns the whole response object."""
    return client.chat.completions.create(
        model=MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ],
    )


def ask(question: str, system: str = SYSTEM_PROMPT, temperature: float = 0.0) -> str:
    """Send one question to the model. Returns the answer text."""
    return call(question, system, temperature).choices[0].message.content

