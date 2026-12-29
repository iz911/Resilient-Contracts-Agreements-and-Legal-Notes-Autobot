"""Email the responsible lawyer when Tool 3 flags a material change.

Modes (EMAIL_MODE):
    console -> render only (printed + returned); nothing is sent. Demo-safe.
    smtp    -> send via SMTP_* settings.
    resend  -> send via the Resend API.

Every alert carries the visible citation back to the triggering source — the
trust/adoption principle from the brief, enforced in the message body.
"""
from __future__ import annotations

import smtplib
from email.message import EmailMessage

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Clause, Match, Owner
from .tool2_judicial_watch import ruling_summary


def _resolve_owner(clause: Clause) -> Owner | None:
    if clause.owner:
        return clause.owner
    if clause.document and clause.document.owner:
        return clause.document.owner
    return None


def render_alert_email(match: Match) -> dict:
    s = get_settings()
    clause = match.clause
    change = match.change
    owner = _resolve_owner(clause)
    doc = clause.document
    label = match.label

    citation = ""
    if label:
        citation = " ".join(x for x in [label.instrument, label.provision, label.neutral_citation] if x).strip()

    severity = (match.severity or "").upper() or "REVIEW"
    subject = f"[Keystone] {severity}: regulatory change may affect \"{doc.title}\" (clause {clause.clause_ref})"
    review_link = f"{s.app_base_url.rstrip('/')}/?match={match.id}"

    verdict = "MATERIAL CHANGE" if match.material else ("UNCERTAIN — needs review" if match.material is None else "not material")

    lines = [
        f"Hi {owner.name if owner else 'team'},",
        "",
        f"Keystone detected a regulatory change that may affect a template you own.",
        "",
        f"  Template : {doc.title}",
        f"  Clause   : {clause.clause_ref} {('— ' + clause.heading) if clause.heading else ''}".rstrip(),
        f"  Relies on: {citation or '(label)'}",
        "",
        f"WHAT CHANGED",
        f"  {change.title}",
        f"  Source: {change.source} — {change.source_ref or 'n/a'}"
        + (f" ({change.published_date})" if change.published_date else ""),
        f"  {ruling_summary(change)}".rstrip(),
        "",
        f"ASSESSMENT ({match.verdict_method}): {verdict} [severity: {match.severity or 'n/a'}]",
        f"  {match.reasoning}",
    ]
    if match.changed_excerpt:
        lines += ["", "  Grounding — the exact changed wording:", f"    “{match.changed_excerpt}”"]
    if match.suggested_action:
        lines += ["", f"SUGGESTED ACTION", f"  {match.suggested_action}"]
    if match.proposed_redline:
        lines += ["", "PROPOSED REDLINE (not applied — for your approval)", f"  {match.proposed_redline}"]
    lines += [
        "",
        f"Review & approve/reject: {review_link}",
        "",
        "Nothing has been changed in your template. Keystone never auto-applies edits.",
        "— Keystone",
    ]
    body_text = "\n".join(lines)

    return {
        "to": owner.email if owner else "",
        "to_name": owner.name if owner else "",
        "from": s.email_from,
        "subject": subject,
        "body_text": body_text,
        "review_link": review_link,
    }


def send_alert(db: Session, match: Match) -> dict:
    s = get_settings()
    email = render_alert_email(match)
    result = {"mode": s.email_mode, **email, "sent": False, "error": ""}

    if not email["to"] and s.email_mode != "console":
        result["error"] = "No owner email on file for this clause."
        return result

    try:
        if s.email_mode == "console":
            print("\n" + "=" * 70 + "\n[EMAIL — console mode, not sent]\n" + "=" * 70)
            print(f"To: {email['to'] or '(no owner)'}\nSubject: {email['subject']}\n")
            print(email["body_text"])
            print("=" * 70 + "\n")
        elif s.email_mode == "smtp":
            msg = EmailMessage()
            msg["From"] = email["from"]
            msg["To"] = email["to"]
            msg["Subject"] = email["subject"]
            msg.set_content(email["body_text"])
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=s.request_timeout) as server:
                if s.smtp_starttls:
                    server.starttls()
                if s.smtp_user:
                    server.login(s.smtp_user, s.smtp_password)
                server.send_message(msg)
            result["sent"] = True
        elif s.email_mode == "resend":
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {s.resend_api_key}"},
                json={"from": email["from"], "to": [email["to"]],
                      "subject": email["subject"], "text": email["body_text"]},
                timeout=s.request_timeout,
            )
            resp.raise_for_status()
            result["sent"] = True
        else:
            result["error"] = f"Unknown EMAIL_MODE '{s.email_mode}'."
    except Exception as e:  # noqa: BLE001 — surface any send failure to the UI
        result["error"] = str(e)

    # Reflect that we notified (or attempted to) on the match.
    if match.status == "new":
        match.status = "emailed"
        db.commit()
    return result
