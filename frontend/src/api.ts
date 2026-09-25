import type {
  Clause,
  Change,
  Match,
  Owner,
  ScanResult,
  Status,
  LabelCreate,
  Document,
  SourcesResponse,
  AutoLabelResponse,
  EmailPreview,
  NotifyResult,
} from "./types";

async function j<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${errorText}`);
  }
  return res.json() as Promise<T>;
}

const get = <T>(u: string) => fetch(u).then(j<T>);

const post = <T>(u: string, body?: unknown) =>
  fetch(u, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  }).then(j<T>);

export const api = {
  status: () => get<Status>("/api/status"),
  owners: () => get<Owner[]>("/api/owners"),
  clauses: (docId: number) => get<Clause[]>(`/api/clauses?document_id=${docId}`),
  documents: () => get<Document[]>("/api/documents"),
  sources: () => get<SourcesResponse>("/api/sources"),
  changes: () => get<Change[]>("/api/changes"),
  ingest: (body: {
    source: "paste" | "fixture" | "url" | "gazette";
    text?: string;
    title?: string;
    fixture_id?: string;
    url?: string;
    engine?: string;
    scan?: boolean;
  }) => post<ScanResult>("/api/changes/ingest", body),
  addLabel: (clauseId: number, body: LabelCreate) =>
    post<Clause>(`/api/clauses/${clauseId}/labels`, body),
  autoLabel: (clauseId: number, engine = "auto", persist = false) =>
    post<AutoLabelResponse>(`/api/clauses/${clauseId}/auto-label`, { engine, persist }),
  confirmLabel: (labelId: number) => post<Clause>(`/api/labels/${labelId}/confirm`),
  deleteLabel: (labelId: number) =>
    fetch(`/api/labels/${labelId}`, { method: "DELETE" }).then(j<{ ok: boolean }>),
  matches: (changeId?: number) =>
    get<Match[]>(`/api/matches${changeId ? `?change_id=${changeId}` : ""}`),
  rescan: (changeId: number, engine = "auto") =>
    post<ScanResult>(`/api/changes/${changeId}/scan?engine=${engine}`),
  setStatus: (id: number, status: string) =>
    post<Match>(`/api/matches/${id}/status`, { status }),
  emailPreview: (id: number) => get<EmailPreview>(`/api/matches/${id}/email-preview`),
  notify: (id: number) => post<NotifyResult>(`/api/matches/${id}/notify`),
  redline: (id: number) => post<Match>(`/api/matches/${id}/redline?engine=auto`),
  speech: (id: number) => get<{ text: string }>(`/api/matches/${id}/speech`),
  mode: () => get<import("./types").ModeResponse>("/api/mode"),
  setMode: (mode: "tutorial" | "workspace") =>
    post<import("./types").ModeResponse>("/api/mode", { mode }),

  graphStats: () => get<import("./types").GraphStats>("/api/graph/stats"),
  graphNeighbors: (nodeId: string) =>
    get<{ node: string; data: any; neighbors: import("./types").GraphNeighbor[] }>(
      `/api/graph/neighbors/${encodeURIComponent(nodeId)}`
    ),
  graphEdges: () => get<import("./types").GraphEdgeItem[]>("/api/graph/edges"),
  addGraphEdge: (body: {
    source_key: string;
    target_key: string;
    relation?: string;
    description?: string;
  }) => post<any>("/api/graph/edges", body),
  deleteGraphEdge: (id: number) =>
    fetch(`/api/graph/edges/${id}`, { method: "DELETE" }).then(j<{ ok: boolean }>),
  suggestGraphEdges: (body: { instrument: string; provisions: string[] }) =>
    post<{ suggestions: any[]; engine: string }>("/api/graph/edges/suggest", body),
  exportGraph: () =>
    post<{ exported_files: number; directory: string }>("/api/graph/export"),

  parsePreview: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetch("/api/documents/parse-preview", { method: "POST", body: form }).then(
      j<import("./types").ParsePreviewResponse>
    );
  },
  uploadDocument: (
    file: File,
    opts?: {
      title?: string;
      owner_id?: number;
      doc_type?: string;
      jurisdiction?: string;
      auto_label?: boolean;
      clauses_json?: string;
    }
  ) => {
    const form = new FormData();
    form.append("file", file);
    if (opts?.title) form.append("title", opts.title);
    if (opts?.owner_id) form.append("owner_id", String(opts.owner_id));
    if (opts?.doc_type) form.append("doc_type", opts.doc_type);
    if (opts?.jurisdiction) form.append("jurisdiction", opts.jurisdiction);
    if (opts?.auto_label) form.append("auto_label", "true");
    if (opts?.clauses_json) form.append("clauses_json", opts.clauses_json);
    return fetch("/api/documents/upload", { method: "POST", body: form }).then(
      j<Document>
    );
  },

  // Conversational Assistant API
  chatMessage: (body: {
    messages: import("./types").ChatMessage[];
    action_context?: string | null;
    engine?: string;
  }) => post<import("./types").ChatResponse>("/api/chat/message", body),

  executeChatAction: (body: {
    tool: string;
    parameters: Record<string, any>;
  }) => post<{ reply: string; widget?: import("./types").ChatWidget }>("/api/chat/execute-action", body),

  chatFaq: () => get<{ raw_guide: string; sections: any[] }>("/api/chat/faq"),
};

