# ⚖️ Keystone — Regulatory Resilience Engine for Legal Teams

[![License: AGPL v3](https://img.shields.io/badge/License-AGPLv3-blue.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB.svg)](https://react.dev)
[![Offline Ready](https://img.shields.io/badge/Zero_API_Keys-Primarily_Deterministic-success.svg)](#zero-api-keys--local-model-support-privacy--data-sovereignty)

> **Keystone** is an open-source regulatory resilience platform for contract templates, agreements, and legal playbooks. It continuously anchors precedent clauses to living statutory and case law, automatically flagging material regulatory changes and routing grounded, human-reviewed alerts to the specific lawyer responsible for the template.

---

> ℹ️ **Note on Project Origin:**  
> Keystone was inspired by the challenge prompt from the 2026 SMU LIT Hackathon (*"How might legal teams build tools, systems, or practices that are resilient to regulatory change — not just responsive to it?"*), but was developed independently as an open-source project and was not submitted for the competition.

---

## 🚨 The Core Problem: The "300-Template Nightmare"

Law firms, corporate legal teams, and compliance departments operate on accumulated institutional precedents: contract playbooks, standard templates, checklists, and automated compliance tools. Every single template is constructed on the implicit assumption that the legal rules it encodes will remain stable.

In Singapore alone, over 1,000 subsidiary legislation instruments, circulars, consultation papers, and statutory amendments are gazetted each year.

### The Reality in Law Practice Today
Whenever a new amendment is gazetted or a regulatory circular is released, how does a law firm currently respond?

A junior associate or intern is tasked with **painstakingly going through 300 different 300-page templates, standard agreements, and playbooks** across practice groups to manually verify whether any clause was materially altered by the change in the law.

This manual audit cycle is:
- **Exhausting & Inefficient**: Hundreds of unbillable, soul-crushing hours spent reading through boilerplate text looking for a needle in a haystack.
- **High-Risk & Prone to Human Error**: Even the most diligent junior lawyers miss indirect statutory dependencies, renumbered sections, or subtle threshold shifts across thousands of contract pages.
- **Latent Malpractice Liability**: If an outdated clause slips through unnoticed, partners unknowingly issue non-compliant contracts or advise clients based on stale legal standards.
- **Merely Responsive, Not Resilient**: Horizon-scanning platforms only broadcast *that* a rule changed; they do nothing to pinpoint *which specific clauses across your firm's 300 templates* are broken.

---

## 💡 The Keystone Solution: Structural Legal Resilience

Rather than relying on generic AI summaries or keyword search, Keystone models a firm's accumulated precedents as an automated, multi-layered **Legal Contingency Graph**:

1. **Citation & Contingency Graph (Tool 1):** Ingests firm templates and anchors every clause to the specific statutory provision, regulation, or case precedent it depends on (`normalized_key`), capturing a baseline snapshot of the law when drafted and an explicit reliance rationale.
2. **Dual Regulatory & Judicial Radar (Tool 2):** Scans gazettes, ministry circulars, and judicial court judgments (Tool 2A Statutory Watch + Tool 2B Judicial Watch), identifying statutory amendments and case law treatments (`OVERRULED_BY`, `DISTINGUISHED_BY`).
3. **Calibrated Impact Engine & Ripple Traversal (Tool 3):** Performs a 2-stage match (cheap citation collision &rarr; deep materiality assessment) combined with **multi-hop BFS graph traversal (up to 3 hops)** to detect indirect definitional impacts. Quotes, word for word, the sentence of the change that triggered each alert and, when an AI model is configured, drafts a proposed redline for a lawyer to approve.
4. **Conversational Assistant & Interactive Dual View:** Offers both a **simple conversational assistant** (with intent classification, parameter slot-filling forms, and guide-grounded FAQ) and a **deep audit workbench** with seamless focus handoffs.
5. **Document Ingestion Pipeline (`.docx` / `.pdf`):** Ingests real contract templates with heading detection, bold recognition, table extraction, and a human-in-the-loop preview gate before committing.
6. **Targeted Escalation & Human-in-the-Loop:** Instantly emails the **specific partner who owns the affected template**, provides browser-native audio read-aloud briefings, and strictly requires explicit partner sign-off before any changes touch a template.

---

## 🏗️ System Architecture & Data Pipeline

```
                    ┌──────────────────────────────────────────────┐
                    │       Firm Precedents & Templates            │
                    │   (MSA, Employment Agmt, Shareholders Agmt)  │
                    └──────────────────────┬───────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│  TOOL 1: CLAUSE & CITATION LABELER (tools/tool1_labeler.py)                      │
│  - Extracts statutory/case citations (e.g., "Section 16 of GST Act")            │
│  - Computes deterministic join key: `statute:goods-services-tax-act:s16`        │
│  - Captures baseline provision text + reliance rationale                         │
│  - HUMAN GATE: Proposals remain UNCONFIRMED until verified by a lawyer          │
└──────────────────────────────────────────┬───────────────────────────────────────┘
                                           │  Populates SQLite / Postgres
                                           ▼  Citation Graph
                               ┌───────────────────────┐
                               │ Document & Clause DB  │
                               │ (Owner + Law + State) │
                               └───────────┬───────────┘
                                           │
┌──────────────────────────────────────────┴───────────────────────────────────────┐
│  TOOL 2: REGULATORY SCANNER (tools/tool2_scanner.py)                             │
│  - Ingests raw change: Gazette notice / circular / pasted amendment              │
│  - Normalizes affected legal instruments & sections (`normalized_keys`)          │
│  - Extracts legal catchwords & structured summary                                │
└──────────────────────────────────────────┬───────────────────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│  TOOL 3: 2-STAGE COMPARATOR & IMPACT ENGINE (tools/tool3_comparator.py)          │
│                                                                                  │
│  [Stage 1: Collision Filter]                                                     │
│   • Exact Citation Match: `normalized_key` intersection                          │
│   • Fuzzy Topic Match: Same Act, differing section / catchword overlap           │
│                                                                                  │
│  [Stage 2: Grounded Materiality Evaluation]                                      │
│   • Compares baseline text with amended text                                     │
│   • Detects numeric/substantive term changes (e.g., 8% -> 9%, $1M -> 10%)        │
│   • QUOTES EXACT VERBATIM TRIGGER SENTENCE (Grounding Principle)                 │
│   • Calibrated Verdict: Material (High/Med) vs. Needs Review vs. Not Material    │
└──────────────────────────────────────────┬───────────────────────────────────────┘
                                           │
                                           ▼
┌──────────────────────────────────────────────────────────────────────────────────┐
│  DOWNSTREAM PROPAGATION & RESILIENCE UX                                          │
│  1. Live UI Light-Up: Affected clauses pulse red in side-by-side table           │
│  2. Partner Email Routing: Dispatches tailored briefing to clause OWNER          │
│  3. Proposed Redline: drafted by an AI model if set up (NEVER auto-applied)      │
│  4. Generative Audio (TTS): Web Speech API briefing for rapid audio intake       │
└──────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔒 Zero API Keys & Local Model Support (Privacy & Data Sovereignty)

### 1. 100% Deterministic Fallback (Zero External API Keys Required)
Keystone is built with a **robust, completely offline deterministic fallback** engine:
- **Citation Extraction:** High-precision regex pattern matcher recognizing statutory citations (`Section X of the Y Act 19XX/20XX`, `regulation Y of Z Regulations`).
- **Materiality & Excerpt Engine:** Verbatim token difference and numeric differential scanner that catches rates, thresholds, and penalty alterations without making a single external network call.
- The entire application and demo suite works right out of the box with zero external configuration.

### 2. Plug in Local Models (Ollama / vLLM / llama.cpp / LM Studio)
Law firms deal with strictly confidential client playbooks, proprietary drafting secrets, and PDPA compliance mandates. **Sending internal contract clauses to third-party cloud APIs is often unacceptable.**

Keystone is architected with a **model-agnostic, OpenAI-compatible abstraction** (`backend/app/llm/client.py`). You can point Keystone to any local, on-premise, or self-hosted LLM:

In `.env`:
```env
# Tool 1 (Labeler) - Run on local Ollama or vLLM
TOOL1_LLM_ENABLED=true
TOOL1_BASE_URL=http://localhost:11434/v1
TOOL1_API_KEY=ollama
TOOL1_MODEL=llama3:8b

# Tool 3 (Materiality Comparator) - Run on local Qwen or Mistral
TOOL3_LLM_ENABLED=true
TOOL3_BASE_URL=http://localhost:11434/v1
TOOL3_API_KEY=ollama
TOOL3_MODEL=qwen2.5:14b
```

---

## 🔌 Prerequisites & Data Backend

Keystone needs no data backend to run: without a key it works fully offline, and simply reports no later case law. Connect one to see which later judgments cite the cases your clauses rely on.

### Option A (Recommended, Default): Hosted OpenCourt MCP
Out of the box, [`backend/app/opencourt_client.py`](backend/app/opencourt_client.py) connects over HTTPS to the Azure-hosted **OpenCourt MCP** access point:
- **Endpoint:** `https://opencourt.isaaclu.com/mcp`
- **Requirement:** Access to OpenCourt MCP and a valid `OPENCOURT_API_KEY`.

Copy `.env.example` to `.env` in the repo root, add your key, and restart the backend:
```env
OPENCOURT_MCP_URL=https://opencourt.isaaclu.com/mcp
OPENCOURT_API_KEY=<your-opencourt-api-key>
```
> **Note:** `OPENCOURT_MCP_URL` defaults to the address above if omitted, and must be a public `https://` endpoint.

The status bar then shows **Case Law: OpenCourt**, and Keystone uses it in two places:
- **Judicial Ruling scans** list up to three later judgments citing each case in the ruling (for its first ten cases), appellate judgments first, with the paragraph, the citing passage and a link.
- **The Knowledge Graph** adds those judgments as `REFERRED_BY` links to the cases your clauses are anchored to.

What to expect from it:
- **Cited, not "overruled".** OpenCourt shows *that* a case was cited, not *how* it was treated. Keystone never labels a case as followed, distinguished or overruled on that basis, and these links never raise an alert on their own. A lawyer reads the passage and decides.
- **Only citations are sent** (e.g. `[2020] SGCA 119`), never clause, template or pasted ruling text.
- **It fails safe.** If OpenCourt is down or refuses the key, scans still finish without it and the status bar says so.

### Option B: Built-In Alternatives
Set `CITATOR_PROVIDER` in `.env`:

| Capability | OpenCourt MCP (`opencourt`) | Offline (`mock`) | laws.sg (`laws_sg`) | LawNet (`lawnet`) |
|---|---|---|---|---|
| **Status** | Default | Used when no key is set | Experimental page scraper | Placeholder until an API is released |
| **Auth / Key** | `OPENCOURT_API_KEY` | None | None | `LAWNET_API_KEY` |
| **Later judgments citing a case** | Yes | None reported | Best effort | Not yet |
| **Paragraph pinpoints & passages** | Yes | No | No | Not yet |
| **Network calls** | Citations only | None | Citations only | None |

### Option C (Alternative): Build Your Own Retrieval Layer
This repository does **not** bundle a corpus of judgments. To use your own source, such as a scraper with a citation parser or a legal database, implement `CaseCitatorProvider` from [`backend/app/citator/base.py`](backend/app/citator/base.py) and register it in `get_citator()` in [`backend/app/citator/__init__.py`](backend/app/citator/__init__.py):
1. `get_treatments(neutral_citation) -> list[CaseTreatment]`: later judgments that cite the case.
2. `is_good_law(neutral_citation) -> bool | None`: return `None` when unknown; never guess.
3. `get_provisions_construed(neutral_citation) -> list[str]`: statutory provisions the case interpreted.

---

## 🖥️ Dual-View Interface: Assistant vs. Workbench

Keystone provides two synchronized modes of operation tailored for different workflows:

### 1. 💬 Conversational Assistant View (Rapid Inquiries & Guidance)
Designed for lawyers seeking direct conversational answers, guided slot-filling actions, and procedural advice:
- **Shortcut Action Pills:** Instant triggers for *Anchor Contract to Law*, *Scan Regulatory Radar*, *Run Impact Triage*, and *Ask Keystone / Help*.
- **Parameter Table (Slot-Filling Form):** Dynamically extracts template names, clause numbers, and statutory acts from your input. Gating prevents premature API calls.
- **Dynamic FAQ & Guidance Bot:** Directly grounded in `KEYSTONE_GUIDE.md` to answer operational and legal-tech workflow questions 100% offline.
- **Conversation History Sidebar:** Collapsible left sidebar with persistent local threads, inline session renaming, and message restoration.
- **Interactive Handoffs:** Generates grounded impact report cards with direct `[Review in Workbench]` deep links.

### 2. 🏛️ Deep Audit Workbench View (The Legal System of Record)
The full side-by-side verification workbench:

| Section | Location | Description |
|---|---|---|
| **Header & Status Bar** | Top | Live corpus metrics (documents, clauses, labels), active LLM / Deterministic indicators, email dispatch mode, and view switcher (`💬 Assistant` vs `🏛️ Workbench`). |
| **Document Library** | Left Pane (~60%) | **Side-by-side precedent table:** Contract clauses on the left, contingent statutory provisions on the right with verified checkmarks and responsible partner tags. Includes `.docx`/`.pdf` upload with preview review gate. |
| **Regulatory Radar & Citator** | Top Right (~40%) | Tabbed radar to ingest statutory gazettes, circulars, or judicial court judgments (`OVERRULED_BY`, `DISTINGUISHED_BY`). |
| **3-Layer Knowledge Graph** | Right Tab | Visual graph explorer displaying intra-statutory and cross-statute dependencies with multi-hop BFS ripple traversal and Obsidian Markdown export. |
| **Alerts & Triage Deck** | Bottom Right | Grounded alert cards quoting the wording of the change that triggered them, with impact severity, suggested actions, partner email dispatch, proposed redline (with an AI model), and audio TTS. |

---

## ⚡ Interactive Walkthrough (How to Explore the Tool)

Once the application is running, you can explore the end-to-end resilience workflow using the pre-packaged Singapore demo changes. Each is based on a real amendment, but its wording is **illustrative**, written for the demo rather than quoted from the gazette, and the interface labels it so.

1. **Inspect Precedent Clauses (Left Pane):**  
   Open the **Master Services Agreement**. Notice that **Clause 5.3 (Fees & GST)** is anchored to the *Goods and Services Tax Act*, recording that it relies on the prior 8% rate with a verified checkmark.
2. **Ingest a Regulatory Change (Right Pane):**  
   In the Regulatory Radar, select **"GST standard rate increased from 8% to 9%"** and click **"⚡ Scan Templates for Impact"**.
3. **Observe the Light-Up:**  
   Clause 5.3 on the left table immediately **pulses bright red**. An actionable alert card appears in the Triage Deck on the right.
4. **Inspect the Grounded Alert:**  
   Notice the alert doesn't just give a vague summary; it quotes the **sentence of the change that triggered it**, labelled *"The change says (illustrative wording)"* because this is a demo change:  
   > *"With effect from 1 January 2024, the rate of tax chargeable on a taxable supply of goods or services is increased from 8% to 9%."*

   The reasoning states the figures plainly: *"The clause relies on 8%; the change brings in 9%."*
5. **Test the Precision Control (No Crying Wolf):**  
   Select the **"Moneylenders Act interest caps revised"** fixture and click Scan.  
   **Result:** Zero clauses light up. Keystone only alerts when a clause's underlying legal foundation has actually shifted.
6. **Execute Partner Action:**  
   - Click **✉ Email Owner** to see the structured briefing routed directly to Daniel Lim.
   - Click **Draft Redline**. With an AI model configured for Tool 3, Keystone shows the clause beside proposed wording, which a lawyer can approve or reject; approving records the decision, and Keystone never edits the template itself. Without a model, the dialog says no wording was drafted rather than inventing any.
   - Click **🔊 Read Aloud (TTS)** to hear the browser speak the audio summary.

---

## 🧪 Acceptance Test Suite (Illustrative Demo Fixtures)

Keystone comes pre-loaded with 5 Singapore demo changes under `backend/data/fixtures/`. Each is based on a real amendment, but its wording is written for the demo, not quoted from the gazette: treat the fixtures as illustrative test inputs, not as statements of the law. Likewise, the `baseline_text` recorded for the demo templates' anchors is a short summary written for the demo, not the statute's wording.

| Fixture ID | Instrument & Change | Target Document & Clause | Grounding & Materiality Behavior |
|---|---|---|---|
| `gst-2024` | GST rate 8% &rarr; 9% | **MSA Clause 5.3 (Fees & GST)** | **Material (High)**. Excerpt: *"rate of tax chargeable... increased from 8% to 9%"*. |
| `retirement-2026` | Retirement age 63 &rarr; 64, re-emp 68 &rarr; 69 | **Employment Agmt Clause 12.0** | **Material (Medium)**. Excerpt: *"minimum retirement age is raised from 63 to 64 years"*. |
| `pdpa-penalties` | PDPA max penalty raised to 10% turnover | **MSA Clause 13.0 (s 48)** | **Material (High)** on penalty clause; **Uncertain / Needs Review** on consent & protection clauses (calibration). |
| `employment-partiv-2025` | Part IV salary cap $2,600 &rarr; $2,900 | **Employment Agmt Clause 3.1** | **Material (High)** on salary threshold clause; **Uncertain** on termination notice clause (s 10). |
| `moneylenders-unrelated` | Moneylenders Act cap revised | **None (0 matches)** | **Precision control**: Proves the system does not produce false positives. |

---

## 🚀 Quickstart Guide

### Prerequisites
- Python 3.10+ (tested on Python 3.11)
- Node.js 18+ (tested on Node 24)
- Optional: an OpenCourt API key for case-law lookups (see [Prerequisites & Data Backend](#-prerequisites--data-backend))

### 1. Launch the Backend (FastAPI + SQLite)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1       # On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed                 # Seeds SQLite with Singapore legal templates
uvicorn app.main:app --reload --port 8000
```
- API is running at: **`http://localhost:8000`**
- Interactive Swagger docs: **`http://localhost:8000/docs`**

### 2. Launch the Frontend (React + Vite + TypeScript)

#### Option A: Hot-Reload Development Mode (Recommended for development)
```powershell
cd frontend
npm install
npm run dev
```
- Dev server runs at: **`http://localhost:5173`** (automatically proxies `/api` calls to port 8000).

#### Option B: Single-Origin Production Mode (FastAPI serves both API & UI)
Build the frontend bundle into `frontend/dist/` once, then FastAPI will serve the complete app directly:
```powershell
cd frontend
npm install
npm run build
```
- Open **`http://localhost:8000`** directly in any browser!

### 3. Run Automated Tests
Execute the 48 automated unit and acceptance tests covering citations, citators, fixtures, graph traversal, and document ingestion:
```powershell
cd backend
pytest tests/ -v
```

---

## 📁 Repository Structure

```
Resilient-Contracts-Agreements-and-Legal-Notes-Autobot/
├── README.md                      # Comprehensive project documentation
├── AGENTS.md                      # Architecture rules & contributor guidelines
├── KEYSTONE_GUIDE.md              # Authoritative User Manual & Dynamic FAQ Bot Knowledge Base
├── LICENSE                        # GNU Affero General Public License v3.0 (AGPL-3.0)
├── .env.example                   # Environment configuration template
│
├── backend/
│   ├── requirements.txt           # FastAPI, SQLAlchemy, Pydantic v2, NetworkX, python-docx, pymupdf
│   ├── app/
│   │   ├── main.py                # FastAPI entrypoint, CORS, static frontend mount, /api/status, /api/mode
│   │   ├── config.py              # Pydantic settings, multi-directory .env loading, LLM configs
│   │   ├── db.py                  # SQLAlchemy engine & session factory
│   │   ├── models.py              # SQLAlchemy database models (System of Record + GraphEdge)
│   │   ├── schemas.py             # Pydantic request/response schemas
│   │   ├── citations.py           # Deterministic regex citation parsing & key normalization
│   │   ├── opencourt_client.py    # HTTPS client for the hosted OpenCourt MCP server
│   │   ├── seed.py                # Synthetic legal corpus seeding (demo templates & fixtures)
│   │   ├── tutorial.py            # Tutorial guided steps & mode management
│   │   ├── chat/                  # Conversational Assistant Engine & FAQ Bot
│   │   │   ├── faq_data.py        # Dynamic KEYSTONE_GUIDE.md reader & topic index
│   │   │   ├── schemas.py         # Chat, Slot-Filling & Widget schemas
│   │   │   ├── router.py          # Two-stage Intent Router & Slot Extractor (offline regex + LLM)
│   │   │   └── executor.py        # Tool Action dispatcher & handoff builder
│   │   ├── citator/               # Citator Strategy Pattern (case law precedent treatments)
│   │   │   ├── base.py            # CitatorBase ABC
│   │   │   ├── opencourt_citator.py # OpenCourtCitator (default once OPENCOURT_API_KEY is set)
│   │   │   ├── mock_citator.py    # LocalMockCitator (offline fallback when no key is set)
│   │   │   ├── laws_sg_citator.py # LawsSgCitator (free community scraper)
│   │   │   └── lawnet_citator.py  # LawNetCitator (enterprise stub)
│   │   ├── graph/                 # 3-Layer Legal Knowledge Graph & Ripple Traversal
│   │   │   ├── builder.py         # NetworkX DiGraph builder & stats
│   │   │   ├── traversal.py       # BFS multi-hop ripple traversal (up to 3 hops)
│   │   │   └── exporter.py        # Markdown "Law-as-Code" exporter with [[wikilinks]]
│   │   ├── ingest/                # Document Ingestion Pipeline
│   │   │   ├── docx_parser.py     # Word .docx parser (headings, bold, tables)
│   │   │   ├── pdf_parser.py      # PDF parser (PyMuPDF / fitz)
│   │   │   └── pipeline.py        # Ingestion orchestrator & preview parser
│   │   ├── tools/
│   │   │   ├── tool1_labeler.py   # Tool 1: Clause -> Contingent Law Labeler
│   │   │   ├── tool2_scanner.py   # Tool 2A: Regulatory Gazette & Circular Ingestion
│   │   │   ├── tool2_judicial_watch.py # Tool 2B: Judicial Ruling & Case Treatment Parser
│   │   │   ├── tool3_comparator.py# Tool 3: 2-Stage Collision, Ripple Effects & Materiality
│   │   │   └── emailer.py         # Partner email alert generator (console/SMTP/Resend)
│   │   ├── sources/               # Pluggable input sources (fixtures, web, gazette)
│   │   └── routers/               # REST API endpoints (library, changes, matches, graph, chat)
│   ├── tests/                     # 48 automated unit & acceptance tests (pytest)
│   └── data/
│       ├── fixtures/              # Pre-packaged Singapore regulatory change JSONs
│       └── app.db                 # SQLite database (auto-seeded)
│
└── frontend/
    ├── src/
    │   ├── main.tsx               # Application mount point
    │   ├── App.tsx                # Two-pane layout coordinator, mode switcher & scan state
    │   ├── api.ts                 # Strongly typed fetch client
    │   ├── types.ts               # Shared TypeScript interfaces
    │   ├── styles.css             # Legal-tech design system & pulse animations
    │   └── components/
    │       ├── StatusBar.tsx       # Live status, metrics, engine tags, data sovereignty
    │       ├── TutorialOverlay.tsx # Tutorial banner & mode switcher (Tutorial vs Workspace)
    │       ├── DocumentLibrary.tsx # Side-by-side clause-to-law table with owner tags
    │       ├── DocumentUpload.tsx  # Document ingestion & clause preview modal (.docx/.pdf)
    │       ├── LabelChip.tsx       # Citation pills with verified locks
    │       ├── LabelEditor.tsx     # Tool 1 human-in-the-loop labeling modal
    │       ├── ChangeConsole.tsx   # Tool 2 radar (Statutory Gazette vs Judicial Ruling tabs)
    │       ├── GraphPanel.tsx      # Knowledge Graph viewer, manual edge annotation & MD export
    │       ├── AlertsPanel.tsx     # Tool 3 triage deck with severity sorting
    │       ├── MatchCard.tsx       # Grounded alert card with quote, actions, speech, ripple badge
    │       ├── EmailModal.tsx      # Partner email preview & dispatch modal
    │       ├── RedlineModal.tsx    # Proposed redline track-changes viewer
    │       └── Chat/               # Conversational Assistant & FAQ Bot components
    │           ├── ChatArea.tsx    # Message stream, action badges, follow-up chips
    │           ├── Sidebar.tsx     # Session history, persistence & renaming
    │           ├── ParamTableCard.tsx # Interactive slot-filling parameter form
    │           ├── MatchAlertsCard.tsx # Grounded impact report widget
    │           ├── HandoffCard.tsx # Human-in-the-loop Workbench focus handoff
    │           └── ShortcutPills.tsx # Context-gating quick action triggers
    ├── package.json
    └── vite.config.ts             # Vite config with API proxy to port 8000
```

---

## 📜 License

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**. See the [LICENSE](LICENSE) file for details.

### Commercial Licensing
If you are interested in commercial licensing or using this code under commercial terms, please reach out to [isaac@isaaclu.com](mailto:isaac@isaaclu.com) for licensing enquiries.

## 🏆 Using This for a Hackathon?

You're welcome to fork or build on top of Keystone for hackathons, demos, or personal projects. Just make sure to credit the original repo and author:

- Repo: [github.com/iz911/Resilient-Contracts-Agreements-and-Legal-Notes-Autobot](https://github.com/iz911/Resilient-Contracts-Agreements-and-Legal-Notes-Autobot)
- Author: [@iz911](https://github.com/iz911)

Please keep this attribution visible in your submission (README, slides, or credits page) alongside compliance with the AGPL-3.0 license above.
