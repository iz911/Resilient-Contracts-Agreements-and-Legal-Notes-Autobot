import React, { useState } from "react";
import type { Conversation } from "../../types";

interface SidebarProps {
  conversations: Conversation[];
  activeId: string;
  onNewChat: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  onRenameConversation: (id: string, newTitle: string) => void;
  isCollapsed: boolean;
  onToggleCollapse: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  conversations,
  activeId,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  onRenameConversation,
  isCollapsed,
  onToggleCollapse,
}) => {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");

  const startEditing = (e: React.MouseEvent, conv: Conversation) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setEditTitle(conv.title || "New Chat");
  };

  const handleSaveRename = (id: string) => {
    if (editTitle.trim()) {
      onRenameConversation(id, editTitle.trim());
    }
    setEditingId(null);
  };

  const handleKeyDown = (e: React.KeyboardEvent, id: string) => {
    if (e.key === "Enter") {
      handleSaveRename(id);
    } else if (e.key === "Escape") {
      setEditingId(null);
    }
  };

  const formatTime = (dateString: string) => {
    try {
      const date = new Date(dateString);
      const now = new Date();
      const diffMs = now.getTime() - date.getTime();
      const diffMins = Math.floor(diffMs / 60000);
      const diffHours = Math.floor(diffMs / 3600000);

      if (isNaN(date.getTime())) return "";
      if (diffMins < 1) return "Just now";
      if (diffMins < 60) return `${diffMins}m ago`;
      if (diffHours < 24) return `${diffHours}h ago`;
      return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
    } catch {
      return "";
    }
  };

  return (
    <aside className={`chat-sidebar ${isCollapsed ? "collapsed" : ""}`}>
      <div className="sidebar-header">
        <button
          type="button"
          className="new-chat-btn"
          onClick={onNewChat}
          title="Start a brand new chat session"
        >
          <span className="plus-icon">＋</span>
          {!isCollapsed && <span>New Chat</span>}
        </button>

        <button
          type="button"
          className="sidebar-collapse-toggle-btn"
          onClick={onToggleCollapse}
          title={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? "»" : "«"}
        </button>
      </div>

      {!isCollapsed && (
        <div className="sidebar-conv-list">
          <div className="sidebar-section-title">Past Conversations</div>
          {conversations.length === 0 ? (
            <div className="empty-conv-notice">No conversation history yet.</div>
          ) : (
            conversations.map((conv) => {
              const isActive = conv.id === activeId;
              const isEditing = editingId === conv.id;

              return (
                <div
                  key={conv.id}
                  className={`conv-list-item ${isActive ? "active" : ""}`}
                  onClick={() => onSelectConversation(conv.id)}
                >
                  <span className="conv-item-icon">💬</span>

                  {isEditing ? (
                    <input
                      type="text"
                      className="conv-rename-input"
                      value={editTitle}
                      onChange={(e) => setEditTitle(e.target.value)}
                      onBlur={() => handleSaveRename(conv.id)}
                      onKeyDown={(e) => handleKeyDown(e, conv.id)}
                      onClick={(e) => e.stopPropagation()}
                      autoFocus
                    />
                  ) : (
                    <>
                      <div className="conv-title-text" title={conv.title}>
                        {conv.title || "New Chat"}
                      </div>
                      <span className="conv-timestamp">{formatTime(conv.updated_at)}</span>

                      <div className="conv-actions-group" onClick={(e) => e.stopPropagation()}>
                        <button
                          type="button"
                          className="conv-action-btn edit"
                          onClick={(e) => startEditing(e, conv)}
                          title="Rename Conversation"
                        >
                          ✎
                        </button>
                        <button
                          type="button"
                          className="conv-action-btn delete"
                          onClick={(e) => {
                            e.stopPropagation();
                            if (window.confirm("Delete this conversation permanently?")) {
                              onDeleteConversation(conv.id);
                            }
                          }}
                          title="Delete Conversation"
                        >
                          ✕
                        </button>
                      </div>
                    </>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {!isCollapsed && (
        <div className="sidebar-footer-tips">
          <div className="footer-tip-title">⚖ Human-in-the-Loop</div>
          <div className="footer-tip-text">
            Proposals and labels remain unconfirmed until partner sign-off in the Workbench.
          </div>
        </div>
      )}
    </aside>
  );
};
