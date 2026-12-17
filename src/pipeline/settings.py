from pathlib import Path

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2] 


class Settings(BaseModel):
    model: str = "gpt-4o-mini"
    system_prompt: str = "You are concise."
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    price_in_per_1m: float = Field(default=0.15, ge=0.0)    # USD, gpt-4o-mini list price when written
    price_out_per_1m: float = Field(default=0.60, ge=0.0)   # check the OpenAI pricing page
    batch_size: int = Field(default=5, gt=0, le=20)
    max_tries: int = Field(default=3, ge=1, le=5)
    questions_csv: Path = ROOT / "data" / "questions.csv"
    db_path: Path = ROOT / "data" / "answers.db"
    log_path: Path = ROOT / "logs" / "pipeline.log"