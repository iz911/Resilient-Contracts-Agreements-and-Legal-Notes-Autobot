"""Source registry. Add a new source here and Tool 2 can use it by name."""
from __future__ import annotations

from .base import RawChange, Source
from .fixtures_source import FixturesSource
from .web_source import GazetteSource, UrlSource

_REGISTRY: dict[str, Source] = {
    "fixture": FixturesSource(),
    "url": UrlSource(),
    "gazette": GazetteSource(),
}


def get_source(name: str) -> Source:
    if name not in _REGISTRY:
        raise KeyError(f"Unknown source '{name}'. Known: {', '.join(_REGISTRY)}")
    return _REGISTRY[name]


def register_source(source: Source) -> None:
    _REGISTRY[source.name] = source


def available_sources() -> list[str]:
    return list(_REGISTRY)


__all__ = [
    "RawChange", "Source", "FixturesSource", "UrlSource", "GazetteSource",
    "get_source", "register_source", "available_sources",
]
