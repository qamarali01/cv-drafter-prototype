import type { ReactNode } from "react";

export function AssistantBubble({ children }: { children: ReactNode }) {
  return (
    <div className="chat-row chat-row-assistant">
      <div className="chat-avatar" aria-hidden>
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" />
        </svg>
      </div>
      <div className="chat-bubble chat-bubble-assistant">{children}</div>
    </div>
  );
}

export function UserBubble({ children }: { children: ReactNode }) {
  return (
    <div className="chat-row chat-row-user">
      <div className="chat-bubble chat-bubble-user">{children}</div>
    </div>
  );
}
