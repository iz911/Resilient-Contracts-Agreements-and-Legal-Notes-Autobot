import React, { useState } from "react";
import type { FixtureInfo, ScanResult } from "../types";
import { api } from "../api";

interface Props {
  fixtures: FixtureInfo[];
  onScanComplete: (result: ScanResult) => void;
  isSteppedMode?: boolean;
  onBackToPrecedents?: () => void;
  onProceedToAlerts?: () => void;
}

// The backend appends citator notes to a ruling's summary under these headings (tool2_judicial_watch.py).
const citatorNotes = (summary: string): string => {
  const starts = ["Case Law Treatment Detected:", "Later judgments citing these cases"]
    .map((heading) => summary.indexOf(`\n\n${heading}`))
    .filter((i) => i >= 0);
  return starts.length > 0 ? summary.slice(Math.min(...starts)).trim() : "";
};

export const ChangeConsole: React.FC<Props> = ({
  fixtures,
  onScanComplete,
  isSteppedMode = false,
  onBackToPrecedents,
  onProceedToAlerts,
}) => {
  const [tab, setTab] = useState<"fixture" | "paste" | "judgment" | "url">("fixture");
  const [selectedFixtureId, setSelectedFixtureId] = useState<string>(
    fixtures.length > 0 ? fixtures[0].id : "gst-2024"
  );
  const [pasteText, setPasteText] = useState("");
  const [pasteTitle, setPasteTitle] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastScanResult, setLastScanResult] = useState<ScanResult | null>(null);
  const [showRawText, setShowRawText] = useState(false);

  // Sync fixture default when fixtures load
  React.useEffect(() => {
    if (fixtures.length > 0 && !selectedFixtureId) {
      setSelectedFixtureId(fixtures[0].id);
    }
  }, [fixtures, selectedFixtureId]);

  const [scanStep, setScanStep] = useState<number>(0);

  const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

  const handleScan = async () => {
    setLoading(true);
    setScanStep(1);
    setError(null);
    try {
      let ingestPromise: Promise<ScanResult>;
      if (tab === "fixture") {
        ingestPromise = api.ingest({
          source: "fixture",
          fixture_id: selectedFixtureId,
        });
      } else if (tab === "paste") {
        if (!pasteText.trim()) {
          throw new Error("Please enter regulatory change text to scan.");
        }
        ingestPromise = api.ingest({
          source: "paste",
          text: pasteText.trim(),
          title: pasteTitle.trim() || undefined,
        });
      } else if (tab === "judgment") {
        if (!pasteText.trim()) {
          throw new Error("Please enter court judgment text or ruling summary.");
        }
        ingestPromise = api.ingest({
          source: "judgment" as any,
          text: pasteText.trim(),
          title: pasteTitle.trim() || undefined,
        });
      } else {
        if (!urlInput.trim()) {
          throw new Error("Please enter a valid URL.");
        }
        ingestPromise = api.ingest({
          source: "url",
          url: urlInput.trim(),
        });
      }

      // Stepped progress animation so users see active graph traversal & materiality checks
      await sleep(250);
      setScanStep(2);
      await sleep(250);
      setScanStep(3);

      const [result] = await Promise.all([ingestPromise, sleep(250)]);
      setLastScanResult(result);
      onScanComplete(result);
    } catch (err: any) {
      setError(err.message || "Failed to scan regulatory change.");
    } finally {
      setLoading(false);
      setScanStep(0);
    }
  };

  const scrollToAlertsDeck = () => {
    const el = document.getElementById("alerts-deck-panel");
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
      el.classList.add("alerts-deck-highlighted");
      setTimeout(() => {
        el.classList.remove("alerts-deck-highlighted");
      }, 2500);
    }
  };

  const caseNotes = lastScanResult?.change.source === "judgment" ? citatorNotes(lastScanResult.change.summary || "") : "";
  const selectedFixture = fixtures.find((f) => f.id === selectedFixtureId);

  return (
    <div className="pane-card">
      <div className="pane-header">
        <div className="pane-title" style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
          <span className="tool-badge-pill tool-pill-purple">Tool ②</span>
          <span>Regulatory Radar</span>
          <span className="tool-subtitle-tag">Ingest Singapore gazettes, circulars & rulings</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          <span className="tool-io-badge" title="Input formats">
            📥 Ingest: Gazette / Circular / Ruling
          </span>
        </div>
      </div>

      <div className="tabs-nav">
        <button
          className={`tab-btn ${tab === "fixture" ? "active" : ""}`}
          onClick={() => setTab("fixture")}
        >
          Preset Changes
        </button>
        <button
          className={`tab-btn ${tab === "paste" ? "active" : ""}`}
          onClick={() => setTab("paste")}
        >
          Statutory Gazette
        </button>
        <button
          className={`tab-btn ${tab === "judgment" ? "active" : ""}`}
          onClick={() => setTab("judgment")}
        >
          ⚖ Judicial Ruling
        </button>
        <button
          className={`tab-btn ${tab === "url" ? "active" : ""}`}
          onClick={() => setTab("url")}
        >
          URL
        </button>
      </div>

      <div className="console-body">
        {error && (
          <div style={{ background: "#fdf2f2", color: "#c0392b", padding: "8px 12px", borderRadius: "4px", fontSize: "0.8rem" }}>
            {error}
          </div>
        )}

        {tab === "fixture" && (
          <div className="fixture-selector">
            <label className="field-label" htmlFor="fixture-select">Select a Demo Change:</label>
            <select
              id="fixture-select"
              value={selectedFixtureId}
              onChange={(e) => setSelectedFixtureId(e.target.value)}
              style={{ fontWeight: 600, color: "var(--accent-primary)" }}
            >
              {fixtures.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.title} ({f.published_date})
                </option>
              ))}
            </select>

            {selectedFixture && (
              <div className="fixture-meta-box">
                <div><strong>Source Ref:</strong> {selectedFixture.source_ref}</div>
                <div><strong>Published:</strong> {selectedFixture.published_date}</div>
                {selectedFixture.illustrative && (
                  <div style={{ marginTop: "4px", fontStyle: "italic" }}>
                    Illustrative: the wording of each demo change is written for the demo, not quoted from the gazette.
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {tab === "paste" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <input
              type="text"
              placeholder="Title / Source Ref (e.g. MAS Notice 626 / Employment Act Amendment)"
              value={pasteTitle}
              onChange={(e) => setPasteTitle(e.target.value)}
            />
            <textarea
              rows={4}
              placeholder="Paste gazette notification, circular, statutory amendment text here..."
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
              style={{ resize: "vertical" }}
            />
          </div>
        )}

        {tab === "judgment" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <input
              type="text"
              placeholder="Neutral Citation / Case Title (e.g. [2025] SGCA 12 / Lim v Tan)"
              value={pasteTitle}
              onChange={(e) => setPasteTitle(e.target.value)}
            />
            <textarea
              rows={4}
              placeholder="Paste court ruling excerpt, case treatment summary, or judicial interpretation..."
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
              style={{ resize: "vertical" }}
            />
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              Judicial Watch: scans for overruled/distinguished precedents and statutory provisions construed by the courts.
            </div>
          </div>
        )}

        {tab === "url" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            <input
              type="url"
              placeholder="https://sso.agc.gov.sg/Act/... or law watch circular"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
            />
            <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
              Fetches and parses public regulatory text. For live demos, fixtures are recommended.
            </div>
          </div>
        )}

        <button
          onClick={handleScan}
          disabled={loading}
          className="btn-primary"
          style={{ width: "100%", padding: "9px 14px", fontSize: "0.9rem", fontWeight: 600 }}
        >
          {loading ? "Analyzing Impact on Citation Graph..." : "⚡ Scan Templates for Impact"}
        </button>

        {loading && (
          <div className="scanning-progress-banner">
            <div className="scanning-spinner-row">
              <span className="scanning-spinner"></span>
              <strong style={{ fontSize: "0.82rem", color: "var(--accent-primary)" }}>
                {scanStep === 1 && "🔍 Step 1/3: Extracting citations, neutral keys & legal terms..."}
                {scanStep === 2 && "🕸️ Step 2/3: Traversing Legal Contingency Graph & ripple paths..."}
                {scanStep === 3 && "⚖️ Step 3/3: Evaluating clause materiality & grounding excerpts..."}
              </strong>
            </div>
            <div className="scanning-progress-bar">
              <div
                className="scanning-progress-fill"
                style={{ width: `${(scanStep / 3) * 100}%` }}
              />
            </div>
          </div>
        )}

        {lastScanResult && !loading && (
          <div className="scan-diagnostic-card">
            <div className="scan-diagnostic-header">
              <div>
                <div style={{ fontSize: "0.84rem", fontWeight: 700, color: "#1e3a8a" }}>
                  Audit Complete: <em>{lastScanResult.change.title}</em>
                </div>
                <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "2px" }}>
                  {lastScanResult.affected_clause_ids.length > 0 ? (
                    <span style={{ color: "var(--severity-high)", fontWeight: 700 }}>
                      🚨 {lastScanResult.affected_clause_ids.length} clause(s) flagged for partner review across templates.
                    </span>
                  ) : (
                    <span style={{ color: "#166534", fontWeight: 600 }}>
                      ✓ 0 material conflicts detected across active templates.
                    </span>
                  )}
                </div>
              </div>

              {lastScanResult.affected_clause_ids.length > 0 && (
                <button
                  onClick={scrollToAlertsDeck}
                  className="view-alerts-deck-btn"
                  title="Scroll to Alerts Deck"
                >
                  ⚡ View Flagged Clauses in Alerts Deck &rarr;
                </button>
              )}
            </div>

            {/* Diagnostic Details Box */}
            <div className="diagnostic-meta-box">
              <div className="diagnostic-meta-row">
                <strong>Source:</strong>
                <span>
                  {lastScanResult.change.source === "judgment"
                    ? "⚖ Court Precedent / Judicial Ruling"
                    : lastScanResult.change.source === "fixture"
                    ? "🧪 Demo Change (illustrative wording)"
                    : "📜 Regulatory Gazette / Circular"}
                </span>
              </div>
              {lastScanResult.change.normalized_keys && lastScanResult.change.normalized_keys.length > 0 && (
                <div className="diagnostic-meta-row">
                  <strong>Normalized Keys:</strong>
                  <span>{lastScanResult.change.normalized_keys.join(", ")}</span>
                </div>
              )}
              {lastScanResult.change.catchwords && lastScanResult.change.catchwords.length > 0 && (
                <div className="diagnostic-meta-row" style={{ alignItems: "center", flexWrap: "wrap" }}>
                  <strong>Extracted Terms:</strong>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "4px" }}>
                    {lastScanResult.change.catchwords.map((w: string, idx: number) => (
                      <span key={idx} className="diagnostic-badge-pill">
                        {w}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {caseNotes && (
                <div style={{ whiteSpace: "pre-line", overflowWrap: "anywhere", marginTop: "4px", borderTop: "1px dashed #e2e8f0", paddingTop: "4px" }}>
                  {caseNotes}
                </div>
              )}
              {lastScanResult.affected_clause_ids.length === 0 && (
                <div style={{ fontSize: "0.74rem", color: "#64748b", marginTop: "4px", borderTop: "1px dashed #e2e8f0", paddingTop: "4px" }}>
                  💡 <em>Note: No active clauses or contingency graph nodes collided with this provision. If you recently uploaded a contract, verify that its clauses are anchored with Tool 1 in the Document Library.</em>
                </div>
              )}
            </div>

            <div style={{ marginTop: "4px" }}>
              <button
                onClick={() => setShowRawText(!showRawText)}
                style={{ fontSize: "0.72rem", padding: "3px 8px", background: "#f1f5f9", border: "1px solid #cbd5e1", borderRadius: "4px", cursor: "pointer" }}
              >
                {showRawText ? "Hide Source Excerpt ▲" : "View Source Text Excerpt ▼"}
              </button>
            </div>

            {showRawText && (
              <div
                style={{
                  marginTop: "6px",
                  background: "#f8f9fa",
                  border: "1px solid #e2e4e8",
                  borderRadius: "4px",
                  padding: "8px",
                  fontSize: "0.76rem",
                  fontFamily: "var(--font-serif)",
                  lineHeight: "1.4",
                  maxHeight: "150px",
                  overflowY: "auto",
                }}
              >
                {lastScanResult.change.source === "fixture" && (
                  <div style={{ fontFamily: "var(--font-sans)", fontSize: "0.7rem", fontWeight: 700, textTransform: "uppercase", color: "#6c757d", marginBottom: "4px" }}>
                    Illustrative wording, written for the demo
                  </div>
                )}
                {lastScanResult.change.full_text}
              </div>
            )}
          </div>
        )}

        {isSteppedMode && (
          <div className="stepped-nav-footer" style={{ marginTop: "20px" }}>
            {onBackToPrecedents && (
              <button
                type="button"
                className="btn-stepped-prev"
                onClick={onBackToPrecedents}
              >
                ← Back to Tool ①: Precedents
              </button>
            )}
            {onProceedToAlerts && (
              <button
                type="button"
                className="btn-stepped-next"
                onClick={onProceedToAlerts}
              >
                Proceed to Tool ③: Alerts Deck →
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
