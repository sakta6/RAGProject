"""One JSON record per log line, written to a file."""
import json
import logging
from pathlib import Path


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({
            "ts": round(record.created, 3),     # Unix time the record was made
            "level": record.levelname,
            "msg": record.getMessage(),
            "logger": record.name,
        })


def get_logger(name: str = "pipeline", log_path: Path = Path("logs/pipeline.log")) -> logging.Logger:
    """The same logger every time it is called; the file handler is attached only once."""
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(JsonFormatter())
    log.addHandler(handler)
    return log