"""Client for the hosted OpenCourt MCP server (JSON-RPC 2.0 over HTTPS).

OpenCourt is Keystone's default case-law backend. It is used only when OPENCOURT_API_KEY is set; without a key
Keystone stays fully offline. Only citations are ever sent, never clause or template text.
"""
from __future__ import annotations

import ipaddress
import itertools
import json
from typing import Any
from urllib.parse import urlparse

import httpx

DEFAULT_OPENCOURT_MCP_URL = "https://opencourt.isaaclu.com/mcp"


class OpenCourtError(RuntimeError):
    """OpenCourt could not be reached, refused the request, or sent something unusable."""


def _is_public_host(host: str) -> bool:
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        labels = host.rstrip(".").split(".")
        return len(labels) >= 2 and all(labels) and labels[-1] not in {"local", "internal", "arpa", "localhost"}


def validate_mcp_url(raw_url: str) -> str:
    """The endpoint, normalized to end in /mcp. It carries the API key, so it must be public HTTPS."""
    url = (raw_url or "").strip().rstrip("/") or DEFAULT_OPENCOURT_MCP_URL
    if not url.endswith("/mcp"):
        url += "/mcp"
    parsed = urlparse(url)
    if parsed.scheme.lower() != "https" or not _is_public_host((parsed.hostname or "").lower()):
        raise ValueError(f"OPENCOURT_MCP_URL must be a public https:// address, e.g. {DEFAULT_OPENCOURT_MCP_URL}")
    return url


def _parse_rpc(body: str) -> dict[str, Any]:
    """The JSON-RPC reply, sent either as plain JSON or as a server-sent event stream."""
    text = body.strip()
    if not text.startswith("{"):
        data = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")]
        text = data[-1] if data else ""
    try:
        reply = json.loads(text)
    except json.JSONDecodeError:
        reply = None
    if not isinstance(reply, dict):
        raise OpenCourtError("OpenCourt sent a reply that isn't JSON-RPC.")
    return reply


class OpenCourtClient:
    """Stateless client. `transport` lets tests run without a network."""

    def __init__(self, api_key: str, url: str = DEFAULT_OPENCOURT_MCP_URL, timeout: float = 20,
                 user_agent: str = "Keystone", transport: httpx.BaseTransport | None = None):
        if not api_key:
            raise ValueError("OPENCOURT_API_KEY is not set.")
        self.url = validate_mcp_url(url)
        self._ids = itertools.count(1)
        self._timeout = timeout
        self._transport = transport
        self._headers = {
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": user_agent,
        }

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Call an OpenCourt tool and return its JSON payload. Raises OpenCourtError on any failure."""
        payload = {"jsonrpc": "2.0", "id": next(self._ids), "method": "tools/call",
                   "params": {"name": name, "arguments": arguments}}
        try:
            with httpx.Client(timeout=self._timeout, transport=self._transport) as http:
                resp = http.post(self.url, json=payload, headers=self._headers)
        except httpx.HTTPError as e:
            raise OpenCourtError(f"OpenCourt could not be reached ({type(e).__name__}).") from e
        if resp.status_code in (401, 403):
            raise OpenCourtError("OpenCourt refused the API key. Check OPENCOURT_API_KEY.")
        if resp.status_code != 200:
            raise OpenCourtError(f"OpenCourt answered with HTTP {resp.status_code}.")

        rpc = _parse_rpc(resp.text)
        if rpc.get("error"):
            raise OpenCourtError(f"OpenCourt error for {name}: {str(rpc['error'])[:200]}")
        result = rpc.get("result") or {}
        text = next((c.get("text", "") for c in result.get("content") or [] if c.get("text")), "")
        if result.get("isError"):
            raise OpenCourtError(f"OpenCourt error for {name}: {text[:200]}")
        try:
            data = json.loads(text) if text else {}
        except json.JSONDecodeError:
            data = None
        if not isinstance(data, dict):
            raise OpenCourtError(f"OpenCourt sent an unexpected reply for {name}: {text[:200]}")
        return data

    def resolve_case(self, citation: str, jurisdiction: str = "SG") -> dict[str, Any]:
        """Resolve a citation or case name."""
        return self.call_tool("resolve_citation", {"citation": citation, "jurisdiction": jurisdiction})

    def fetch_all_inbound_citations(self, citation: str, jurisdiction: str = "SG",
                                    max_items: int = 150) -> dict[str, Any]:
        """Later judgments citing a case, newest first, one entry per citing passage."""
        page_size = 50
        offset = 0
        seen: set[tuple] = set()
        citations: list[dict[str, Any]] = []
        meta: dict[str, Any] = {}
        while offset < max_items:
            limit = min(page_size, max_items - offset)
            res = self.call_tool("get_case_citations", {
                "citation": citation, "direction": "in", "limit": limit, "offset": offset,
                "jurisdiction": jurisdiction,
            })
            meta = meta or {k: res.get(k) for k in ("status", "document_id", "document", "total")}
            batch = res.get("citations") or []
            for item in batch:
                key = (item.get("from_document_id"), item.get("para"), item.get("raw"))
                if key not in seen:
                    seen.add(key)
                    citations.append(item)
            offset += len(batch)
            if len(batch) < limit or offset >= (res.get("total") or 0):
                break
        return {**meta, "citations": citations}
