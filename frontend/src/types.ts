export interface Owner {
  id: number;
  name: string;
  email: string;
  role: string;
}

export interface Label {
  id: number;
  clause_id: number;
  citation_type: "statute" | "subsidiary_legislation" | "case" | string;
  instrument: string;
  provision?: string;
  neutral_citation?: string;
  normalized_key: string;
  reliance_note?: string;
  baseline_text?: string;
  baseline_date?: string;
  catchwords: string[];
  method: string;
  confidence: number;
  confirmed: boolean;
  display: string;
}

export interface Clause {
  id: number;
  document_id: number;
  document_title: string;
  clause_ref: string;
  heading: string;
  text: string;
  order_index: number;
  owner: Owner | null;
  labels: Label[];
}

export interface Document {
  id: number;
  title: string;
  category?: string;
  jurisdiction?: string;
  version?: string;
  owner_id?: number;
  owner?: Owner | null;
  clauses: Clause[];
}

export interface Change {
  id: number;
  source: string;
  source_ref: string;
  title: string;
  published_date?: string;
  affected_type?: string;
  affected_instrument?: string;
  affected_provision?: string;
  normalized_keys: string[];
  catchwords: string[];
  summary: string;
  full_text: string;
  created_at?: string;
}

export interface Match {
  id: number;
  clause_id: number;
  change_id: number;
  label_id?: number | null;
  stage1_match_type: "exact_citation" | "fuzzy_topic" | string;
  stage1_key: string;
  material: boolean | null;
  severity: "high" | "medium" | "low" | "none" | string;
  reasoning: string;
  changed_excerpt: string;
  suggested_action: string;
  proposed_redline: string;
  verdict_method: string;
  status: "new" | "emailed" | "acknowledged" | "dismissed" | "applied" | string;
  created_at?: string;
  clause: {
    id: number;
    clause_ref: string;
    heading: string;
    text: string;
    document_title: string;
  } | null;
  label: Label | null;
  change: {
    id: number;
    title: string;
    source: string;
    source_ref: string;
    summary: string;
  } | null;
  owner: Owner | null;
}

export interface ScanResult {
  change: Change;
  matches: Match[];
  affected_clause_ids: number[];
  matched_clause_ids: number[];
}

export interface Status {
  app: string;
  llm: {
    tool1: { enabled: boolean; model: string | null; base_url: string };
    tool2: { enabled: boolean; model: string | null; base_url: string };
    tool3: { enabled: boolean; model: string | null; base_url: string };
    [key: string]: any;
  };
  citator?: { provider: string; error?: string | null };
  email_mode: string;
  counts: {
    documents: number;
    clauses: number;
    labels: number;
    changes: number;
    matches: number;
  };
}

export interface LabelCreate {
  citation_type: string;
  instrument: string;
  provision?: string;
  neutral_citation?: string;
  reliance_note?: string;
  baseline_text?: string;
  catchwords?: string[];
  confirmed?: boolean;
}

export interface LabelProposal {
  citation_type: string;
  instrument: string;
  provision?: string;
  neutral_citation?: string;
  normalized_key?: string;
  reliance_note?: string;
  baseline_text?: string;
  catchwords?: string[];
  confidence?: number;
  method?: string;
  display?: string;
}

export interface AutoLabelResponse {
  engine: string;
  proposals: LabelProposal[];
  persisted: boolean;
  clause: Clause;
}

export interface EmailPreview {
  to: string;
  to_name: string;
  from: string;
  subject: string;
  body_text: string;
  review_link: string;
}

export interface NotifyResult {
  result: {
    mode: string;
    to: string;
    subject: string;
    body_text: string;
    sent: boolean;
    error?: string | null;
  };
  match: Match;
}

export interface FixtureInfo {
  id: string;
  title: string;
  published_date: string;
  source_ref: string;
  /** The wording is written for the demo, not quoted from the gazette. */
  illustrative?: boolean;
}

export interface SourcesResponse {
  sources: string[];
  fixtures: FixtureInfo[];
}

export interface TutorialStep {
  id: string;
  title: string;
  instruction: string;
  target_component: string;
  completed: boolean;
}

export interface ModeResponse {
  mode: "tutorial" | "workspace";
  tutorial: { steps: TutorialStep[] } | null;
}

export interface GraphStats {
  nodes: number;
  edges: number;
  clauses: number;
  provisions: number;
  cases: number;
}

export interface GraphNeighbor {
  id: string;
  data: Record<string, any>;
  rel_out?: string;
  rel_in?: string;
  description?: string;
}

export interface GraphEdgeItem {
  id: number;
  source_key: string;
  target_key: string;
  relation: string;
  description: string;
  created_by: string;
  confirmed: boolean;
  created_at: string;
}

export interface ParsedClause {
  clause_ref: string;
  heading: string;
  text: string;
  order_index: number;
}

export interface ParsePreviewResponse {
  filename: string;
  clause_count: number;
  clauses: ParsedClause[];
}

// Conversational Assistant & Chat Types
export interface ParamField {
  key: string;
  label: string;
  value: any;
  type: "text" | "select" | "textarea" | "number" | "boolean";
  options?: { value: any; label: string }[];
  required?: boolean;
  placeholder?: string;
  help_text?: string;
}

export interface ParamTableWidget {
  type: "param_table";
  tool: string;
  title: string;
  description: string;
  fields: ParamField[];
  submit_label: string;
}

export interface HandoffWidget {
  type: "handoff";
  doc_id: number;
  doc_title: string;
  clause_id?: number;
  clause_ref?: string;
  button_label: string;
  message: string;
}

export interface MatchAlertItem {
  id: number;
  clause_ref?: string;
  document_title?: string;
  severity: string;
  stage1_key?: string;
  changed_excerpt?: string;
  reasoning?: string;
}

export interface MatchAlertsWidget {
  type: "match_alerts";
  change_title: string;
  total_matches: number;
  material_count: number;
  alerts: MatchAlertItem[];
  change_id?: number;
  scan_result?: ScanResult;
  /** A demo change: its wording is written for the demo, not quoted from the gazette. */
  illustrative?: boolean;
}

export type ChatWidget = ParamTableWidget | HandoffWidget | MatchAlertsWidget;

export interface ChatMessage {
  id?: string;
  role: "user" | "assistant" | "system";
  content: string;
  widget?: ChatWidget | null;
  timestamp?: string;
}

export interface ChatResponse {
  reply: string;
  intent: string;
  widget?: ChatWidget | null;
  suggested_action?: string;
}

export interface Conversation {
  id: string;
  title: string;
  messages: ChatMessage[];
  updated_at: string;
}

export type WorkbenchViewMode = "stepped" | "studio";
export type WorkflowStep = 1 | 2 | 3;

export interface AssistantDirective {
  message: string;
  step: WorkflowStep;
  targetClauseId?: number;
  targetDocTitle?: string;
}

