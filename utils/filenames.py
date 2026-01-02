import re
from typing import Dict


def sanitize_slug(text: str, max_len: int = 80) -> str:
    t = (text or "").strip().lower()

    # common model quirks
    t = re.sub(r"^filename\s*:\s*", "", t)
    t = t.strip().strip('"').strip("'")

    # spaces/hyphens -> underscore
    t = re.sub(r"[\s\-]+", "_", t)

    # keep only safe chars
    t = re.sub(r"[^a-z0-9_]", "", t)

    # collapse underscores
    t = re.sub(r"_+", "_", t).strip("_")

    if not t:
        t = "untitled_image"

    return t[:max_len]


def unique_name(base: str, ext: str, used: Dict[str, int]) -> str:
    ext = ext.lower()
    key = f"{base}{ext}"
    if key not in used:
        used[key] = 1
        return key

    used[key] += 1
    return f"{base}_{used[key]}{ext}"
