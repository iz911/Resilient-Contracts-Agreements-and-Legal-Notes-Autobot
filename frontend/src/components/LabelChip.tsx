import React from "react";
import type { Label } from "../types";

interface Props {
  label: Label;
  onConfirm?: (id: number) => void;
  onDelete?: (id: number) => void;
  compact?: boolean;
}

export const LabelChip: React.FC<Props> = ({
  label,
  onConfirm,
  onDelete,
  compact = false,
}) => {
  return (
    <div className="label-chip">
      <div className="label-chip-header">
        <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          <span className="citation-type-pill">{label.citation_type}</span>
          <span className="label-citation">{label.display || `${label.instrument} ${label.provision || ""}`}</span>
        </div>
        <div>
          {label.confirmed ? (
            <span className="label-confirmed-tag" title="Confirmed by lawyer">
              ✓ Verified
            </span>
          ) : (
            <span className="label-unconfirmed-tag" title="Proposal needs confirmation">
              ⚠ Unconfirmed
            </span>
          )}
        </div>
      </div>

      {!compact && label.reliance_note && (
        <div className="label-reliance">{label.reliance_note}</div>
      )}

      {!compact && label.catchwords && label.catchwords.length > 0 && (
        <div className="label-catchwords">
          {label.catchwords.map((cw, i) => (
            <span key={i} className="catchword-pill">
              {cw}
            </span>
          ))}
        </div>
      )}

      {!compact && (!label.confirmed || onDelete) && (
        <div style={{ display: "flex", gap: "6px", marginTop: "4px", justifyContent: "flex-end" }}>
          {!label.confirmed && onConfirm && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onConfirm(label.id);
              }}
              style={{ fontSize: "0.7rem", padding: "2px 6px" }}
              className="btn-primary"
            >
              Confirm
            </button>
          )}
          {onDelete && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDelete(label.id);
              }}
              style={{ fontSize: "0.7rem", padding: "2px 6px" }}
              className="btn-danger"
            >
              Remove
            </button>
          )}
        </div>
      )}
    </div>
  );
};
