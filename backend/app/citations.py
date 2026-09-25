"""Deterministic citation extraction + normalization.

This is the always-available core (works with no LLM). It turns free text into
structured citations and, crucially, into a *stable normalized key* so that a
clause label and a gazette amendment referring to the same provision collide on
a simple string/JOIN match, regardless of surface variation:

    "Section 12(3) of the Companies Act 1967"  -> statute:companies-act:s12
    "s 12 of the Companies Act (Cap. 50)"      -> statute:companies-act:s12
    "[2020] SGCA 12"                            -> case:2020-sgca-12
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Words that end an instrument name, mapped to a citation_type.
_STATUTE_TYPES = {"act", "ordinance", "code"}
_SUBSID_TYPES = {"regulations", "rules", "order", "notification"}
_TYPE_WORDS = _STATUTE_TYPES | _SUBSID_TYPES
_TYPE_ALT = "|".join(sorted((w.capitalize() for w in _TYPE_WORDS), key=len, reverse=True))

# Connector words allowed inside an instrument name.
_NAME_TOKEN = r"(?:[A-Z][\w'\-]*|and|of|for|to|the|&|\d{4})"
_NAME = rf"(?:[A-Z][\w'\-]*|and|of|for|to|the|&)(?:\s+{_NAME_TOKEN})*\s+(?:{_TYPE_ALT})"

# "section 12(3) of the Companies Act 1967"  /  "ss 4 and 5 of the Employment Act"
_PROV = r"\d+[A-Z]?(?:\([0-9a-z]+\))*(?:\s*(?:,|and|to|–|-)\s*\d+[A-Z]?(?:\([0-9a-z]+\))*)*"
STATUTE_WITH_SECTION = re.compile(
    rf"(?:[Ss]ections?|[Ss]s|s|S)\.?\s*(?P<prov>{_PROV})\s+of\s+the\s+(?P<name>{_NAME})"
)

# "regulation 4 of the Personal Data Protection Regulations 2021"
SUBSID_WITH_PROV = re.compile(
    rf"(?:[Rr]egulations?|[Rr]eg|[Rr]ules?|[Rr]|[Pp]aragraphs?|[Pp]ara)\.?\s*(?P<prov>{_PROV})\s+of\s+the\s+(?P<name>{_NAME})"
)

# Standalone instrument mention, e.g. "...under the Employment Act 1968."
STANDALONE_INSTRUMENT = re.compile(rf"the\s+(?P<name>{_NAME})(?:\s+(?P<year>\d{{4}}))?")

# Neutral / report citations.
NEUTRAL_CITATION = re.compile(
    r"\[(?P<year>(?:19|20)\d{2})\]\s+(?P<vol>\d+\s+)?"
    r"(?P<court>SGCA\(I\)|SGCA|SGHC\(I\)|SGHC\(A\)|SGHCR|SGHCF|SGHC|SGDC|SGMC|SLR\(R\)|SLR|MLJ)\s+"
    r"(?P<num>\d+)"
)


# Well-known short names for Singapore Acts, so "s 48 of the PDPA" and "the PDPA" collide with labels on the
# Personal Data Protection Act. Only unambiguous abbreviations belong here (not "EA" or "CA"), matched
# case-sensitively.
_ACT_ABBREVIATIONS = {
    "PDPA": "Personal Data Protection Act 2012",
    "UCTA": "Unfair Contract Terms Act 1977",
    "SOGA": "Sale of Goods Act 1979",
    "GST Act": "Goods and Services Tax Act 1993",
    "CPF Act": "Central Provident Fund Act 1953",
}
_ABBR = "|".join(re.escape(a) for a in _ACT_ABBREVIATIONS)
ABBREVIATED_ACT = re.compile(rf"\b(?P<abbr>{_ABBR})\b")
ABBREVIATED_WITH_SECTION = re.compile(
    rf"(?:[Ss]ections?|[Ss]s|s|S)\.?\s*(?P<prov>{_PROV})\s+of\s+(?:the\s+)?(?P<abbr>{_ABBR})\b"
)


@dataclass
class Citation:
    citation_type: str          # statute | subsidiary_legislation | case
    instrument: str             # Act / Rules name, or case name / citation
    provision: str = ""         # "s 12(3)", "reg 4"
    neutral_citation: str = ""
    catchwords: list = field(default_factory=list)

    @property
    def normalized_key(self) -> str:
        return make_key(self.citation_type, self.instrument, self.provision, self.neutral_citation)


def slugify_instrument(name: str) -> str:
    name = re.sub(r"\(Cap\.?\s*\d+[A-Z]?\)", " ", name, flags=re.I)
    name = re.sub(r"\b(19|20)\d{2}\b", " ", name)
    tokens = re.findall(r"[A-Za-z]+", name.lower())
    drop = {"the", "of", "and", "for", "to", "a", "an"}
    tokens = [t for t in tokens if t not in drop]
    return "-".join(tokens)


def _core_provision(prov: str) -> str:
    """First section number (ignore subsection) for a coarse stage-1 key."""
    m = re.search(r"\d+[A-Z]?", prov or "")
    return m.group(0) if m else ""


def _normalize_neutral(citation: str) -> str:
    m = NEUTRAL_CITATION.search(citation)
    if not m:
        return re.sub(r"[^a-z0-9]+", "-", citation.lower()).strip("-")
    year = m.group("year")
    vol = (m.group("vol") or "").strip()
    court = m.group("court").lower().replace("(", "").replace(")", "")
    num = m.group("num")
    parts = [year] + ([vol] if vol else []) + [court, num]
    return "-".join(parts)


def make_key(citation_type: str, instrument: str, provision: str = "", neutral_citation: str = "") -> str:
    if citation_type == "case":
        basis = neutral_citation or instrument
        return "case:" + _normalize_neutral(basis)
    slug = slugify_instrument(instrument)
    core = _core_provision(provision)
    kind = "statute" if citation_type == "statute" else "reg"
    return f"{kind}:{slug}" + (f":s{core}" if core else "")


def act_level_key(normalized_key: str) -> str:
    """Drop the section, for coarse/fuzzy matching (same Act, different section)."""
    return normalized_key.rsplit(":s", 1)[0] if ":s" in normalized_key else normalized_key


def _type_for(name: str) -> str:
    last = re.findall(r"[A-Za-z]+", name.lower())
    last_word = last[-1] if last else ""
    return "statute" if last_word in _STATUTE_TYPES else "subsidiary_legislation"


def extract_citations(text: str) -> list[Citation]:
    """Regex-extract citations from free text. Deduped by normalized key."""
    found: dict[str, Citation] = {}

    def add(c: Citation):
        key = c.normalized_key
        if key and key not in found:
            found[key] = c

    for m in STATUTE_WITH_SECTION.finditer(text):
        name = m.group("name").strip()
        add(Citation(_type_for(name), name, provision=f"s {m.group('prov').strip()}"))

    for m in ABBREVIATED_WITH_SECTION.finditer(text):
        name = _ACT_ABBREVIATIONS[m.group("abbr")]
        add(Citation(_type_for(name), name, provision=f"s {m.group('prov').strip()}"))

    for m in SUBSID_WITH_PROV.finditer(text):
        name = m.group("name").strip()
        add(Citation("subsidiary_legislation", name, provision=m.group("prov").strip()))

    for m in NEUTRAL_CITATION.finditer(text):
        cite = m.group(0).strip()
        add(Citation("case", cite, neutral_citation=cite))

    # Standalone act mentions -> act-level labels (only if not already captured).
    for m in STANDALONE_INSTRUMENT.finditer(text):
        name = m.group("name").strip()
        c = Citation(_type_for(name), name)
        if act_level_key(c.normalized_key) not in {act_level_key(k) for k in found}:
            add(c)

    # Abbreviated Act mentions ("the PDPA") -> act-level labels, likewise.
    for m in ABBREVIATED_ACT.finditer(text):
        c = Citation("statute", _ACT_ABBREVIATIONS[m.group("abbr")])
        if act_level_key(c.normalized_key) not in {act_level_key(k) for k in found}:
            add(c)

    return list(found.values())


# --- lightweight catchword / topic extraction (fuzzy-match aid, no LLM) ---
_STOPWORDS = set(
    """the a an and or of to in on for with by is are be shall will may must not no any
    such this that these those as at from any each other under pursuant accordance which
    party parties agreement clause section act hereby herein thereof between into it its
    person persons including include includes provided provide provides means""".split()
)
_LEGAL_TERMS = {
    "liability", "indemnity", "termination", "notice", "confidentiality", "confidential",
    "nda", "annex", "schedule", "non-disclosure", "disclosure", "trade", "secret", "secrets",
    "information", "recipient", "disclosing", "receiving", "disclosed", "commercial",
    "enforceability", "enforceable", "data", "privacy", "tax", "gst", "employment", "penalty",
    "consent", "breach", "retirement", "cpf", "personal", "protection", "warranty", "limitation",
    "damages", "notification", "compliance", "salary", "wages", "dismissal", "director", "shares",
    "injunction", "intellectual", "proprietary",
}


def extract_catchwords(text: str, limit: int = 16) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z\-]+", text.lower())
    freq: dict[str, int] = {}
    for w in words:
        if w in _STOPWORDS:
            continue
        if len(w) < 4 and w not in _LEGAL_TERMS:
            continue
        boost = 3 if w in _LEGAL_TERMS else 1
        freq[w] = freq.get(w, 0) + boost
    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return [w for w, _ in ranked[:limit]]


# Words that differ only in form ("confidential", "confidentiality") count as one topic, matched by stem, so a
# ruling about "confidentiality" reaches a clause about "Confidential Information".
_TERM_STEMS = {
    "confidentiality": "confidential", "confidential": "confidential",
    "disclosure": "disclos", "disclosing": "disclos", "disclosed": "disclos",
    "nda": "nda", "non-disclosure": "nda",
    "secret": "secret", "secrets": "secret",
    "enforceability": "enforc", "enforceable": "enforc",
    "protection": "protect",
}
_STEM_PATTERNS = {"nda": re.compile(r"\b(?:nda|non-disclosure)\b")}


def legal_topic(word: str) -> str:
    """The topic a legal term belongs to (the word itself unless it has a stem)."""
    return _TERM_STEMS.get(word, word)


def topic_pattern(topic: str) -> re.Pattern:
    """Matches any form of a topic in lower-cased text."""
    if topic in _STEM_PATTERNS:
        return _STEM_PATTERNS[topic]
    if topic in _TERM_STEMS.values():
        return re.compile(rf"\b{re.escape(topic)}\w*")
    return re.compile(rf"\b{re.escape(topic)}\b")


# "confidentiality clauses", "non-disclosure agreements", "clauses relating to confidentiality": a change about a
# kind of clause.
_CLAUSE_WORDS = r"(?:clauses?|provisions?|obligations?|undertakings?|covenants?|agreements?)"
_CLAUSE_TYPE_RES = (
    re.compile(rf"\b(?P<term>[a-z][a-z\-]+)\s+{_CLAUSE_WORDS}\b"),
    re.compile(rf"\b{_CLAUSE_WORDS}\s+(?:on|of|as\s+to|relating\s+to|concerning|regarding|about)\s+(?P<term>[a-z][a-z\-]+)\b"),
)


def clause_type_topics(text: str) -> set[str]:
    """The legal topics a change names as a kind of clause, e.g. {"confidential"} for "confidentiality clauses"."""
    lowered = (text or "").lower()
    return {
        legal_topic(m.group("term"))
        for pattern in _CLAUSE_TYPE_RES
        for m in pattern.finditer(lowered)
        if m.group("term") in _LEGAL_TERMS
    }
