"""SQLAlchemy ORM models — the relational core that makes Tool 3's matching
a simple, fast join.

Shape:
    owners        (lawyers responsible for templates -> email routing)
    documents     (a template / contract / playbook)
      clauses     (one row per clause; the LEFT column of the UI)
        labels    (the contingent law a clause relies on; the RIGHT column)
    regulatory_changes  (Tool 2 output: a gazetted/scraped/pasted change)
    matches       (Tool 3 output: clause x change, with materiality verdict)
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Owner(Base):
    __tablename__ = "owners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320))
    role: Mapped[str] = mapped_column(String(120), default="")

    documents: Mapped[list["Document"]] = relationship(back_populates="owner")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    doc_type: Mapped[str] = mapped_column(String(60), default="template")  # template|contract|playbook
    jurisdiction: Mapped[str] = mapped_column(String(60), default="Singapore")
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("owners.id"), nullable=True)
    source_path: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    owner: Mapped[Owner | None] = relationship(back_populates="documents")
    clauses: Mapped[list["Clause"]] = relationship(
        back_populates="document", cascade="all, delete-orphan", order_by="Clause.order_index"
    )


class Clause(Base):
    __tablename__ = "clauses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"))
    clause_ref: Mapped[str] = mapped_column(String(40), default="")   # e.g. "3.2"
    heading: Mapped[str] = mapped_column(String(300), default="")
    text: Mapped[str] = mapped_column(Text)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    # Owner override; if null, inherits the document owner.
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("owners.id"), nullable=True)

    document: Mapped[Document] = relationship(back_populates="clauses")
    owner: Mapped[Owner | None] = relationship()
    labels: Mapped[list["Label"]] = relationship(
        back_populates="clause", cascade="all, delete-orphan"
    )


class Label(Base):
    """The contingent piece of law a clause relies on.

    This is deliberately richer than a citation string:
      - `normalized_key` is the deterministic join key Tool 3 stage-1 matches on.
      - `reliance_note` captures WHY/HOW the clause depends on the law -> this is
        what the Tool 3 stage-2 LLM compares an amendment against.
      - `baseline_text` snapshots the provision as it stood when labeled, so we can
        detect *material drift*, not merely that a provision was touched.
    """

    __tablename__ = "labels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("clauses.id"))

    citation_type: Mapped[str] = mapped_column(String(40))  # statute|subsidiary_legislation|case
    instrument: Mapped[str] = mapped_column(String(300))     # Act / Rules / case name
    provision: Mapped[str] = mapped_column(String(120), default="")  # "s 12(3)" / "reg 4"
    neutral_citation: Mapped[str] = mapped_column(String(120), default="")  # cases
    normalized_key: Mapped[str] = mapped_column(String(200), index=True)

    reliance_note: Mapped[str] = mapped_column(Text, default="")
    baseline_text: Mapped[str] = mapped_column(Text, default="")
    baseline_date: Mapped[str] = mapped_column(String(40), default="")
    catchwords: Mapped[list] = mapped_column(JSON, default=list)

    method: Mapped[str] = mapped_column(String(20), default="manual")  # manual|llm|regex
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=True)  # human-in-the-loop gate
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    clause: Mapped[Clause] = relationship(back_populates="labels")


class RegulatoryChange(Base):
    """Tool 2 output: a normalized representation of a change in the law."""

    __tablename__ = "regulatory_changes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(40))  # fixture|paste|gazette|url
    source_ref: Mapped[str] = mapped_column(String(500), default="")  # gazette no / URL / fixture id
    title: Mapped[str] = mapped_column(String(400), default="")
    published_date: Mapped[str] = mapped_column(String(40), default="")

    # Structured "what changed" (mirrors Label so stage-1 matching is a join).
    affected_type: Mapped[str] = mapped_column(String(40), default="")
    affected_instrument: Mapped[str] = mapped_column(String(300), default="")
    affected_provision: Mapped[str] = mapped_column(String(120), default="")
    normalized_keys: Mapped[list] = mapped_column(JSON, default=list)  # may touch several
    catchwords: Mapped[list] = mapped_column(JSON, default=list)

    summary: Mapped[str] = mapped_column(Text, default="")
    full_text: Mapped[str] = mapped_column(Text, default="")   # the fuller/robust text (stage 2)
    raw_text: Mapped[str] = mapped_column(Text, default="")    # original ingested text
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    matches: Mapped[list["Match"]] = relationship(
        back_populates="change", cascade="all, delete-orphan"
    )


class Match(Base):
    """Tool 3 output: a clause potentially affected by a change, with verdict."""

    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clause_id: Mapped[int] = mapped_column(ForeignKey("clauses.id"))
    label_id: Mapped[int | None] = mapped_column(ForeignKey("labels.id"), nullable=True)
    change_id: Mapped[int] = mapped_column(ForeignKey("regulatory_changes.id"))

    stage1_match_type: Mapped[str] = mapped_column(String(30))  # exact_citation|fuzzy_topic
    stage1_key: Mapped[str] = mapped_column(String(200), default="")

    stage2_ran: Mapped[bool] = mapped_column(Boolean, default=False)
    material: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    severity: Mapped[str] = mapped_column(String(20), default="")  # high|medium|low|none
    reasoning: Mapped[str] = mapped_column(Text, default="")
    changed_excerpt: Mapped[str] = mapped_column(Text, default="")  # cited changed text (grounding)
    suggested_action: Mapped[str] = mapped_column(Text, default="")
    proposed_redline: Mapped[str] = mapped_column(Text, default="")

    verdict_method: Mapped[str] = mapped_column(String(20), default="")  # llm|diff
    status: Mapped[str] = mapped_column(String(20), default="new")  # new|emailed|acknowledged|dismissed|applied
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    clause: Mapped[Clause] = relationship()
    label: Mapped[Label | None] = relationship()
    change: Mapped[RegulatoryChange] = relationship(back_populates="matches")


class GraphEdge(Base):
    """Knowledge Graph dependency edge between legal provisions/concepts.
    
    Captures intra-statutory and inter-statutory relationships, e.g.:
      source: "statute:employment-act:s35"
      target: "statute:employment-act:s2"
      relation: "DEPENDS_ON_DEFINITION"
      description: "Relies on definition of employee/non-workman"
    
    Supports:
      - Manual annotation by lawyers (priority)
      - LLM-assisted suggestions (unconfirmed until accepted)
    """

    __tablename__ = "graph_edges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_key: Mapped[str] = mapped_column(String(200), index=True)
    target_key: Mapped[str] = mapped_column(String(200), index=True)
    relation: Mapped[str] = mapped_column(String(50), default="DEPENDS_ON_DEFINITION")
    description: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String(40), default="manual")  # manual | llm
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

