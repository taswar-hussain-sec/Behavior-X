from dataclasses import dataclass
from pathlib import Path

from ml.config import DATA, MODELS

MODEL_HASH = "b72ae13cf81e1aefe06ce5d80bd1bc56a891e4f15f6bde02785565bdbb6923df"
VERSION = "phase6/xgb7"
THRESHOLD = 0.5107298493385315
PROTOCOL = "timing_v1_five"
SCHEMA = "timing_v1"
ORIGINS = tuple(f"http://{host}:{port}" for host in ("localhost","127.0.0.1") for port in (5173,8000))


@dataclass(frozen=True)
class Settings:
    local: Path = DATA / "local_demo"
    model: Path = MODELS / "phase6" / "selected.joblib"
    challenge_seconds: int = 180
    enrollment_seconds: int = 1800
    session_seconds: int = 3600
    requests_per_minute: int = 120
    max_body: int = 16384
