"""Case law citator package — abstract interface + implementations."""
from .base import CaseCitatorProvider, CaseTreatment, Treatment
from .mock_citator import LocalMockCitator
from .laws_sg_citator import LawsSgCitator

__all__ = [
    "CaseCitatorProvider",
    "CaseTreatment",
    "Treatment",
    "LocalMockCitator",
    "LawsSgCitator",
    "get_citator",
]


def get_citator() -> CaseCitatorProvider:
    """Resolve the configured citator provider.

    Resolution order:
      1. CITATOR_PROVIDER env var ('mock' | 'laws_sg' | 'lawnet')
      2. Default: 'mock' (offline default per design decision)
    """
    from ..config import get_settings
    s = get_settings()
    provider = getattr(s, "citator_provider", "mock").lower()
    if provider == "laws_sg":
        return LawsSgCitator()
    if provider == "lawnet":
        from .lawnet_citator import LawNetCitator
        return LawNetCitator(api_key=getattr(s, "lawnet_api_key", ""))
    return LocalMockCitator()
