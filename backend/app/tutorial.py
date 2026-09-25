"""Tutorial / Sandbox mode coordinator.

When app_mode == 'tutorial', the seed data is loaded and the UI renders
guided step-by-step instructions. When app_mode == 'workspace', the seed
data is NOT loaded and the user works with their own uploaded documents.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TutorialStep:
    id: str                    # e.g. "inspect_clauses"
    title: str                 # "Step 1: Inspect Precedent Clauses"
    instruction: str           # Markdown body shown in the UI
    target_component: str      # Which UI component to highlight
    required_action: str       # e.g. "select_document_2"
    completed: bool = False


# The canonical tutorial walkthrough — matches the existing 5 fixtures
TUTORIAL_STEPS: list[TutorialStep] = [
    TutorialStep(
        id="inspect_clauses",
        title="Step 1: Inspect Precedent Clauses",
        instruction=(
            "Open the **Master Services Agreement** in the Document Library (left pane). "
            "Notice that **Clause 5.3 (Fees & GST)** is anchored to the *Goods and Services Tax Act*, "
            "recording that it relies on the prior 8% rate with a [Verified] checkmark."
        ),
        target_component="DocumentLibrary",
        required_action="select_document_2",
    ),
    TutorialStep(
        id="scan_gst",
        title="Step 2: Ingest a GST Rate Change",
        instruction=(
            "In the Regulatory Radar (right pane), select **'GST standard rate increased from 8% to 9%'** "
            "and click **⚡ Scan Templates for Impact**."
        ),
        target_component="ChangeConsole",
        required_action="ingest_fixture_gst-2024",
    ),
    TutorialStep(
        id="observe_lightup",
        title="Step 3: Observe the Light-Up",
        instruction=(
            "Clause 5.3 now **pulses red** in the left table. An actionable alert card appears "
            "in the Triage Deck. Notice the alert quotes the **wording of the change** that triggered it: "
            "*'the rate of tax chargeable... is increased from 8% to 9%.'* "
            "(The demo change's wording is illustrative, written for the demo, not quoted from the gazette.)"
        ),
        target_component="AlertsPanel",
        required_action="view_match",
    ),
    TutorialStep(
        id="precision_control",
        title="Step 4: Test Precision — No False Positives",
        instruction=(
            "Select **'Moneylenders Act interest caps revised'** and click Scan. "
            "**Zero clauses light up.** The system only alerts when a clause's legal foundation has shifted."
        ),
        target_component="ChangeConsole",
        required_action="ingest_fixture_moneylenders-unrelated",
    ),
    TutorialStep(
        id="email_owner",
        title="Step 5: Escalate to the Responsible Partner",
        instruction=(
            "Return to a material match and click **✉ Email Owner** to see the structured briefing, "
            "then **🔊 Read Aloud** to hear the browser-native audio summary."
        ),
        target_component="MatchCard",
        required_action="send_email",
    ),
]


def get_tutorial_state() -> dict:
    """Return the tutorial steps as a JSON-serializable dict."""
    return {
        "steps": [
            {
                "id": s.id,
                "title": s.title,
                "instruction": s.instruction,
                "target_component": s.target_component,
                "completed": s.completed,
            }
            for s in TUTORIAL_STEPS
        ]
    }
