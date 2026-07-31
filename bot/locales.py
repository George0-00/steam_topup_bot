import json
from pathlib import Path

LOCALES_DIR = Path(__file__).parent.parent / "locales"

_cache: dict[str, dict] = {}


def _load_locale(lang: str) -> dict:
    if lang not in _cache:
        path = LOCALES_DIR / f"{lang}.json"
        if not path.exists():
            path = LOCALES_DIR / "ru.json"
        _cache[lang] = json.loads(path.read_text(encoding="utf-8"))
    return _cache[lang]


def get_text(key: str, lang: str = "ru", **kwargs) -> str:
    data = _load_locale(lang)
    parts = key.split(".")
    value = data
    for part in parts:
        value = value[part]
    if kwargs:
        return value.format(**kwargs)
    return value
