# KEYSTONE User Guide & System Manual

> **Product:** Keystone (`Resilient-Contracts-Agreements-and-Legal-Notes-Autobot`)  
> **Mission:** Transform contract templates and legal playbooks into regulatory-resilient assets anchored to Singapore statutes, regulations, and case law.  
> **Status:** Live Reference Manual & Dynamic Chatbot Knowledge Base

---

## 1. System Overview & The Dual-View Philosophy

Keystone is built around a single insight: **Generic RAG is dangerous for legal practice.** Standard vector search hallucinates citations, produces uncalibrated false alarms, and creates zero audit trail for partner review.

Instead, Keystone models your firm's contracts as a **Legal Contingency Graph**:
- Clauses are anchored to exact statutory sections, subsidiary regulations, or judicial rulings via deterministic keys (e.g., `statute:goods-services-tax-act-1993:s16`).
- When a regulatory amendment or court decision occurs, Keystone performs a **two-stage match** (deterministic collision &rarr; deep materiality evaluation with multi-hop graph ripple traversal).

### Dual-View Interface
To accommodate both rapid conversational inquiries and meticulous partner audit, Keystone offers two synchronized views:
1. 💬 **Assistant View (The Simple Path):**  
   A conversational chat interface designed for lawyers who want direct answers without UI overload. Features context-gated shortcut pills, an interactive parameter table (slot-filling form), and grounded impact reports.
2. 🏛️ **Workbench View (The Deep Audit Path):**  
   The full system of record displaying the Document Library, Regulatory Change Radar, 3-Layer Knowledge Graph, and Alerts Deck side-by-side for comprehensive verification.

Switch between views at any time using the header tabs: **`[💬 Assistant]`** and **`[🏛️ Workbench]`**.

---

## 2. Core Functional Capabilities (The Three Engines)

Keystone executes three core legal-tech functions:

### Function 1: Anchor Contract to Law (Clause & Contingent Law Labeler)
- **Purpose:** Identifies legal dependencies in contract clauses and anchors them to specific Singapore statutory provisions or judicial precedents.
- **Key Concepts:**
  - `citation_type`: `statute`, `subsidiary_legislation`, or `case`.
  - `instrument`: Name of the Act or Case (e.g., *Goods and Services Tax Act 1993*).
  - `provision`: Specific section or rule (e.g., *s 16*).
  - `baseline_text`: The wording of the law when the clause was anchored, used to detect later drift. For a real template, record the provision's actual text. In the demo templates it is a short summary written for the demo, not the statute's wording.
  - `reliance_note`: Rationale explaining *how* and *why* the clause relies on this law.
- **Human-in-the-Loop Rule:** All auto-generated labels are saved in an **unconfirmed** state (`confirmed = False`). They only become active when confirmed by a lawyer.
- **Anchoring by hand through the assistant:** The assistant doesn't know the law's wording, so it records no baseline text (it never records the clause's own wording in its place). A later check then asks a lawyer to compare the amended provision with the clause.

### Function 2: Scan Regulatory Radar (Gazette & Circular Ingestion)
- **Purpose:** Monitors incoming Singapore regulatory amendments, statutory changes, MAS/MOM circulars, and judicial rulings.
- **Sources Supported:**
  - Pre-packaged Singapore demo changes (e.g., GST 2024 rate hike, PDPA penalty cap increase, Retirement Age 2026, Employment Act Part IV). They are **illustrative**: each is based on a real amendment, but its wording is written for the demo, not quoted from the gazette.
  - Pasted text from legal gazettes or ministry press releases.
  - Common abbreviations are recognised as the Acts they stand for: *PDPA*, *UCTA*, *SOGA*, *GST Act* and *CPF Act* (so "s 48 of the PDPA" matches clauses anchored to s 48 of the Personal Data Protection Act 2012).
  - Judicial rulings with court treatment analysis (`OVERRULED_BY`, `DISTINGUISHED_BY`).
  - Web URLs (when online mode is configured).

### Function 3: Run Impact & Ripple Audit (Comparator & Multi-Hop Traversal)
- **Purpose:** Collides new legal changes against your library's confirmed labels and performs BFS graph traversal (up to 3 hops) to uncover indirect ripple effects (e.g., changing the definition of "employee" in s 2 ripples to overtime pay in s 35).
- **Outputs:**
  - Materiality classification (`material = True`, `False`, or `None` for human review).
  - Severity assessment (`high`, `medium`, `low`, or `none`).
  - **Grounding excerpt:** The sentence of the change that triggered the alert, quoted word for word from the text Keystone was given. For a demo change that text is illustrative, and the quote is labelled *"The change says (illustrative wording)"*.
  - Proposed redline, drafted only when an AI model is configured for Tool 3. Without one, Keystone says no wording was drafted rather than inventing any. Approving a redline records the decision; Keystone never edits a template itself.

---

## 3. How to Use the Conversational Assistant

### Shortcut Action Pills
Situated directly above the chat input bar, four quick-action pills provide instant access:
- 🏷️ **Anchor Contract to Law:** Populates an action badge in your chat box. Type the template name or paste a clause to start anchoring.
- 📡 **Scan Regulatory Radar:** Prepares to ingest a regulatory update. Mention a fixture (e.g., `"test GST 2024"`) or paste gazette text.
- ⚡ **Run Impact Triage:** Requests an impact evaluation across all firm templates.
- ❓ **Ask Keystone / Help:** Asks procedural or navigation questions answered directly from this guide.

### Context-Gating & The Interactive Parameter Table
Keystone prevents wasted API calls by requiring context before executing. If required parameters are missing from your message:
1. The assistant extracts all recognized fields into a **Parameter Table Form** right inside the chat bubble.
2. Missing fields remain empty or editable (e.g., selecting the document from a dropdown, entering clause reference or section).
3. Review and adjust the parameters, then click the green **"Confirm & Execute"** button below the table.

### Conversation History Sidebar & State Persistence
The Assistant features a collapsible **Conversation History Sidebar** on the left:
- **`+ New Chat` Button:** Starts a fresh consultation session with default prompt chips.
- **Session List:** Displays past conversation threads with auto-generated titles and relative timestamps.
- **Session Actions:** Rename threads inline with the pencil icon (`✎`) or delete them permanently (`✕`).
- **Collapse/Expand Toggle (`«` / `»`):** Minimizes the sidebar to maximize chat workspace.
- **State Persistence:** All messages, forms, and draft tables are stored persistently in browser `localStorage`. Switching between `💬 Assistant` and `🏛️ Workbench` views preserves conversation state and scroll position.

### Human-in-the-Loop Handoff & Dual Focus Highlights
Keystone features two synchronized focus highlights when transitioning from the Assistant into the Workbench:

#### 1. Target Clause Focus Highlight (`Review in Workbench 🔒`)
When you use the assistant to auto-generate clause labels:
1. Keystone generates candidate labels in an unconfirmed state (`confirmed = False`).
2. The assistant responds with a summary card and a prominent button:  
   👉 **`[Review in Workbench to Verify & Confirm 🔒]`**
3. Clicking this button immediately switches your view to the **Workbench**, automatically opens the target contract, and:
   - **Smooth Auto-Scroll:** Automatically scrolls the target clause to the vertical center of your screen.
   - **Pulsing Focus Highlight:** Illuminates the target clause row with an animated glowing amber pulse (`🎯 FOCUS`).
   - **Workbench Focus Banner:** Displays a prominent focus card above the table summarizing the targeted clause and provision, with a quick **"✕ Dismiss Highlight"** button.

#### 2. Alerts Deck Box Focus Highlight (`Open Alerts Deck in Workbench →`)
When you run regulatory radar scanning or impact triage via the assistant:
1. Keystone detects collisions, quotes the sentence of the change that triggered each alert, and displays an **Impact Triage Findings** card in the chat stream. For a demo change, the quotes are labelled as illustrative wording.
2. Clicking **`[Open Alerts Deck in Workbench →]`**:
   - **Seamless Data Hydration:** Transmits the scan results directly to the Workbench state, populating the Alerts Deck with all actionable and non-material matches.
   - **Smooth Auto-Scroll:** Automatically scrolls the screen to center the **Regulatory Alerts (Triage Deck)** panel.
   - **Pulsing Box Highlight:** Illuminates the entire Alerts Deck box with an animated amber glowing pulse (`🎯 FOCUS: ALERTS DECK`).
   - **Alerts Focus Banner:** Displays a dismissible amber status banner summarizing the detected alerts with an instant **"✕ Dismiss Highlight"** button.
   - **Library Impact Sync:** Automatically highlights the affected clause in the Precedent Library on the left.

---

## 4. How to Navigate the Workbench View

The Workbench is structured around an intuitive **3-Stage Legal Resilience Pipeline** designed to guide lawyers through sequential auditing without cognitive overload.

### Universal Navigation & Next Best Action

#### 1. 3-Stage Pipeline Stepper Ribbon
Positioned at the top of the Workbench, this ribbon establishes clear temporal order and live audit status across all three tools:
- **Stage ①: Precedent Shield (Tool 1):** Displays the active contract template and anchoring health (e.g. `✓ 4 Verified | ⚠ 1 Unconfirmed`).
- **Stage ②: Regulatory Radar (Tool 2):** Displays the incoming gazette, circular, or judgment status (e.g. `● Preset: GST 2024 Hike` or `✓ Scanned`).
- **Stage ③: Impact & Redlines (Tool 3):** Displays triage findings (e.g. `🚨 1 Material Alert` or `✓ 0 Conflicts`).
- **Layout Switcher:** Toggle between **`[ 🧭 Stepped Flow ]`** and **`[ 🎛️ Studio Grid ]`** at any time.
  - *Stepped Flow (Guided Wizard):* Focuses on one stage at a time with clean full-width cards and bottom navigation buttons.
  - *Studio Grid (Cockpit):* Displays the 2-pane side-by-side dashboard; clicking any step in the ribbon smoothly scrolls to and spotlights that panel.

#### 2. Dynamic Next Best Action (NBA) Hero Bar
Directly below the Stepper, this intelligent action bar continuously evaluates system state and surfaces the single most urgent task:
- **Assistant Directive Mode:** When arriving from the Chatbot, displays the active mission (e.g. *"Audit candidate labels for Clause 5.3"*) with a direct **`[🎯 Focus Target Clause]`** button.
- **Stage ① Action Needed:** Detects unconfirmed statutory dependencies and provides a 1-click **`[✓ Verify Next Citation Anchor]`** button.
- **Stage ② Ready:** Confirms precedents are locked and invites the lawyer to **`[⚡ Advance to Radar & Ingest Change →]`**.
- **Stage ③ Action Required:** Alerts of high-severity regulatory conflicts with a direct **`[👉 Review Proposed Redlines & Quotes →]`** button.
- **Audit Clean:** Confirms the template is resilient against the scanned change with zero false positives.

---

### The Three Workbench Tools

#### Tool ①: Precedent Shield (Document Library & Clause Table)
- **Role:** Anchors contract clauses to Singapore statutes, subsidiary legislation, and case law.
- **Progressive Disclosure Table:** Clean, uncluttered clause rows with verified citation badges (`✓ GST Act s 16`). Action buttons (`✎ Anchor / Edit Law`) illuminate gracefully on row hover or selection, eliminating button fatigue.
- **Document Selector:** Switch between contracts (e.g., *Master Services Agreement*, *Standard Employment Agreement*).
- **Upload Button (`+ Upload Document`):** Ingest Word (`.docx`) or PDF contracts with automatic heading detection, bold recognition, and preview verification. In Word files, lettered or numbered items such as *(a)*, *(b)* stay with the clause they belong to, and a numbered clause written as a single paragraph (*"4.1 The obligations … survive termination."*) keeps its wording.
- **Direct Confirmation:** Click the checkmark icon on any unconfirmed label chip to verify it directly without opening modals.
- **Anchor Proposals:** In the `✎ Anchor / Edit Law` dialog, each proposal says how it was found: *Cited in the clause itself* (the offline citation parser found it in the clause's wording) or *Suggested by AI* (a configured model proposed it). Neither counts until you accept and confirm it.
- **`View Alert →` Link:** Under a flagged clause (`⚠ Material Hit` / `⚠ Needs Review`), jumps to the Alerts Deck (Tool ③).
- **Stepped Flow Navigation:** In Stepped Flow mode, a bottom banner lets you advance: `Proceed to Tool ②: Regulatory Radar →`.

#### Tool ②: Regulatory Radar (Gazette & Ruling Ingestion)
- **Role:** Ingests incoming Singapore gazettes, circulars, and judicial rulings to test for collisions.
- **Sources Supported:**
  - *Statutory Gazette:* Select a demo change (`gst-2024`, `retirement-2026`, `pdpa-penalties`, `employment-partiv-2025`, `moneylenders-unrelated`) or paste gazette text. Demo changes are marked *Illustrative*: their wording is written for the demo, not quoted from the gazette.
  - *Judicial Ruling Tab (⚖ Judicial Watch):* Paste court judgments or enter neutral citations (e.g. the fictional `[2099] SGHC 999 - Example Pte Ltd v Sample Pte Ltd`) to audit precedent treatments (`OVERRULED_BY`, `DISTINGUISHED_BY`). With OpenCourt connected, the audit card lists up to three later judgments citing each case in the ruling (for its first ten cases), appellate judgments first, with the paragraph, the citing passage and a link. It shows that a case was cited, not how it was treated: read the passage before relying on it. Offline, none are listed.
  - *URL Ingestion:* Fetch public gazettes from official portals.
- **Stepped Scanning & Graph Audit Pipeline:**
  - Clicking **`⚡ Scan Templates for Impact`** executes a calibrated multi-stage legal audit:
    - *Step 1/3 (Extraction):* Parses statutory sections, subsidiary legislation, and substantive legal terms.
    - *Step 2/3 (Graph Traversal):* Traverses the 3-Layer Contingency Graph across multi-hop ripple paths.
    - *Step 3/3 (Materiality & Grounding):* Evaluates clause impacts with verbatim citation grounding.
- **Rich Diagnostic Audit Card:** Displays source classification (a demo change shows as *Demo Change (illustrative wording)*), deterministic join keys (`statute:...` or `case:...`), and catchword tags.
- **Stepped Flow Navigation:** In Stepped Flow mode, offers `← Back to Tool ①: Precedents` and `Proceed to Tool ③: Alerts Deck →`.

#### Tool ③: Impact & Redline Deck (Triage & Partner Alerts)
- **Role:** Two-stage collision triage deck displaying grounded alerts sorted by severity (*High*, *Medium*, *Low*, *Uncertain*).
- **Clauses Not Yet Anchored:** A change can still flag a clause that isn't anchored to any law, always as *Needs Review* (low severity):
  - when the clause shares at least two legal topics with the change (e.g. *confidential information* and *NDA*); or
  - when the change is about a kind of clause (e.g. a ruling that *"confidentiality clauses have no effect unless they make explicit reference to the PDPA"*) and the clause is of that kind: the topic is in its heading, or appears at least twice in its wording.
- **Template Scope Banner:** Displays an instant status tag above the alerts deck:
  - `✓ Unaffected`: Confirms your currently viewed template has zero collisions from the scanned change.
  - `⚠ Impact Detected`: Highlights when your active template is directly impacted.
- **Grounding Excerpt (`The change says:`):** Always quotes the triggering sentence word for word from the change or court judgment Keystone was given (`changed_excerpt`). For a demo change the label reads *The change says (illustrative wording)*.
- **Reasoning:** States the figures in plain words where a figure changed (e.g. *"The clause relies on 8%; the change brings in 9%."*).
- **Court Rulings:** Without an AI model, a ruling that cites the law a clause relies on is always *Needs Review* (low severity), quoting the sentence that cites it. Being cited doesn't show the law has changed, and sums mentioned in a judgment are facts of that case, so a lawyer reads the ruling and decides.
- **Ripple Badge:** Indicates if the match occurred via multi-hop graph dependency. The reasoning says which links were followed (a definition, a cross-reference, ...) and how many steps; it gives no confidence percentage.
- **Actions:**
  - *Draft Redline / View Redline:* With an AI model configured for Tool 3, shows the current clause beside the proposed wording, with **Approve the redline** and **Reject**. Approving records the decision; Keystone never edits the template. Without a model, the dialog says no wording was drafted and offers only **Close**.
  - *Notify Owner:* Preview and send email alerts to the responsible partner.
  - *✓ Approve / Dismiss:* Record a lawyer's decision on the alert. Approving doesn't change the template.
- **Stepped Flow Navigation:** In Stepped Flow mode, offers `← Back to Tool ②: Regulatory Radar`.

### Top Bar Tools
- **🕸️ Knowledge Graph Button:** Opens the interactive 3-Layer Knowledge Graph viewer showing intra-statutory, judicial, and precedent topology.
- **Export Markdown Vault:** From the graph modal, export the entire contingency network into an Obsidian-ready markdown vault with `[[wikilinks]]`.
- **Status Indicator:** Shows live counts of documents, clauses and labels, the analysis engine, and the case-law source (**Case Law: OpenCourt**, **OpenCourt unavailable** or **Offline**).

---

## 5. Frequently Asked Questions (FAQ)

### Q1: Does Keystone work completely offline?
**Yes.** Keystone is designed with a strict **Zero-Dependency Deterministic Fallback**. Regex citation parsers, diff evaluators, fixture scanners, graph traversals, and FAQ matching run 100% offline with zero external API keys. Optional cloud LLMs (Gemini, OpenRouter) or local LLMs (Ollama, LM Studio) can be enabled in `.env` for enhanced prose generation, but are never required for core matching.

The default case-law source, OpenCourt, is also optional: it is used only once you add a key (see Q6).

### Q2: Why are my auto-generated labels marked "unconfirmed"?
In accordance with professional indemnity standards, legal tech systems must never automatically bind firm contracts to statutory assertions without human sign-off. Unconfirmed labels (`confirmed = False`) are ignored by regulatory scans until a qualified lawyer reviews and confirms them in the Workbench.

### Q3: What is a "Deterministic Join Key"?
Instead of fragile vector similarity, Keystone normalizes citations into standard keys:
- Statute: `statute:<act-slug>:<section>` &rarr; `statute:goods-services-tax-act-1993:s16`
- Subsidiary legislation: `subsidiary:<rg-slug>:<regulation>` &rarr; `subsidiary:employment-partiv:r2`
- Case law: `case:<neutral-citation>` &rarr; `case:2023-sgca-12`

### Q4: How does Multi-Hop Ripple Traversal work?
When a gazette changes an introductory section (such as definitions in Section 2 of an Act), Keystone traverses outgoing graph edges (up to 3 hops) across `DEPENDS_ON_DEFINITION` and `CROSS_REFERENCES` relations to alert clauses that rely on downstream operational sections (e.g., Section 35).

### Q5: How do I export my templates to Obsidian?
Open the Workbench &rarr; click **🕸️ Knowledge Graph** in the top bar &rarr; click **Export Markdown Vault**. Keystone generates a zip or directory of interconnected `.md` files formatted with Obsidian `[[wikilinks]]`.

### Q6: How do I connect OpenCourt for case law?
OpenCourt is Keystone's default case-law source. Add `OPENCOURT_API_KEY` to the `.env` file in the repo root and restart the backend. The status bar then shows **Case Law: OpenCourt**.
- **What it adds:** later Singapore judgments that cite the cases you scan or anchor clauses to, in Judicial Ruling scans and in the Knowledge Graph (as `REFERRED_BY` links).
- **What it doesn't say:** whether a case was followed, distinguished or overruled. A lawyer reads the citing passage and decides. These links never raise an alert on their own.
- **What is sent:** only citations such as `[2020] SGCA 119`, never clause, template or ruling text.
- **If it's unavailable:** scans still finish without it, and the status bar shows **OpenCourt unavailable** (hover for the reason). Keystone tries again after a minute.
- **To stay offline:** leave the key blank, or set `CITATOR_PROVIDER=mock`.

---

## 6. Guide Maintenance Rule (AGENTS.md Principle E)

**Attention AI Agents & Developers:**  
Whenever any tool function, backend endpoint, or UI layout is added, modified, or moved, this document **must be updated in the same changeset**. Keep this manual accurate so users and the conversational FAQ bot are never misled.
