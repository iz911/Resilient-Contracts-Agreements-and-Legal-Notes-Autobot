"""Abstract base for case law citator providers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class Treatment(str, Enum):
    FOLLOWED = "followed"
    REFERRED = "referred"
    DISTINGUISHED = "distinguished"
    OVERRULED = "overruled"
    NOT_FOLLOWED = "not_followed"
    EXPLAINED = "explained"


@dataclass
class CaseTreatment:
    """How a later case treated an earlier case."""
    citing_case: str         # Neutral citation of the later case, e.g. "[2024] SGCA 5"
    cited_case: str          # Neutral citation of the earlier case
    treatment: Treatment
    paragraph: str = ""      # The paragraph number in the citing case
    summary: str = ""        # One-line summary of the treatment
    date: str = ""           # Date of the citing judgment
    url: str = ""            # Where to read the citing judgment


class CaseCitatorProvider(ABC):
    """Abstract interface for case law citation networks."""

    name: str = "base"

    @abstractmethod
    def get_treatments(self, neutral_citation: str) -> list[CaseTreatment]:
        """Get all treatments of the given case (how later cases treated it)."""
        raise NotImplementedError

    @abstractmethod
    def is_good_law(self, neutral_citation: str) -> bool | None:
        """Check whether the case is still good law.
        
        Returns:
            True = good law, False = overruled/not followed, None = unknown.
        """
        raise NotImplementedError

    @abstractmethod
    def get_provisions_construed(self, neutral_citation: str) -> list[str]:
        """Get statutory provisions the case construed."""
        raise NotImplementedError
