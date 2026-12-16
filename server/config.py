import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
WORKFLOWS = DATA / "workflows"
RUNS = DATA / "runs"
SESSIONS = DATA / "sessions"
PROFILES = DATA / "profiles"
UI = BASE / "ui"
for d in (WORKFLOWS, RUNS, SESSIONS, PROFILES):
    d.mkdir(parents=True, exist_ok=True)

MAX_PARALLEL = int(os.getenv("MAX_PARALLEL_BROWSERS", "2"))
ALLOW_PRIVATE_URLS = os.getenv("ALLOW_PRIVATE_URLS", "1") == "1"
