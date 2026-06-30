"""Generate monitor code slugs from display names."""

from __future__ import annotations

import re

from repositories.monitor_repository import MonitorRepository


def slugify_name(name: str) -> str:
    code = name.lower()
    code = re.sub(r"[^a-z0-9]+", "_", code)
    code = re.sub(r"_+", "_", code).strip("_")
    return code or "monitor"


def ensure_unique_code(repo: MonitorRepository, base_code: str) -> str:
    code = base_code
    suffix = 2
    while repo.get_monitor_by_code(code):
        code = f"{base_code}_{suffix}"
        suffix += 1
    return code
