from __future__ import annotations

import re
from typing import Iterable


def normalize_text(parts: Iterable[str]) -> str:
    joined = "\n".join(p for p in parts if p).strip()
    joined = re.sub(r"\s+", " ", joined)
    return joined.lower()


def contains_any(text: str, phrases: Iterable[str]) -> bool:
    t = text.lower()
    return any(p.lower() in t for p in phrases)


