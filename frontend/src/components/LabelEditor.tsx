import React, { useState } from "react";
import type { Clause, LabelCreate, LabelProposal } from "../types";
import { api } from "../api";
import { LabelChip } from "./LabelChip";

interface Props {
  clause: Clause;
  onClose: () => void;
  onUpdated: () => void;
}

export const LabelEditor: React.FC<Props> = ({ clause, onClose, onUpdated }) => {
  const [proposals, setProposals] = useState<LabelProposal[]>([]);
  const [engineUsed, setEngineUsed] = useState<string | null>(null);
  const [loadingAuto, setLoadingAuto] = useState(false);
  const [submittingManual, setSubmittingManual] = useState(false);
  const [hasScanned, setHasScanned] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fallbackReason, setFallbackReason] = useState<string | null>(null);

  // Manual form state
  const [instrument, setInstrument] = useState("");
  const [provision, setProvision] = useState("");
  const [citationType, setCitationType] = useState("statute");
  const [relianceNote, setRelianceNote] = useState("");
  const [catchwordsInput, setCatchwordsInput] = useState("");

  const handleAutoLabel = async () => {
    setLoadingAuto(true);
    setHasScanned(true);
    setError(null);
    setFallbackReason(null);
    try {
      const res = await api.autoLabel(clause.id, "auto", false);
      setProposals(res.proposals);
      setEngineUsed(res.engine);
      if ((res as any).fallback_reason) {
        setFallbackReason((res as any).fallback_reason);
      }
    } catch (err: any) {
      setError(err.message || "Failed to auto-label");
    } finally {
      setLoadingAuto(false);
    }
  };

  const handleAcceptProposal = async (prop: LabelProposal) => {
    try {
      const body: LabelCreate = {
        instrument: prop.instrument,
        provision: prop.provision,
        citation_type: prop.citation_type || "statute",
        reliance_note: prop.reliance_note,
        baseline_text: prop.baseline_text,
        catchwords: prop.catchwords || [],
        confirmed: true, // User manually accepted proposal
      };
      await api.addLabel(clause.id, body);
      setProposals((prev) => prev.filter((p) => p !== prop));
      onUpdated();
    } catch (err: any) {
      setError(err.message || "Failed to accept proposal");
    }
  };

  const handleManualAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!instrument.trim()) return;

    setSubmittingManual(true);
    setError(null);
    try {
      const catchwords = catchwordsInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);

      const body: LabelCreate = {
        instrument: instrument.trim(),
        provision: provision.trim() || undefined,
        citation_type: citationType,
        reliance_note: relianceNote.trim() || undefined,
        catchwords,
        confirmed: true,
      };
      await api.addLabel(clause.id, body);
      setInstrument("");
      setProvision("");
      setRelianceNote("");
      setCatchwordsInput("");
      onUpdated();
    } catch (err: any) {
      setError(err.message || "Failed to add label");
    } finally {
      setSubmittingManual(false);
    }
  };

  const handleConfirm = async (labelId: number) => {
    try {
      await api.confirmLabel(labelId);
      onUpdated();
    } catch (err: any) {
      setError(err.message || "Failed to confirm label");
    }
  };

  const handleDelete = async (labelId: number) => {
    try {
      await api.deleteLabel(labelId);
      onUpdated();
    } catch (err: any) {
      setError(err.message || "Failed to delete label");
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div className="modal-title">
              Label Clause {clause.clause_ref}: {clause.heading}
            </div>
            <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
              {clause.document_title}
            </div>
          </div>
          <button onClick={onClose} style={{ border: "none", fontSize: "1.1rem" }}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          {error && (
            <div style={{ background: "#fdf2f2", color: "#c0392b", padding: "8px 12px", borderRadius: "4px", fontSize: "0.8rem" }}>
              {error}
            </div>
          )}

          {/* Clause text */}
          <div style={{ background: "#f8f9fa", padding: "10px", borderRadius: "4px" }}>
            <div className="field-label" style={{ marginBottom: "4px" }}>Clause Body:</div>
            <div className="clause-body-text" style={{ fontSize: "0.85rem" }}>{clause.text}</div>
          </div>

          {/* Existing labels */}
          <div>
            <div className="field-label" style={{ marginBottom: "6px" }}>
              Confirmed & Active Labels ({clause.labels.length})
            </div>
            {clause.labels.length === 0 ? (
              <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", fontStyle: "italic" }}>
                No citations currently linked to this clause.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                {clause.labels.map((lbl) => (
                  <LabelChip
                    key={lbl.id}
                    label={lbl}
                    onConfirm={handleConfirm}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Auto-label Tool 1 */}
          <div style={{ borderTop: "1px solid var(--border-color)", paddingTop: "14px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
              <div>
                <div className="field-label">AI & Pattern Auto-Labeler</div>
                <div style={{ fontSize: "0.76rem", color: "var(--text-muted)" }}>
                  Scan text for statutory dependencies. <em>Nothing is applied without human confirmation.</em>
                </div>
              </div>
              <button
                onClick={handleAutoLabel}
                disabled={loadingAuto}
                className="btn-primary"
                style={{ fontSize: "0.78rem" }}
              >
                {loadingAuto ? "Scanning..." : "Auto-Label Clause"}
              </button>
            </div>

            {proposals.length > 0 && (
              <div style={{ background: "#f0f5ff", border: "1px solid #cce0fc", borderRadius: "4px", padding: "10px" }}>
                <div style={{ fontSize: "0.78rem", fontWeight: 600, color: "#1e3a8a", marginBottom: "6px" }}>
                  Proposed Citations (Engine: {engineUsed})
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                  {proposals.map((prop, idx) => (
                    <div
                      key={idx}
                      style={{
                        background: "#fff",
                        padding: "8px",
                        borderRadius: "4px",
                        border: "1px solid #d8dde6",
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                      }}
                    >
                      <div>
                        <div style={{ fontWeight: 600, fontSize: "0.8rem", color: "#191e24" }}>
                          {prop.display || `${prop.instrument} ${prop.provision || ""}`}
                        </div>
                        {prop.reliance_note && (
                          <div style={{ fontSize: "0.75rem", color: "#5e6673" }}>{prop.reliance_note}</div>
                        )}
                        <div style={{ fontSize: "0.7rem", color: "#8993a4" }}>
                          Confidence: {Math.round((prop.confidence || 0.8) * 100)}% · Method: {prop.method || "regex"}
                        </div>
                      </div>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          onClick={() => handleAcceptProposal(prop)}
                          className="btn-primary"
                          style={{ fontSize: "0.72rem", padding: "3px 8px" }}
                        >
                          Accept & Confirm
                        </button>
                        <button
                          onClick={() => setProposals((prev) => prev.filter((p) => p !== prop))}
                          style={{ fontSize: "0.72rem", padding: "3px 8px" }}
                        >
                          Dismiss
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {hasScanned && proposals.length === 0 && (
              <div style={{ background: "#fffbeb", border: "1px solid #fef3c7", borderRadius: "4px", padding: "10px", fontSize: "0.8rem", color: "#92400e" }}>
                <div style={{ fontWeight: 600, marginBottom: "4px" }}>
                  ℹ️ No citations detected by automated scan (Engine: {engineUsed || "regex"})
                </div>
                {fallbackReason && (
                  <div style={{ background: "#fef2f2", border: "1px solid #fecaca", borderRadius: "3px", padding: "6px 8px", marginBottom: "8px", color: "#991b1b", fontSize: "0.75rem" }}>
                    <strong>⚠️ AI Fallback Notice:</strong> The configured LLM encountered an issue ({fallbackReason}) so the scanner safely fell back to local regex pattern matching.
                  </div>
                )}
                <div style={{ color: "#78350f", lineHeight: "1.4" }}>
                  {engineUsed === "regex" ? (
                    <>
                      The <strong>deterministic regex engine</strong> looks for explicit statutory references (e.g. <em>"Section X of the Companies Act"</em>) or neutral case citations in the text. Because this clause does not quote an authority verbatim, no citations were found.
                      <div style={{ marginTop: "6px" }}>
                        <strong>Next steps:</strong>
                        <ul style={{ margin: "4px 0 0 16px", padding: 0 }}>
                          <li><strong>Manual Labeling (Recommended):</strong> Use the form below to enter the governing authority (e.g. <em>Personal Data Protection Act 2012</em> or <em>Coco v A N Clark</em>).</li>
                          <li><strong>AI Inference:</strong> Connect a local LLM (Ollama) or check your LLM configuration in <code>.env</code>.</li>
                        </ul>
                      </div>
                    </>
                  ) : (
                    <>The AI model did not identify any statutory or judicial dependencies in this clause text.</>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Manual Add Form */}
          <div style={{ borderTop: "1px solid var(--border-color)", paddingTop: "14px" }}>
            <div className="field-label" style={{ marginBottom: "8px" }}>Add Citation Manually</div>
            <form onSubmit={handleManualAdd} style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              <div style={{ display: "grid", gridTemplateColumns: "1.5fr 1fr 1fr", gap: "8px" }}>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Instrument (Act/Regulation)*</label>
                  <input
                    type="text"
                    placeholder="e.g. Companies Act 1967"
                    value={instrument}
                    onChange={(e) => setInstrument(e.target.value)}
                    required
                    style={{ width: "100%" }}
                  />
                </div>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Provision / Section</label>
                  <input
                    type="text"
                    placeholder="e.g. s 161"
                    value={provision}
                    onChange={(e) => setProvision(e.target.value)}
                    style={{ width: "100%" }}
                  />
                </div>
                <div>
                  <label style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Type</label>
                  <select
                    value={citationType}
                    onChange={(e) => setCitationType(e.target.value)}
                    style={{ width: "100%" }}
                  >
                    <option value="statute">Statute</option>
                    <option value="subsidiary_legislation">Subsidiary Leg.</option>
                    <option value="case">Case Citation</option>
                  </select>
                </div>
              </div>

              <div>
                <label style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Reliance Note (How/why clause depends on it)</label>
                <input
                  type="text"
                  placeholder="e.g. Prescribes directors' authority to issue shares"
                  value={relianceNote}
                  onChange={(e) => setRelianceNote(e.target.value)}
                  style={{ width: "100%" }}
                />
              </div>

              <div>
                <label style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Catchwords (comma separated)</label>
                <input
                  type="text"
                  placeholder="e.g. shares, allotment, directorship"
                  value={catchwordsInput}
                  onChange={(e) => setCatchwordsInput(e.target.value)}
                  style={{ width: "100%" }}
                />
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end" }}>
                <button type="submit" disabled={submittingManual || !instrument.trim()} className="btn-primary">
                  {submittingManual ? "Saving..." : "+ Add & Verify Label"}
                </button>
              </div>
            </form>
          </div>
        </div>

        <div className="modal-footer">
          <button onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};
