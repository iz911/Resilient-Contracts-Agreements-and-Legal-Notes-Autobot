import React, { useState, useEffect, useCallback } from "react";
import type {
  Clause,
  Document,
  FixtureInfo,
  Match,
  Owner,
  ScanResult,
  Status,
  EmailPreview,
  NotifyResult,
  TutorialStep,
  WorkbenchViewMode,
  WorkflowStep,
  AssistantDirective,
} from "./types";
import { api } from "./api";
import { StatusBar } from "./components/StatusBar";
import { DocumentLibrary } from "./components/DocumentLibrary";
import { ChangeConsole } from "./components/ChangeConsole";
import { AlertsPanel } from "./components/AlertsPanel";
import { LabelEditor } from "./components/LabelEditor";
import { EmailModal } from "./components/EmailModal";
import { RedlineModal } from "./components/RedlineModal";
import { TutorialOverlay } from "./components/TutorialOverlay";
import { DocumentUpload } from "./components/DocumentUpload";
import { GraphPanel } from "./components/GraphPanel";
import { ChatArea } from "./components/Chat/ChatArea";
import { WorkbenchStepper } from "./components/WorkbenchStepper";
import { NextBestActionBanner } from "./components/NextBestActionBanner";

export default function App() {
  const [activeTab, setActiveTab] = useState<"assistant" | "workbench">("assistant");
  const [workbenchMode, setWorkbenchMode] = useState<WorkbenchViewMode>(() => {
    const saved = localStorage.getItem("keystone_workbench_mode");
    return saved === "studio" || saved === "stepped" ? (saved as WorkbenchViewMode) : "stepped";
  });
  const [workflowStep, setWorkflowStep] = useState<WorkflowStep>(1);
  const [assistantDirective, setAssistantDirective] = useState<AssistantDirective | null>(null);
  const [highlightedClauseId, setHighlightedClauseId] = useState<number | null>(null);
  const [highlightedAlertsDeck, setHighlightedAlertsDeck] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const [statusLoading, setStatusLoading] = useState(false);
  const [owners, setOwners] = useState<Owner[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<number>(() => {
    const saved = localStorage.getItem("keystone_selected_doc_id");
    return saved ? Number(saved) : 2;
  });
  const [clauses, setClauses] = useState<Clause[]>([]);
  const [fixtures, setFixtures] = useState<FixtureInfo[]>([]);
  const [scan, setScan] = useState<ScanResult | null>(null);
  const [matches, setMatches] = useState<Match[]>([]);

  // Mode & Tutorial State
  const [appMode, setAppMode] = useState<"tutorial" | "workspace">("tutorial");
  const [tutorialSteps, setTutorialSteps] = useState<TutorialStep[]>([]);

  // Modals
  const [editingClause, setEditingClause] = useState<Clause | null>(null);
  const [emailModalMatch, setEmailModalMatch] = useState<Match | null>(null);
  const [emailPreview, setEmailPreview] = useState<EmailPreview | null>(null);
  const [notifyResult, setNotifyResult] = useState<NotifyResult | null>(null);
  const [sendingEmail, setSendingEmail] = useState(false);
  const [redlineModalMatch, setRedlineModalMatch] = useState<Match | null>(null);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [graphModalOpen, setGraphModalOpen] = useState(false);

  // Fetch status & mode
  const refreshStatus = useCallback(async () => {
    setStatusLoading(true);
    try {
      const [s, m] = await Promise.all([api.status(), api.mode()]);
      setStatus(s);
      setAppMode(m.mode);
      if (m.tutorial?.steps) {
        setTutorialSteps(m.tutorial.steps);
      }
    } catch (e) {
      console.error("Failed to fetch status or mode", e);
    } finally {
      setStatusLoading(false);
    }
  }, []);

  // Initial load
  useEffect(() => {
    refreshStatus();

    api.owners()
      .then(setOwners)
      .catch((e) => console.error("Failed to load owners", e));

    api.documents()
      .then((docs) => {
        setDocuments(docs);
        const saved = localStorage.getItem("keystone_selected_doc_id");
        const savedId = saved ? Number(saved) : null;
        if (savedId && docs.some((d) => d.id === savedId)) {
          setSelectedDocId(savedId);
        } else if (docs.length > 0 && !docs.some((d) => d.id === selectedDocId)) {
          setSelectedDocId(docs[0].id);
        }
      })
      .catch((e) => console.error("Failed to load documents", e));

    api.sources()
      .then((res) => {
        setFixtures(res.fixtures || []);
      })
      .catch((e) => console.error("Failed to load sources", e));
  }, [refreshStatus]);

  // Handle switching between Tutorial and Workspace modes
  const handleSwitchMode = async (newMode: "tutorial" | "workspace") => {
    try {
      const res = await api.setMode(newMode);
      setAppMode(res.mode);
      if (res.tutorial?.steps) {
        setTutorialSteps(res.tutorial.steps);
      }
      refreshStatus();
      const docs = await api.documents();
      setDocuments(docs);
      if (docs.length > 0) {
        setSelectedDocId(docs[0].id);
      }
    } catch (e) {
      console.error("Failed to switch mode", e);
    }
  };

  // Load clauses when selected document changes
  const loadClauses = useCallback(async (docId: number) => {
    try {
      const cls = await api.clauses(docId);
      setClauses(cls);
    } catch (e) {
      console.error("Failed to load clauses", e);
    }
  }, []);

  useEffect(() => {
    if (selectedDocId) {
      localStorage.setItem("keystone_selected_doc_id", String(selectedDocId));
      loadClauses(selectedDocId);
    }
  }, [selectedDocId, loadClauses]);

  // When a scan completes
  const handleScanComplete = (result: ScanResult) => {
    setScan(result);
    setMatches(result.matches);
    refreshStatus();

    if (workbenchMode === "stepped") {
      setWorkflowStep(3);
    }

    if (result.matches.length > 0) {
      // Find if current document has an impacted clause
      const currentDoc = documents.find((d) => d.id === selectedDocId);
      const hitInCurrentDoc = result.matches.find(
        (m) => m.clause && currentDoc && m.clause.document_title === currentDoc.title
      );

      if (hitInCurrentDoc && hitInCurrentDoc.clause) {
        setHighlightedClauseId(hitInCurrentDoc.clause.id);
      }
    }
  };

  const handleWorkbenchModeChange = (mode: WorkbenchViewMode) => {
    setWorkbenchMode(mode);
    localStorage.setItem("keystone_workbench_mode", mode);
  };

  const handleSelectStep = (step: WorkflowStep) => {
    setWorkflowStep(step);
    if (workbenchMode === "studio") {
      if (step === 1) {
        window.scrollTo({ top: 0, behavior: "smooth" });
      } else if (step === 2) {
        const el = document.querySelector(".console-pane");
        el?.scrollIntoView({ behavior: "smooth", block: "start" });
      } else if (step === 3) {
        const el = document.getElementById("alerts-deck-panel");
        el?.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
  };

  const handleSelectDocumentFromAlert = (docTitle: string, clauseId?: number) => {
    const target = documents.find((d) => d.title === docTitle);
    if (target) {
      setSelectedDocId(target.id);
      if (clauseId) {
        setHighlightedClauseId(clauseId);
      }
    }
  };

  const handleMatchStatusChanged = (updated: Match) => {
    setMatches((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
    if (scan) {
      setScan({
        ...scan,
        matches: scan.matches.map((m) => (m.id === updated.id ? updated : m)),
      });
    }
  };

  // Email handlers
  const handlePreviewEmail = async (match: Match) => {
    setEmailModalMatch(match);
    setNotifyResult(null);
    try {
      const preview = await api.emailPreview(match.id);
      setEmailPreview(preview);
    } catch (e) {
      console.error("Failed to preview email", e);
    }
  };

  const handleSendEmail = async (match: Match) => {
    setEmailModalMatch(match);
    setSendingEmail(true);
    try {
      const res = await api.notify(match.id);
      setNotifyResult(res);
      handleMatchStatusChanged(res.match);
    } catch (e) {
      console.error("Failed to send email", e);
    } finally {
      setSendingEmail(false);
    }
  };

  const handleConfirmLabelDirect = async (labelId: number) => {
    try {
      await api.confirmLabel(labelId);
      loadClauses(selectedDocId);
      refreshStatus();
    } catch (e) {
      console.error("Failed to confirm label", e);
    }
  };

  const handleHandoffToWorkbench = (docId: number, clauseId?: number) => {
    setSelectedDocId(docId);
    setActiveTab("workbench");
    setWorkflowStep(1);
    setHighlightedClauseId(clauseId ?? null);
    setHighlightedAlertsDeck(false);
    const targetDoc = documents.find((d) => d.id === docId);
    setAssistantDirective({
      message: `Audit candidate statutory labels generated for "${targetDoc ? targetDoc.title : "this template"}". Confirm anchors below to activate compliance monitoring.`,
      step: 1,
      targetClauseId: clauseId,
      targetDocTitle: targetDoc?.title,
    });
  };

  const handleOpenAlertsDeck = async (widget?: import("./types").MatchAlertsWidget) => {
    setActiveTab("workbench");
    setWorkflowStep(3);
    setHighlightedAlertsDeck(true);
    setAssistantDirective({
      message: `Reviewing impact findings for "${widget?.change_title || "scanned change"}". Read the quoted wording of the change and any proposed redlines below.`,
      step: 3,
    });

    if (widget?.scan_result) {
      handleScanComplete(widget.scan_result);
      return;
    }

    // Fallback: If widget was created prior to scan_result embedding
    try {
      if (widget?.change_id) {
        const res = await api.rescan(widget.change_id);
        handleScanComplete(res);
      } else {
        const allChanges = await api.changes();
        const targetChange = widget?.change_title
          ? allChanges.find(
              (c) =>
                c.title.toLowerCase().includes(widget.change_title.toLowerCase()) ||
                widget.change_title.toLowerCase().includes(c.title.toLowerCase())
            )
          : allChanges[0];
        if (targetChange) {
          const res = await api.rescan(targetChange.id);
          handleScanComplete(res);
        } else {
          const ms = await api.matches();
          if (ms.length > 0) {
            setMatches(ms);
            refreshStatus();
          }
        }
      }
    } catch (e) {
      console.error("Failed to hydrate scan for Alerts Deck handoff", e);
    }
  };

  const affectedSet = new Set(scan?.affected_clause_ids ?? []);
  const matchedSet = new Set(scan?.matched_clause_ids ?? []);

  const currentDoc = documents.find((d) => d.id === selectedDocId);
  const unconfirmedCount = clauses.reduce(
    (acc, c) => acc + c.labels.filter((l) => !l.confirmed).length,
    0
  );
  const verifiedCount = clauses.reduce(
    (acc, c) => acc + c.labels.filter((l) => l.confirmed).length,
    0
  );
  const firstUnconfirmedClause = clauses.find((c) =>
    c.labels.some((l) => !l.confirmed)
  );
  const hasScanRun = scan !== null || matches.length > 0;
  const materialAlertsCount = matches.filter((m) => m.material === true).length;
  const totalMatchesCount = matches.length;

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="brand-section">
          <div className="brand-title">⚖ KEYSTONE</div>
          <div className="brand-subtitle">Regulatory Resilience Engine</div>
        </div>

        {/* View Switcher: Assistant vs Workbench */}
        <div className="view-tab-group">
          <button
            type="button"
            className={`view-tab-btn ${activeTab === "assistant" ? "active" : ""}`}
            onClick={() => setActiveTab("assistant")}
            title="Conversational Assistant — simple path"
          >
            💬 Assistant
          </button>
          <button
            type="button"
            className={`view-tab-btn ${activeTab === "workbench" ? "active" : ""}`}
            onClick={() => setActiveTab("workbench")}
            title="Full Workbench — deep audit & verification"
          >
            🏛️ Workbench
          </button>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <button
            onClick={() => setGraphModalOpen(true)}
            className="btn-secondary"
            style={{ fontSize: "0.76rem", padding: "5px 10px", display: "flex", alignItems: "center", gap: "4px" }}
            title="Inspect 3-Layer Knowledge Graph & Ripple Traversal"
          >
            🕸️ Knowledge Graph
          </button>

          <StatusBar
            status={status}
            loading={statusLoading}
            onRefresh={refreshStatus}
          />
        </div>
      </header>

      {/* Tutorial / Mode Banner */}
      <TutorialOverlay
        steps={tutorialSteps}
        mode={appMode}
        onSwitchMode={handleSwitchMode}
      />

      {/* Main View: Assistant and Workbench (both stay mounted to preserve chat history & scroll position) */}
      <div style={{ display: activeTab === "assistant" ? "block" : "none", height: "calc(100vh - 120px)" }}>
        <ChatArea
          documents={documents}
          onHandoffToWorkbench={handleHandoffToWorkbench}
          onOpenWorkbench={handleOpenAlertsDeck}
        />
      </div>

      <div style={{ display: activeTab === "workbench" ? "block" : "none" }}>
        <div className="workbench-wrapper">
          {/* 3-Stage Pipeline Stepper Ribbon */}
          <WorkbenchStepper
            currentStep={workflowStep}
            onSelectStep={handleSelectStep}
            viewMode={workbenchMode}
            onChangeViewMode={handleWorkbenchModeChange}
            documentTitle={currentDoc?.title}
            verifiedCount={verifiedCount}
            unconfirmedCount={unconfirmedCount}
            totalClausesCount={clauses.length}
            activeFixtureTitle={scan?.change.title || fixtures[0]?.title}
            hasScanRun={hasScanRun}
            materialAlertsCount={materialAlertsCount}
            totalMatchesCount={totalMatchesCount}
          />

          {/* Dynamic Next Best Action Hero Bar */}
          <NextBestActionBanner
            assistantDirective={assistantDirective}
            onClearDirective={() => setAssistantDirective(null)}
            currentStep={workflowStep}
            onNavigateStep={handleSelectStep}
            documentTitle={currentDoc?.title || "Active Precedent"}
            unconfirmedLabelsCount={unconfirmedCount}
            firstUnconfirmedClauseId={firstUnconfirmedClause?.id}
            hasScanRun={hasScanRun}
            materialAlertsCount={materialAlertsCount}
            totalMatchesCount={totalMatchesCount}
            onFocusClause={(cId) => {
              setHighlightedClauseId(cId);
              setWorkflowStep(1);
            }}
          />

          {workbenchMode === "stepped" ? (
            <div className="stepped-content-container">
              {workflowStep === 1 && (
                <DocumentLibrary
                  documents={documents}
                  selectedDocId={selectedDocId}
                  onSelectDoc={setSelectedDocId}
                  clauses={clauses}
                  affectedClauseIds={affectedSet}
                  matchedClauseIds={matchedSet}
                  matches={matches}
                  onOpenLabelEditor={(c) => setEditingClause(c)}
                  onSelectMatch={() => handleSelectStep(3)}
                  onConfirmLabel={handleConfirmLabelDirect}
                  onOpenUpload={() => setUploadModalOpen(true)}
                  highlightedClauseId={highlightedClauseId}
                  onClearHighlight={() => setHighlightedClauseId(null)}
                  isSteppedMode={true}
                  onProceedToRadar={() => setWorkflowStep(2)}
                />
              )}

              {workflowStep === 2 && (
                <div className="stepped-panel-single">
                  <ChangeConsole
                    fixtures={fixtures}
                    onScanComplete={handleScanComplete}
                    isSteppedMode={true}
                    onBackToPrecedents={() => setWorkflowStep(1)}
                    onProceedToAlerts={() => setWorkflowStep(3)}
                  />
                </div>
              )}

              {workflowStep === 3 && (
                <div className="stepped-panel-single">
                  <AlertsPanel
                    matches={matches}
                    onStatusChanged={handleMatchStatusChanged}
                    onPreviewEmail={handlePreviewEmail}
                    onSendEmail={handleSendEmail}
                    onViewRedline={(m) => setRedlineModalMatch(m)}
                    isHighlighted={highlightedAlertsDeck}
                    onClearHighlight={() => setHighlightedAlertsDeck(false)}
                    currentDocTitle={currentDoc?.title}
                    onSelectDocument={handleSelectDocumentFromAlert}
                    isSteppedMode={true}
                    onBackToRadar={() => setWorkflowStep(2)}
                  />
                </div>
              )}
            </div>
          ) : (
            <main className="main-content">
              {/* Left Pane: Document & Citation Graph */}
              <DocumentLibrary
                documents={documents}
                selectedDocId={selectedDocId}
                onSelectDoc={setSelectedDocId}
                clauses={clauses}
                affectedClauseIds={affectedSet}
                matchedClauseIds={matchedSet}
                matches={matches}
                onOpenLabelEditor={(c) => setEditingClause(c)}
                onSelectMatch={() => handleSelectStep(3)}
                onConfirmLabel={handleConfirmLabelDirect}
                onOpenUpload={() => setUploadModalOpen(true)}
                highlightedClauseId={highlightedClauseId}
                onClearHighlight={() => setHighlightedClauseId(null)}
                isSteppedMode={false}
              />

              {/* Right Pane: Radar & Alerts Deck */}
              <div className="console-pane">
                <ChangeConsole
                  fixtures={fixtures}
                  onScanComplete={handleScanComplete}
                  isSteppedMode={false}
                />
                <AlertsPanel
                  matches={matches}
                  onStatusChanged={handleMatchStatusChanged}
                  onPreviewEmail={handlePreviewEmail}
                  onSendEmail={handleSendEmail}
                  onViewRedline={(m) => setRedlineModalMatch(m)}
                  isHighlighted={highlightedAlertsDeck}
                  onClearHighlight={() => setHighlightedAlertsDeck(false)}
                  currentDocTitle={currentDoc?.title}
                  onSelectDocument={handleSelectDocumentFromAlert}
                  isSteppedMode={false}
                />
              </div>
            </main>
          )}
        </div>
      </div>

      {/* Modals */}
      {uploadModalOpen && (
        <DocumentUpload
          owners={owners}
          onClose={() => setUploadModalOpen(false)}
          onUploaded={() => {
            api.documents().then((docs) => {
              setDocuments(docs);
              if (docs.length > 0) {
                const newestDoc = docs[docs.length - 1];
                setSelectedDocId(newestDoc.id);
                localStorage.setItem("keystone_selected_doc_id", String(newestDoc.id));
              }
            });
            refreshStatus();
          }}
        />
      )}

      {graphModalOpen && (
        <GraphPanel onClose={() => setGraphModalOpen(false)} />
      )}

      {editingClause && (
        <LabelEditor
          clause={editingClause}
          onClose={() => setEditingClause(null)}
          onUpdated={() => {
            loadClauses(selectedDocId);
            refreshStatus();
          }}
        />
      )}

      {emailModalMatch && (
        <EmailModal
          match={emailModalMatch}
          previewData={emailPreview}
          notifyResult={notifyResult}
          loading={sendingEmail}
          onClose={() => {
            setEmailModalMatch(null);
            setEmailPreview(null);
            setNotifyResult(null);
          }}
          onSend={() => handleSendEmail(emailModalMatch)}
        />
      )}

      {redlineModalMatch && (
        <RedlineModal
          match={redlineModalMatch}
          onClose={() => setRedlineModalMatch(null)}
          onApply={async (id) => {
            const updated = await api.setStatus(id, "applied");
            handleMatchStatusChanged(updated);
          }}
          onDismiss={async (id) => {
            const updated = await api.setStatus(id, "dismissed");
            handleMatchStatusChanged(updated);
          }}
        />
      )}
    </div>
  );
}

