from functools import cache
from pathlib import Path


@cache
def load_stylesheet(name: str) -> str:
    return Path(__file__).with_name(name).read_text(encoding="utf-8")
