from pydantic import BaseModel, Field

class Question(BaseModel):
    text: str = Field(min_length=1)


class Answer(BaseModel):
    question: str
    text: str
    cost_usd: float = Field(ge=0.0)
    latency_s: float = Field(ge=0.0)
    retries: int = Field(default=0, ge=0)

class RunSummary(BaseModel):
    started_at: float                       # Unix time when the run began
    elapsed_s: float = Field(ge=0.0)
    model: str
    n_questions: int = Field(ge=0)
    n_failed: int = Field(ge=0)
    n_retries_total: int = Field(ge=0)
    total_cost_usd: float = Field(ge=0.0)
    cost_per_query: float = Field(ge=0.0)   # KPI: mean cost of the answered questions
    latency_p50_s: float = Field(ge=0.0)    # KPI: median seconds per answer
    latency_p95_s: float = Field(ge=0.0)    # KPI: the time 95% of answers beat

