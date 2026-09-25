import React, { useState } from "react";
import type { Owner, ParsedClause } from "../types";
import { api } from "../api";

interface Props {
  owners: Owner[];
  onClose: () => void;
  onUploaded: () => void;
}

export const DocumentUpload: React.FC<Props> = ({ owners, onClose, onUploaded }) => {
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [selectedOwnerId, setSelectedOwnerId] = useState<number | undefined>(
    owners.length > 0 ? owners[0].id : undefined
  );
  const [docType, setDocType] = useState("template");
  const [jurisdiction, setJurisdiction] = useState("Singapore");
  const [autoLabel, setAutoLabel] = useState(true);

  // Review step state
  const [stage, setStage] = useState<"select" | "reviewing" | "uploading">("select");
  const [previewClauses, setPreviewClauses] = useState<ParsedClause[]>([]);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      const f = e.target.files[0];
      setFile(f);
      if (!title) {
        setTitle(f.name.replace(/\.[^/.]+$/, "").replace(/[-_]/g, " "));
      }
    }
  };

  const handlePreviewParse = async () => {
    if (!file) return;
    setStage("uploading");
    setError(null);
    try {
      const res = await api.parsePreview(file);
      setPreviewClauses(res.clauses);
      setStage("reviewing");
    } catch (err: any) {
      setError(err.message || "Failed to parse document preview");
      setStage("select");
    }
  };

  const handleClauseChange = (idx: number, field: keyof ParsedClause, value: string) => {
    setPreviewClauses((prev) =>
      prev.map((c, i) => (i === idx ? { ...c, [field]: value } : c))
    );
  };

  const handleRemoveClause = (idx: number) => {
    setPreviewClauses((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleFinalSubmit = async () => {
    if (!file) return;
    setStage("uploading");
    setError(null);
    try {
      await api.uploadDocument(file, {
        title: title.trim() || file.name,
        owner_id: selectedOwnerId,
        doc_type: docType,
        jurisdiction: jurisdiction,
        auto_label: autoLabel,
        clauses_json: JSON.stringify(previewClauses),
      });
      onUploaded();
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to upload and persist document");
      setStage("reviewing");
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: "800px" }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title">
            {stage === "reviewing"
              ? "📋 Review & Correct Clause Boundaries (Human Gate)"
              : "📤 Upload Precedent Template (.docx / .pdf)"}
          </div>
          <button onClick={onClose} style={{ border: "none", fontSize: "1.1rem", cursor: "pointer" }}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          {error && (
            <div style={{ background: "#fdf2f2", color: "#c0392b", padding: "8px 12px", borderRadius: "4px", fontSize: "0.82rem", marginBottom: "10px" }}>
              {error}
            </div>
          )}

          {stage === "select" && (
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              <div style={{ border: "2px dashed var(--border-color)", padding: "24px", textAlign: "center", borderRadius: "6px" }}>
                <input
                  type="file"
                  id="doc-file-input"
                  accept=".docx,.pdf"
                  onChange={handleFileChange}
                  style={{ display: "none" }}
                />
                <label htmlFor="doc-file-input" className="btn-secondary" style={{ cursor: "pointer", display: "inline-block" }}>
                  Select .docx or .pdf Document
                </label>
                {file && (
                  <div style={{ marginTop: "8px", fontWeight: 600, color: "var(--accent-primary)" }}>
                    Selected: {file.name} ({(file.size / 1024).toFixed(1)} KB)
                  </div>
                )}
              </div>

              <div>
                <label className="field-label">Document Title</label>
                <input
                  type="text"
                  placeholder="e.g. Master Software License Agreement"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  style={{ width: "100%" }}
                />
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "10px" }}>
                <div>
                  <label className="field-label">Responsible Partner</label>
                  <select
                    value={selectedOwnerId}
                    onChange={(e) => setSelectedOwnerId(Number(e.target.value))}
                    style={{ width: "100%" }}
                  >
                    {owners.map((o) => (
                      <option key={o.id} value={o.id}>
                        {o.name} ({o.role})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="field-label">Document Type</label>
                  <select value={docType} onChange={(e) => setDocType(e.target.value)} style={{ width: "100%" }}>
                    <option value="template">Template</option>
                    <option value="contract">Executed Contract</option>
                    <option value="playbook">Negotiation Playbook</option>
                  </select>
                </div>
                <div>
                  <label className="field-label">Jurisdiction</label>
                  <input
                    type="text"
                    value={jurisdiction}
                    onChange={(e) => setJurisdiction(e.target.value)}
                    style={{ width: "100%" }}
                  />
                </div>
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: "8px", marginTop: "4px" }}>
                <input
                  type="checkbox"
                  id="auto-label-chk"
                  checked={autoLabel}
                  onChange={(e) => setAutoLabel(e.target.checked)}
                />
                <label htmlFor="auto-label-chk" style={{ fontSize: "0.82rem", color: "var(--text-main)" }}>
                  Auto-scan for contingent law labels via Tool 1 (leaves proposals unconfirmed)
                </label>
              </div>
            </div>
          )}

          {stage === "reviewing" && (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", background: "#f8f9fa", padding: "8px 12px", borderRadius: "4px" }}>
                Extracted <strong>{previewClauses.length} clause segments</strong> from <em>{file?.name}</em>.
                You can adjust clause numbers, headings, or remove noise headers before saving.
              </div>

              <div style={{ maxHeight: "360px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "10px" }}>
                {previewClauses.map((c, idx) => (
                  <div key={idx} style={{ border: "1px solid var(--border-color)", borderRadius: "4px", padding: "10px", background: "#fff" }}>
                    <div style={{ display: "flex", gap: "8px", marginBottom: "6px", alignItems: "center" }}>
                      <input
                        type="text"
                        style={{ width: "80px", fontWeight: 700 }}
                        value={c.clause_ref}
                        onChange={(e) => handleClauseChange(idx, "clause_ref", e.target.value)}
                        placeholder="Ref (e.g. 1.1)"
                      />
                      <input
                        type="text"
                        style={{ flex: 1, fontWeight: 600 }}
                        value={c.heading}
                        onChange={(e) => handleClauseChange(idx, "heading", e.target.value)}
                        placeholder="Clause Heading (e.g. Confidentiality)"
                      />
                      <button
                        onClick={() => handleRemoveClause(idx)}
                        className="btn-ghost-sm"
                        style={{ color: "#c0392b" }}
                        title="Delete this clause segment"
                      >
                        ✕ Remove
                      </button>
                    </div>
                    <textarea
                      rows={2}
                      value={c.text}
                      onChange={(e) => handleClauseChange(idx, "text", e.target.value)}
                      style={{ width: "100%", fontSize: "0.8rem", resize: "vertical" }}
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          {stage === "uploading" && (
            <div style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)" }}>
              Processing document with high-precision parsers...
            </div>
          )}
        </div>

        <div className="modal-footer">
          {stage === "reviewing" ? (
            <>
              <button onClick={() => setStage("select")}>← Back to File</button>
              <button onClick={handleFinalSubmit} className="btn-primary">
                ✓ Confirm & Import {previewClauses.length} Clauses
              </button>
            </>
          ) : (
            <>
              <button onClick={onClose}>Cancel</button>
              <button
                onClick={handlePreviewParse}
                disabled={!file || stage === "uploading"}
                className="btn-primary"
              >
                {stage === "uploading" ? "Parsing..." : "Preview & Review Clauses →"}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
