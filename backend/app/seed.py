"""Seed a small, synthetic Singapore demo corpus.

All material here is synthetic/public-knowledge and for demonstration only — it
is NOT legal advice and figures are illustrative. Labels carry a `baseline_text`
so Tool 3's materiality check works even with no LLM configured.

In these demo templates each `baseline_text` is a short summary of the provision
written for the demo, not its verbatim wording. For a real template, record the
provision's actual text as it stood when the clause was anchored.
"""
from __future__ import annotations

from sqlalchemy import func

from .citations import make_key
from .db import SessionLocal, init_db
from .models import Clause, Document, Label, Owner


def _label(**kw) -> Label:
    kw["normalized_key"] = make_key(
        kw["citation_type"], kw["instrument"], kw.get("provision", ""), kw.get("neutral_citation", "")
    )
    kw.setdefault("method", "manual")
    kw.setdefault("confidence", 1.0)
    kw.setdefault("confirmed", True)
    return Label(**kw)


def seed(db) -> None:
    priya = Owner(name="Priya Menon", email="priya.menon@example.com", role="Employment & HR")
    daniel = Owner(name="Daniel Lim", email="daniel.lim@example.com", role="Commercial Contracts")
    wei = Owner(name="Wei Chen", email="wei.chen@example.com", role="Corporate / M&A")
    db.add_all([priya, daniel, wei])
    db.flush()

    # ---------------- Doc 1: Employment Agreement (Priya) ------------------- #
    d1 = Document(title="Employment Agreement (Standard Template)", doc_type="template", owner_id=priya.id)
    db.add(d1); db.flush()
    db.add_all([
        Clause(document_id=d1.id, clause_ref="3.1", heading="Remuneration & Part IV coverage",
               order_index=1,
               text=("The Employee's gross monthly salary is stated in Schedule 1. Where the Employee "
                     "is an employee within the meaning of Part IV of the Employment Act 1968 (a "
                     "non-workman earning a basic monthly salary of not more than $2,600), the Part IV "
                     "provisions on hours of work, overtime and rest days shall apply."),
               labels=[_label(citation_type="statute", instrument="Employment Act 1968", provision="s 35",
                              reliance_note=("Applies Part IV protections only to employees under the statutory "
                                             "salary threshold; the $2,600 figure tracks Part IV coverage."),
                              baseline_text=("Part IV of the Employment Act applies to a workman earning a basic "
                                             "monthly salary not exceeding $4,500, and to an employee (other than a "
                                             "workman) earning a basic monthly salary not exceeding $2,600."),
                              baseline_date="2019-04-01",
                              catchwords=["employment", "salary", "part iv", "overtime", "threshold"])]),
        Clause(document_id=d1.id, clause_ref="8.2", heading="Termination Notice", order_index=2,
               text=("Either party may terminate this Agreement by giving the minimum notice prescribed "
                     "under section 10 of the Employment Act 1968, or such longer notice as stated in "
                     "Schedule 1."),
               labels=[_label(citation_type="statute", instrument="Employment Act 1968", provision="s 10",
                              reliance_note="Notice periods default to the statutory minimums in s 10.",
                              baseline_text=("The notice period ranges from one day to four weeks depending on the "
                                             "employee's length of service."),
                              catchwords=["notice", "termination", "employment"])]),
        Clause(document_id=d1.id, clause_ref="12.0", heading="Retirement & Re-employment", order_index=3,
               text=("The Employee is entitled to continue in employment up to the prescribed minimum "
                     "retirement age, and to be offered re-employment thereafter up to the prescribed "
                     "maximum age, in accordance with the Retirement and Re-employment Act 1993."),
               labels=[_label(citation_type="statute", instrument="Retirement and Re-employment Act 1993",
                              provision="s 4",
                              reliance_note=("Promises continued employment to the statutory minimum retirement "
                                             "age (63) and re-employment to the statutory maximum (68)."),
                              baseline_text=("The minimum retirement age is 63 years, and employers must offer "
                                             "re-employment to eligible employees up to the age of 68 years."),
                              catchwords=["retirement", "re-employment", "age"])]),
        Clause(document_id=d1.id, clause_ref="15.4", heading="Personal Data", order_index=4,
               text=("The Employee consents to the collection, use and disclosure of personal data for "
                     "employment purposes in accordance with the Personal Data Protection Act 2012."),
               labels=[_label(citation_type="statute", instrument="Personal Data Protection Act 2012",
                              provision="s 13",
                              reliance_note="Relies on the consent basis for processing employee data.",
                              baseline_text=("An organisation must obtain consent for the collection, use or "
                                             "disclosure of personal data, subject to exceptions."),
                              catchwords=["personal", "data", "privacy", "consent"])]),
    ])

    # ---------------- Doc 2: Master Services Agreement (Daniel) ------------- #
    d2 = Document(title="Master Services Agreement (Commercial)", doc_type="template", owner_id=daniel.id)
    db.add(d2); db.flush()
    db.add_all([
        Clause(document_id=d2.id, clause_ref="5.3", heading="Fees & GST", order_index=1,
               text=("All fees are exclusive of Goods and Services Tax. The Client shall pay, in addition "
                     "to the fees, Goods and Services Tax at the prevailing rate of 8% chargeable under "
                     "the Goods and Services Tax Act."),
               labels=[_label(citation_type="statute", instrument="Goods and Services Tax Act",
                              reliance_note="Clause hard-codes the prevailing GST rate of 8%.",
                              baseline_text="The prevailing rate of goods and services tax is 8%.",
                              baseline_date="2023-01-01",
                              catchwords=["gst", "tax", "fees", "rate"])]),
        Clause(document_id=d2.id, clause_ref="11.1", heading="Limitation of Liability", order_index=2,
               text=("Nothing excludes liability for death or personal injury caused by negligence. "
                     "Subject thereto, and to the extent permitted by the Unfair Contract Terms Act 1977, "
                     "the Supplier's aggregate liability shall not exceed the fees paid in the 12 months "
                     "preceding the claim."),
               labels=[_label(citation_type="statute", instrument="Unfair Contract Terms Act 1977",
                              provision="s 2",
                              reliance_note="Liability cap drafted to be enforceable under the UCTA reasonableness regime.",
                              baseline_text=("Liability for death or personal injury from negligence cannot be "
                                             "excluded; other losses may be limited if the term is reasonable."),
                              catchwords=["liability", "limitation", "damages", "unfair"])]),
        Clause(document_id=d2.id, clause_ref="13.0", heading="Data Protection", order_index=3,
               text=("Each party shall comply with the Personal Data Protection Act 2012, including the "
                     "protection obligation in section 24. Breach may attract a financial penalty of up "
                     "to $1 million under the Personal Data Protection Act 2012."),
               labels=[
                   _label(citation_type="statute", instrument="Personal Data Protection Act 2012", provision="s 24",
                          reliance_note="Relies on the protection obligation (reasonable security arrangements).",
                          baseline_text="An organisation must protect personal data by making reasonable security arrangements.",
                          catchwords=["personal", "data", "privacy", "protection", "security"]),
                   _label(citation_type="statute", instrument="Personal Data Protection Act 2012", provision="s 48",
                          reliance_note="States the maximum financial penalty for breach as $1 million.",
                          baseline_text="The maximum financial penalty that may be imposed is $1 million.",
                          catchwords=["personal", "data", "penalty", "privacy"]),
               ]),
        Clause(document_id=d2.id, clause_ref="14.2", heading="Supply of Goods", order_index=4,
               text=("Where goods are supplied, the implied terms as to title and quality under the Sale "
                     "of Goods Act 1979 shall apply."),
               labels=[_label(citation_type="statute", instrument="Sale of Goods Act 1979", provision="s 14",
                              reliance_note="Relies on implied terms as to satisfactory quality and fitness.",
                              baseline_text="Implied terms as to satisfactory quality and fitness for purpose apply.",
                              catchwords=["goods", "quality", "supply"])]),
    ])

    # ---------------- Doc 3: Share Subscription Agreement (Wei) ------------- #
    d3 = Document(title="Share Subscription Agreement (Corporate)", doc_type="template", owner_id=wei.id)
    db.add(d3); db.flush()
    db.add_all([
        Clause(document_id=d3.id, clause_ref="2.1", heading="Issue of Shares", order_index=1,
               text=("The Company shall issue and allot the Subscription Shares in accordance with section "
                     "161 of the Companies Act 1967 and its constitution."),
               labels=[_label(citation_type="statute", instrument="Companies Act 1967", provision="s 161",
                              reliance_note="Share issuance requires the s 161 general-meeting authority.",
                              baseline_text=("Directors must not exercise any power to issue shares without prior "
                                             "approval of the company in general meeting."),
                              catchwords=["shares", "issue", "company", "directors"])]),
        Clause(document_id=d3.id, clause_ref="4.5", heading="Financial Assistance", order_index=2,
               text=("The Company shall not provide financial assistance for the acquisition of its own "
                     "shares except as permitted under section 76 of the Companies Act 1967."),
               labels=[_label(citation_type="statute", instrument="Companies Act 1967", provision="s 76",
                              reliance_note="Relies on the s 76 financial-assistance prohibition and its exceptions.",
                              baseline_text="A company may give financial assistance only within the s 76 exceptions.",
                              catchwords=["financial", "assistance", "shares"])]),
        Clause(document_id=d3.id, clause_ref="7.3", heading="Liquidated Damages", order_index=3,
               text=("Any sum payable under clause 7.2 is a genuine pre-estimate of loss and not a penalty, "
                     "consistent with the principles in Denka Advantech Pte Ltd v Seraya Energy Pte Ltd "
                     "[2020] SGCA 119."),
               labels=[_label(citation_type="case",
                              instrument="Denka Advantech Pte Ltd v Seraya Energy Pte Ltd",
                              neutral_citation="[2020] SGCA 119",
                              reliance_note="LD clause drafted to satisfy the penalty doctrine restated in Denka Advantech.",
                              # Denka kept the Dunlop "genuine pre-estimate" test and declined to adopt the UK's
                              # "legitimate interest" test (Cavendish v Makdessi), so the summary states Dunlop.
                              baseline_text=("A sum payable on breach is an unenforceable penalty unless it is a genuine "
                                             "pre-estimate of the loss likely to be caused by the breach."),
                              catchwords=["damages", "penalty", "liquidated"])]),
    ])

    db.commit()


def seed_if_empty() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(func.count(Document.id)).scalar() == 0:
            seed(db)
    finally:
        db.close()


def reset_and_seed() -> None:
    """Drop all rows and reseed (for `python -m app.seed`)."""
    from .db import Base, engine

    init_db()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed(db)
        print("Seeded demo corpus.")
    finally:
        db.close()


if __name__ == "__main__":
    reset_and_seed()
