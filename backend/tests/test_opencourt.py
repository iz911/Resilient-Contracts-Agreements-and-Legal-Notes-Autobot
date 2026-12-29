"""OpenCourt backend, tested against a fake server. Every citation here is fictional."""
import json

import httpx
import pytest

from app import citator as citator_pkg
from app.citator import get_citator
from app.citator.base import Treatment
from app.citator.opencourt_citator import OpenCourtCitator
from app.config import get_settings
from app.db import SessionLocal
from app.graph import build_graph, find_ripple_effects
from app.models import Clause, Document, GraphEdge, Label
from app.opencourt_client import DEFAULT_OPENCOURT_MCP_URL, OpenCourtClient, OpenCourtError, validate_mcp_url
from app.seed import reset_and_seed
from app.sources.base import RawChange
from app.tools.tool2_judicial_watch import CITED_BY_HEADING, ingest_judgment
from app.tools.tool3_comparator import scan_change

RELIED_ON = "[2098] SGCA 901"
OTHER = "[2098] SGCA 902"
CITING = "[2099] SGHC 999"


def passage(citing=CITING, para="12", context="The court considered the earlier decision.", **extra):
    return {"from_document_id": f"sg:{citing}", "neutral_citation": citing, "para": para, "raw": "x",
            "context": context, "decision_date": "2099-01-02", "canonical_url": "https://example.com/j", **extra}


class FakeServer:
    """Answers get_case_citations from a list of passages, the way the MCP server does."""

    def __init__(self, passages=(), sse=False, respond=None):
        self.passages, self.sse, self.respond, self.requests = list(passages), sse, respond, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.respond:
            return self.respond(request)
        rpc = json.loads(request.content)
        args = rpc["params"]["arguments"]
        page = self.passages[args["offset"]:args["offset"] + args["limit"]]
        data = {"status": "ok", "total": len(self.passages), "citations": page}
        body = json.dumps({"jsonrpc": "2.0", "id": rpc["id"],
                           "result": {"content": [{"type": "text", "text": json.dumps(data)}]}})
        return httpx.Response(200, text=f"event: message\ndata: {body}\n\n" if self.sse else body)

    def client(self) -> OpenCourtClient:
        return OpenCourtClient("test-key", transport=httpx.MockTransport(self))


@pytest.fixture
def use_server(monkeypatch):
    """Make a fake server the citator for the whole app."""
    def install(server: FakeServer) -> OpenCourtCitator:
        citator = OpenCourtCitator(server.client())
        for module in ("app.graph.builder", "app.tools.tool2_judicial_watch"):
            monkeypatch.setattr(f"{module}.get_citator", lambda: citator)
        return citator
    return install


# --- choosing the backend ---

def test_opencourt_is_the_default_once_a_key_is_set(monkeypatch):
    settings = get_settings()
    assert settings.citator_provider == "opencourt"
    assert settings.opencourt_mcp_url == DEFAULT_OPENCOURT_MCP_URL
    assert get_citator().name == "mock"  # no key: offline

    monkeypatch.setattr(settings, "opencourt_api_key", "<your-opencourt-api-key>")
    assert get_citator().name == "mock"  # placeholder left in .env: still offline

    monkeypatch.setattr(settings, "opencourt_api_key", "test-key")
    citator = get_citator()
    assert citator.name == "opencourt"
    assert get_citator() is citator  # reused, so its cache survives between requests

    monkeypatch.setattr(settings, "opencourt_mcp_url", "http://opencourt.isaaclu.com/mcp")
    assert get_citator().name == "mock"  # never send the key over plain http
    citator_pkg._opencourt_citator.cache_clear()


def test_status_reports_the_citator_in_use(monkeypatch):
    from app.db import init_db
    from app.main import status
    init_db()
    s = status()
    assert s["citator"] == {"provider": "mock", "error": None}
    assert s["data_sovereignty"] == {"external_calls": False, "local_only": True}
    monkeypatch.setattr(get_settings(), "opencourt_api_key", "test-key")
    s = status()
    assert s["citator"]["provider"] == "opencourt"
    assert s["data_sovereignty"] == {"external_calls": True, "local_only": False}
    citator_pkg._opencourt_citator.cache_clear()


# --- client ---

@pytest.mark.parametrize("url", ["http://opencourt.isaaclu.com/mcp", "https://localhost:8000/mcp",
                                 "https://127.0.0.1/mcp", "https://10.0.0.5/mcp", "ftp://example.com"])
def test_the_key_only_goes_to_public_https_addresses(url):
    with pytest.raises(ValueError):
        validate_mcp_url(url)


def test_url_defaults_and_gains_the_mcp_path():
    assert validate_mcp_url("") == DEFAULT_OPENCOURT_MCP_URL
    assert validate_mcp_url("https://opencourt.isaaclu.com/") == DEFAULT_OPENCOURT_MCP_URL


@pytest.mark.parametrize("sse", [False, True])
def test_client_reads_both_reply_formats_and_pages(sse):
    server = FakeServer([passage(citing=f"[2099] SGHC {n}") for n in range(1, 71)] + [passage(citing="[2099] SGHC 70")],
                        sse=sse)
    found = server.client().fetch_all_inbound_citations(RELIED_ON)
    assert len(found["citations"]) == 70 and found["total"] == 71  # the repeated passage is dropped
    assert len(server.requests) == 2
    assert server.requests[0].headers["Authorization"] == "Bearer test-key"


@pytest.mark.parametrize("response", [
    httpx.Response(401), httpx.Response(500), httpx.Response(200, text="<html>"),
    httpx.Response(200, json={"error": {"message": "bad"}}),
    httpx.Response(200, json={"result": {"isError": True, "content": [{"type": "text", "text": "turned off"}]}}),
    httpx.Response(200, json={"result": {"content": [{"type": "text", "text": "not json"}]}}),
])
def test_failures_become_one_error_type_without_the_key(response):
    with pytest.raises(OpenCourtError) as e:
        FakeServer(respond=lambda _r: response).client().resolve_case(RELIED_ON)
    assert "test-key" not in str(e.value)


# --- citator ---

def test_a_citing_case_is_never_given_a_treatment():
    """OpenCourt shows that a case was cited, not how. Words like 'overruled' in the passage don't change that."""
    citator = OpenCourtCitator(FakeServer([
        passage(para="12", context="It was argued that the decision\nshould be overruled. We disagree."),
        passage(para="15"),
    ]).client())
    [t] = citator.get_treatments(RELIED_ON)
    assert t.treatment is Treatment.REFERRED
    assert (t.citing_case, t.cited_case, t.paragraph) == (CITING, RELIED_ON, "12, 15")
    assert t.summary == "It was argued that the decision should be overruled. We disagree."
    assert citator.is_good_law(RELIED_ON) is None


@pytest.mark.parametrize("context, shown", [
    ("urces Pte Ltd at [31]\nand [84]; see", "…urces Pte Ltd at [31] and [84]; see…"),
    ("The court agreed.", "The court agreed."),
    ("", ""),
])
def test_passages_cut_short_are_marked(context, shown):
    [t] = OpenCourtCitator(FakeServer([passage(context=context)]).client()).get_treatments(RELIED_ON)
    assert t.summary == shown


def test_appellate_judgments_are_listed_first(use_server):
    newest_first = ["[2099] SGSCT 5", "[2099] SGHC 4", "[2098] SGHC(A) 3", "[2097] SGCA 2", "[2096] SGCA 1"]
    use_server(FakeServer([passage(citing=c) for c in newest_first]))
    with SessionLocal() as db:
        reset_and_seed()
        summary = ingest_judgment(db, RawChange(source="judgment", raw_text=f"Applying {RELIED_ON}.")).summary
    listed = [line.split(" cites ")[0].lstrip("• ") for line in summary.splitlines() if " cites " in line]
    assert listed == ["[2098] SGHC(A) 3", "[2097] SGCA 2", "[2096] SGCA 1"]


def test_results_are_cached_and_failures_pause_lookups():
    server = FakeServer([passage()])
    citator = OpenCourtCitator(server.client())
    assert citator.get_treatments(RELIED_ON) == citator.get_treatments(RELIED_ON)
    assert len(server.requests) == 1

    def refuse(request):
        raise httpx.ConnectError("down", request=request)
    server.respond = refuse
    assert citator.get_treatments(OTHER) == [] and "could not be reached" in citator.last_error
    assert citator.get_treatments("[2098] SGCA 903") == []
    assert len(server.requests) == 2  # the second lookup didn't wait on a dead server
    assert citator.get_treatments(RELIED_ON)  # known answers still served


# --- effect on scans ---

def _case_label(citation):
    return Label(citation_type="case", instrument=citation, neutral_citation=citation, confirmed=True,
                 normalized_key="case:" + citation.replace("[", "").replace("]", "").replace(" ", "-").lower())


def _two_clauses(db):
    reset_and_seed()
    doc = Document(title="Example Deed", doc_type="template")
    db.add(doc)
    db.flush()
    clauses = [Clause(document_id=doc.id, clause_ref=str(i), heading="Boilerplate", text="Example.", labels=[_case_label(c)])
               for i, c in enumerate([RELIED_ON, OTHER], 1)]
    db.add_all(clauses)
    db.commit()
    return [c.id for c in clauses]


def test_cases_cited_by_the_same_judgment_do_not_ripple_into_each_other(use_server):
    use_server(FakeServer([passage()]))  # CITING cites every case asked about
    with SessionLocal() as db:
        _, other_clause = _two_clauses(db)
        graph = build_graph(db).G
        assert graph.has_edge("case:2099-sghc-999", "case:2098-sgca-901")  # shown in the graph, under the usual key
        assert other_clause not in {e.clause_id for e in find_ripple_effects(["case:2098-sgca-901"])}


def test_a_link_recorded_by_a_lawyer_is_kept_and_still_ripples(use_server):
    use_server(FakeServer([passage()]))
    with SessionLocal() as db:
        first_clause, _ = _two_clauses(db)
        db.add(GraphEdge(source_key="case:2099-sghc-999", target_key="case:2098-sgca-901",
                         relation="DISTINGUISHED_BY", confirmed=True))
        db.commit()
        graph = build_graph(db).G
        assert graph.edges["case:2099-sghc-999", "case:2098-sgca-901"]["rel"] == "DISTINGUISHED_BY"
        assert first_clause in {e.clause_id for e in find_ripple_effects(["case:2099-sghc-999"])}


def test_alerts_never_quote_another_judgment_as_the_ruling(use_server):
    server = FakeServer([passage(citing=f"[2099] SGHC {n}", context="Words from another judgment.") for n in range(1, 9)])
    use_server(server)
    ruling = f"The court applied {RELIED_ON} to the facts."
    with SessionLocal() as db:
        first_clause, _ = _two_clauses(db)
        change = ingest_judgment(db, RawChange(source="judgment", title="Example v Sample", raw_text=ruling))
        assert CITED_BY_HEADING in change.summary and "Words from another judgment." in change.summary
        assert change.summary.count(f"cites {RELIED_ON}") == 3
        assert "REFERRED" not in change.summary
        match = next(m for m in scan_change(db, change, engine="deterministic") if m.clause_id == first_clause)
        assert match.changed_excerpt == ruling
    # Only citations leave the machine: never the ruling or clause text.
    assert all("applied" not in r.content.decode() for r in server.requests)
