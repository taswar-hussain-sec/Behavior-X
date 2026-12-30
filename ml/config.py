"""Shared defaults. Importing this module performs no dataset I/O."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
ARCHIVE = RAW / "Keystrokes.zip"
PROCESSED = DATA / "processed"
FEATURES = DATA / "features"
CHECKPOINTS = DATA / "checkpoints"
MODELS = ROOT / "models"
REPORTS = ROOT / "reports"

RANDOM_SEED = 42
EVENT_BATCH_SIZE = 50_000
COMPARISON_BATCH_SIZE = 10_000
GIB = 1024**3
# Combined processing budget across workers, to be enforced by future pipelines.
MEMORY_LIMIT_BYTES = 4 * GIB
TARGET_RAM_BYTES = 16 * GIB
# Planning warning only. Reassess after measuring output sizes.
DISK_WARNING_BYTES = 32 * GIB
