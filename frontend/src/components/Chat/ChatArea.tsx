import React, { useState, useRef, useEffect, useCallback } from "react";
import type { ChatMessage, ChatWidget, Conversation, Document, MatchAlertsWidget } from "../../types";
import { api } from "../../api";
import { ShortcutPills, SHORTCUT_ACTIONS, ShortcutAction } from "./ShortcutPills";
import { ParamTableCard } from "./ParamTableCard";
import { HandoffCard } from "./HandoffCard";
import { MatchAlertsCard } from "./MatchAlertsCard";
import { Sidebar } from "./Sidebar";

interface ChatAreaProps {
  documents: Document[];
  onHandoffToWorkbench: (docId: number, clauseId?: number) => void;
  onOpenWorkbench: (widget?: MatchAlertsWidget) => void;
}

const WELCOME_MSG: ChatMessage = {
  id: "msg-welcome",
  role: "assistant",
  content:
    "Welcome to **Keystone Conversational Assistant**.\n\n" +
    "I provide a streamlined, low-friction interface to anchor contract provisions to Singapore law, ingest regulatory updates, and audit template drift.\n\n" +
    "Click a quick action button below or ask me any question to get started!",
  timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
};

function loadStoredConversations(): { convs: Conversation[]; activeId: string } {
  try {
    const raw = localStorage.getItem("keystone_chat_conversations");
    const active = localStorage.getItem("keystone_active_conv_id");
    if (raw) {
      const parsed: Conversation[] = JSON.parse(raw);
      if (Array.isArray(parsed) && parsed.length > 0) {
        const activeId = active && parsed.some((c) => c.id === active) ? active : parsed[0].id;
        return { convs: parsed, activeId };
      }
    }
  } catch (e) {
    console.error("Failed to load stored conversations", e);
  }
  const defaultConv: Conversation = {
    id: `conv-${Date.now()}`,
    title: "New Chat",
    messages: [WELCOME_MSG],
    updated_at: new Date().toISOString(),
  };
  return { convs: [defaultConv], activeId: defaultConv.id };
}

export const ChatArea: React.FC<ChatAreaProps> = ({
  documents,
  onHandoffToWorkbench,
  onOpenWorkbench,
}) => {
  const [conversations, setConversations] = useState<Conversation[]>(() => {
    return loadStoredConversations().convs;
  });
  const [activeConvId, setActiveConvId] = useState<string>(() => {
    return loadStoredConversations().activeId;
  });
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);

  const [input, setInput] = useState("");
  const [activeAction, setActiveAction] = useState<ShortcutAction | null>(null);
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Active conversation object
  const activeConv = conversations.find((c) => c.id === activeConvId) || conversations[0];
  const messages = activeConv ? activeConv.messages : [WELCOME_MSG];

  // Persist conversations to localStorage
  useEffect(() => {
    try {
      localStorage.setItem("keystone_chat_conversations", JSON.stringify(conversations));
      localStorage.setItem("keystone_active_conv_id", activeConvId);
    } catch (e) {
      console.error("Failed to persist conversations", e);
    }
  }, [conversations, activeConvId]);

  // Auto-scroll to bottom on message update
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const updateActiveConvMessages = useCallback((updater: (prevMsgs: ChatMessage[]) => ChatMessage[]) => {
    setConversations((prevConvs) =>
      prevConvs.map((c) => {
        if (c.id !== activeConvId) return c;
        const newMsgs = updater(c.messages);
        // Auto-generate title from first user message if still default
        let newTitle = c.title;
        if (c.title === "New Chat" || !c.title) {
          const firstUserMsg = newMsgs.find((m) => m.role === "user");
          if (firstUserMsg) {
            newTitle = firstUserMsg.content.replace(/^\[.*?\]\s*/, "").slice(0, 32) || "Chat Session";
          }
        }
        return {
          ...c,
          title: newTitle,
          messages: newMsgs,
          updated_at: new Date().toISOString(),
        };
      })
    );
  }, [activeConvId]);

  const handleNewChat = () => {
    const newConv: Conversation = {
      id: `conv-${Date.now()}`,
      title: "New Chat",
      messages: [WELCOME_MSG],
      updated_at: new Date().toISOString(),
    };
    setConversations((prev) => [newConv, ...prev]);
    setActiveConvId(newConv.id);
    setInput("");
    setActiveAction(null);
  };

  const handleDeleteConversation = (id: string) => {
    setConversations((prev) => {
      const remaining = prev.filter((c) => c.id !== id);
      if (remaining.length === 0) {
        const fresh: Conversation = {
          id: `conv-${Date.now()}`,
          title: "New Chat",
          messages: [WELCOME_MSG],
          updated_at: new Date().toISOString(),
        };
        setActiveConvId(fresh.id);
        return [fresh];
      }
      if (id === activeConvId) {
        setActiveConvId(remaining[0].id);
      }
      return remaining;
    });
  };

  const handleRenameConversation = (id: string, newTitle: string) => {
    setConversations((prev) =>
      prev.map((c) => (c.id === id ? { ...c, title: newTitle, updated_at: new Date().toISOString() } : c))
    );
  };

  const handleSelectAction = (action: ShortcutAction) => {
    setActiveAction(action);
    if (!input.trim()) {
      setInput(action.contextPrompt);
    }
    textareaRef.current?.focus();
  };

  const handleClearAction = () => {
    setActiveAction(null);
  };

  const handleSendMessage = async (textToSend?: string) => {
    const text = (textToSend ?? input).trim();
    if (!text || loading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: activeAction ? `[${activeAction.label}] ${text}` : text,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    const newHistory = [...messages, userMsg];
    updateActiveConvMessages(() => newHistory);
    setInput("");
    const actionContext = activeAction?.id;
    setActiveAction(null);
    setLoading(true);

    try {
      const res = await api.chatMessage({
        messages: newHistory,
        action_context: actionContext,
        engine: "auto",
      });

      const assistantMsg: ChatMessage = {
        id: `asst-${Date.now()}`,
        role: "assistant",
        content: res.reply,
        widget: res.widget,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };

      updateActiveConvMessages((prev) => [...prev, assistantMsg]);
    } catch (e: any) {
      console.error("Chat API error", e);
      const errorMsg: ChatMessage = {
        id: `err-${Date.now()}`,
        role: "assistant",
        content: `⚠️ **Error communicating with assistant:** ${e.message || "Failed to reach server."}`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      updateActiveConvMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleConfirmWidgetAction = async (tool: string, parameters: Record<string, any>) => {
    try {
      const res = await api.executeChatAction({ tool, parameters });
      const executionResultMsg: ChatMessage = {
        id: `exec-${Date.now()}`,
        role: "assistant",
        content: res.reply,
        widget: res.widget,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      updateActiveConvMessages((prev) => [...prev, executionResultMsg]);
    } catch (e: any) {
      console.error("Execute action error", e);
      throw e;
    }
  };

  return (
    <div className="chat-layout-wrapper">
      {/* Conversation History Sidebar */}
      <Sidebar
        conversations={conversations}
        activeId={activeConvId}
        onNewChat={handleNewChat}
        onSelectConversation={(id) => setActiveConvId(id)}
        onDeleteConversation={handleDeleteConversation}
        onRenameConversation={handleRenameConversation}
        isCollapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
      />

      {/* Main Chat Workspace */}
      <div className="chat-container">
        {/* Messages Scroll Area */}
        <div className="chat-messages-scroll">
          <div className="chat-messages-inner">
            {messages.map((m) => {
              const isUser = m.role === "user";
              return (
                <div key={m.id} className={`chat-bubble-row ${isUser ? "user" : "assistant"}`}>
                  <div className="chat-avatar">{isUser ? "👤" : "⚖️"}</div>
                  <div className="chat-bubble-content-box">
                    <div className="chat-bubble-header">
                      <span className="chat-sender-name">
                        {isUser ? "You" : "Keystone Assistant"}
                      </span>
                      {m.timestamp && <span className="chat-timestamp">{m.timestamp}</span>}
                    </div>

                    <div className="chat-bubble-text">
                      {m.content.split("\n\n").map((para, i) => (
                        <p key={i} style={{ marginBottom: i < m.content.split("\n\n").length - 1 ? "8px" : 0 }}>
                          {para.split("\n").map((line, j) => (
                            <React.Fragment key={j}>
                              {line}
                              {j < para.split("\n").length - 1 && <br />}
                            </React.Fragment>
                          ))}
                        </p>
                      ))}
                    </div>

                    {/* Dynamic Widgets */}
                    {m.widget && m.widget.type === "param_table" && (
                      <ParamTableCard
                        widget={m.widget as any}
                        onConfirm={handleConfirmWidgetAction}
                      />
                    )}

                    {m.widget && m.widget.type === "handoff" && (
                      <HandoffCard
                        widget={m.widget as any}
                        onHandoff={onHandoffToWorkbench}
                      />
                    )}

                    {m.widget && m.widget.type === "match_alerts" && (
                      <MatchAlertsCard
                        widget={m.widget as any}
                        onOpenWorkbench={onOpenWorkbench}
                      />
                    )}
                  </div>
                </div>
              );
            })}

            {loading && (
              <div className="chat-bubble-row assistant">
                <div className="chat-avatar">⚖️</div>
                <div className="chat-bubble-content-box">
                  <div className="typing-indicator">
                    <span className="typing-dot" />
                    <span className="typing-dot" />
                    <span className="typing-dot" />
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input Panel with Shortcut Pills */}
        <div className="chat-input-panel">
          <ShortcutPills
            activeAction={activeAction}
            onSelectAction={handleSelectAction}
            onClearAction={handleClearAction}
          />

          <div className="chat-input-wrapper">
            {activeAction && (
              <div className="chat-active-action-badge">
                <span className="badge-icon">{activeAction.icon}</span>
                <span className="badge-label">{activeAction.label}</span>
                <button
                  type="button"
                  className="badge-remove-btn"
                  onClick={handleClearAction}
                  title="Cancel action filter"
                >
                  ✕
                </button>
              </div>
            )}

            <textarea
              ref={textareaRef}
              className="chat-textarea"
              rows={2}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                activeAction
                  ? `Provide details for ${activeAction.label}...`
                  : "Type your query, contract clause, or question here (Press Enter to send)..."
              }
              disabled={loading}
            />

            <button
              type="button"
              className="chat-send-btn"
              disabled={!input.trim() || loading}
              onClick={() => handleSendMessage()}
              title="Send Message (Enter)"
            >
              <svg
                viewBox="0 0 24 24"
                width="18"
                height="18"
                stroke="currentColor"
                strokeWidth="2"
                fill="none"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <line x1="22" y1="2" x2="11" y2="13" />
                <polygon points="22 2 15 22 11 13 2 9 22 2" />
              </svg>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
