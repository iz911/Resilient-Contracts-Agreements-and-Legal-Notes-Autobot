"""Source abstraction for Tool 2.

A Source turns *somewhere a change might live* into raw text we can analyze.
Adding a new source (a different gazette, a regulator's circulars page, an RSS
feed) is just a new subclass registered in __init__.py — nothing else changes.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RawChange:
    source: str
    source_ref: str = ""       # URL / gazette no / fixture id
    title: str = ""
    published_date: str = ""
    raw_text: str = ""


class Source(ABC):
    #: short stable id used by the API (e.g. "fixture", "url", "gazette")
    name: str = "source"

    @abstractmethod
    def fetch(self, **kwargs) -> list[RawChange]:
        """Return one or more RawChange records."""
        raise NotImplementedError
