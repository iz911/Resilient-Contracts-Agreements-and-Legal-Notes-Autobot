"""Case law citator package — abstract interface + implementations."""
import logging
from functools import lru_cache

from .base import CaseCitatorProvider, CaseTreatment, Treatment
from .mock_citator import LocalMockCitator
from .laws_sg_citator import LawsSgCitator
from .opencourt_citator import OpenCourtCitator

__all__ = [
    "CaseCitatorProvider",
    "CaseTreatment",
    "Treatment",
    "LocalMockCitator",
    "LawsSgCitator",
    "OpenCourtCitator",
    "get_citator",
]


@lru_cache(maxsize=4)
def _opencourt_citator(api_key: str, url: str, timeout: int, user_agent: str) -> OpenCourtCitator | None:
    """One citator per configuration, so its cache lasts between requests. None if the URL is unusable."""
    from ..opencourt_client import OpenCourtClient
    try:
        return OpenCourtCitator(OpenCourtClient(api_key, url, timeout, user_agent))
    except ValueError as e:
        logging.getLogger(__name__).warning("OpenCourt is off: %s", e)
        return None


def get_citator() -> CaseCitatorProvider:
    """Resolve the configured citator provider (CITATOR_PROVIDER).

    'opencourt' is the default, and needs OPENCOURT_API_KEY. Without a key it makes no network calls and the
    offline citator is used, so Keystone always runs with no keys at all.
    """
    from ..config import get_settings
    s = get_settings()
    provider = s.citator_provider.strip().lower()
    if provider == "opencourt" and s.opencourt_enabled:
        citator = _opencourt_citator(s.opencourt_api_key.strip(), s.opencourt_mcp_url, s.request_timeout, s.user_agent)
        if citator is not None:
            return citator
    if provider == "laws_sg":
        return LawsSgCitator()
    if provider == "lawnet":
        from .lawnet_citator import LawNetCitator
        return LawNetCitator(api_key=getattr(s, "lawnet_api_key", ""))
    return LocalMockCitator()
