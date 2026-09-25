import React, { useEffect, useState } from "react";
import type { GraphEdgeItem, GraphStats } from "../types";
import { api } from "../api";

interface Props {
  onClose: () => void;
}

export const GraphPanel: React.FC<Props> = ({ onClose }) => {
  const [stats, setStats] = useState<GraphStats | null>(null);
  const [edges, setEdges] = useState<GraphEdgeItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [exportMessage, setExportMessage] = useState<string | null>(null);

  // Form for manual annotation (Priority: lawyer annotation per Question 1)
  const [sourceKey, setSourceKey] = useState("");
  const [targetKey, setTargetKey] = useState("");
  const [relation, setRelation] = useState("DEPENDS_ON_DEFINITION");
  const [description, setDescription] = useState("");

  const refreshData = async () => {
    setLoading(true);
    try {
      const [s, e] = await Promise.all([api.graphStats(), api.graphEdges()]);
      setStats(s);
      setEdges(e);
    } catch (err) {
      console.error("Failed to load graph data", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshData();
  }, []);

  const handleAddEdge = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!sourceKey.trim() || !targetKey.trim()) return;
    try {
      await api.addGraphEdge({
        source_key: sourceKey.trim(),
        target_key: targetKey.trim(),
        relation,
        description: description.trim(),
      });
      setSourceKey("");
      setTargetKey("");
      setDescription("");
      refreshData();
    } catch (err) {
      console.error("Failed to add edge", err);
    }
  };

  const handleDeleteEdge = async (id: number) => {
    try {
      await api.deleteGraphEdge(id);
      refreshData();
    } catch (err) {
      console.error("Failed to delete edge", err);
    }
  };

  const handleExportMarkdown = async () => {
    try {
      const res = await api.exportGraph();
      setExportMessage(`Exported ${res.exported_files} files to ${res.directory}`);
    } catch (err: any) {
      setExportMessage("Export failed: " + err.message);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: "780px" }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title">
            🕸️ Legal Knowledge Graph & Ripple Effect Inspector
          </div>
          <button onClick={onClose} style={{ border: "none", fontSize: "1.1rem", cursor: "pointer" }}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          {stats && (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: "8px", marginBottom: "14px" }}>
              <div className="metric-box">
                <div className="metric-val">{stats.nodes}</div>
                <div className="metric-lbl">Total Nodes</div>
              </div>
              <div className="metric-box">
                <div className="metric-val">{stats.edges}</div>
                <div className="metric-lbl">Dependency Edges</div>
              </div>
              <div className="metric-box">
                <div className="metric-val">{stats.clauses}</div>
                <div className="metric-lbl">Clauses</div>
              </div>
              <div className="metric-box">
                <div className="metric-val">{stats.provisions}</div>
                <div className="metric-lbl">Provisions</div>
              </div>
              <div className="metric-box">
                <div className="metric-val">{stats.cases}</div>
                <div className="metric-lbl">Case Law</div>
              </div>
            </div>
          )}

          <div style={{ background: "#f0f5ff", padding: "10px 14px", borderRadius: "4px", fontSize: "0.82rem", color: "#1e3a8a", marginBottom: "14px" }}>
            <strong>Multi-Hop Ripple Traversal:</strong> When a definition or section changes, Keystone walks the graph up to 3 hops to detect indirect clause dependencies that simple keyword search misses.
          </div>

          <div>
            <div className="field-label" style={{ marginBottom: "6px" }}>
              Annotate Provision Dependency (Lawyer Ground Truth)
            </div>
            <form onSubmit={handleAddEdge} style={{ display: "grid", gridTemplateColumns: "1.5fr 1.5fr 1fr", gap: "8px", marginBottom: "10px" }}>
              <input
                type="text"
                placeholder="Source: statute:act:s35"
                value={sourceKey}
                onChange={(e) => setSourceKey(e.target.value)}
                style={{ fontSize: "0.8rem" }}
              />
              <input
                type="text"
                placeholder="Target: statute:act:s2"
                value={targetKey}
                onChange={(e) => setTargetKey(e.target.value)}
                style={{ fontSize: "0.8rem" }}
              />
              <select value={relation} onChange={(e) => setRelation(e.target.value)} style={{ fontSize: "0.8rem" }}>
                <option value="DEPENDS_ON_DEFINITION">Definitional Link</option>
                <option value="CROSS_REFERENCES">Cross References</option>
                <option value="MODIFIES">Modifies</option>
              </select>
              <input
                type="text"
                placeholder="Description: e.g. s 35 salary threshold relies on definition of employee in s 2"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                style={{ gridColumn: "span 2", fontSize: "0.8rem" }}
              />
              <button type="submit" className="btn-primary" style={{ fontSize: "0.8rem" }}>
                + Add Edge
              </button>
            </form>
          </div>

          <div style={{ marginTop: "10px" }}>
            <div className="field-label" style={{ marginBottom: "6px" }}>
              Active Dependency Edges ({edges.length})
            </div>
            {edges.length === 0 ? (
              <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", fontStyle: "italic" }}>
                No custom edges annotated yet. Intra-act relations are linked automatically.
              </div>
            ) : (
              <div style={{ maxHeight: "180px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "6px" }}>
                {edges.map((e) => (
                  <div key={e.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "6px 10px", background: "#f8f9fa", borderRadius: "4px", border: "1px solid var(--border-color)", fontSize: "0.78rem" }}>
                    <div>
                      <code>{e.source_key}</code> &rarr; <strong>{e.relation}</strong> &rarr; <code>{e.target_key}</code>
                      {e.description && <div style={{ color: "var(--text-muted)", fontSize: "0.72rem" }}>{e.description}</div>}
                    </div>
                    <button onClick={() => handleDeleteEdge(e.id)} className="btn-ghost-sm" style={{ color: "#c0392b" }}>
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {exportMessage && (
            <div style={{ marginTop: "12px", background: "#d4edda", color: "#155724", padding: "8px 12px", borderRadius: "4px", fontSize: "0.8rem" }}>
              {exportMessage}
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button onClick={handleExportMarkdown}>
            📄 Export Graph to Markdown (Law-as-Code)
          </button>
          <button onClick={onClose} className="btn-primary">
            Close
          </button>
        </div>
      </div>
    </div>
  );
};
