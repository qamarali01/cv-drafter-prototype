import { useLayoutEffect, useState } from "react";
import { AssistantBubble, UserBubble } from "./chat/ChatBubbles";
import { OutputHistory } from "./OutputHistory";
import type { GenerateInitialResponse } from "../types/api";

type Msg = { id: string; role: "assistant" | "user"; text: string };

type Props = {
  sessionId: string;
  files: string[];
  busy: boolean;
  lastGen: GenerateInitialResponse | null;
  onSubmitComment: (text: string) => Promise<GenerateInitialResponse>;
};

function uid() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function formatGenSummary(res: GenerateInitialResponse): string {
  const parts: string[] = [];
  if (res.output_filename) {
    parts.push(`Latest file: **${res.output_filename}**`);
  }
  if (res.revision_summary?.trim()) {
    parts.push(`**Revision**\n${res.revision_summary.trim()}`);
  }
  if (res.condensation_summary?.trim()) {
    parts.push(`**Condensation**\n${res.condensation_summary.trim()}`);
  }
  return parts.join("\n\n") || "Draft updated.";
}

function renderMarkdownLite(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    const m = part.match(/^\*\*(.+)\*\*$/);
    if (m) return <strong key={i}>{m[1]}</strong>;
    const lines = part.split("\n");
    return lines.map((line, j) => (
      <span key={`${i}-${j}`}>
        {j > 0 ? <br /> : null}
        {line}
      </span>
    ));
  });
}

export function RevisionChat({ sessionId, files, busy, lastGen, onSubmitComment }: Props) {
  const [thread, setThread] = useState<Msg[]>([
    {
      id: "draft-ready",
      role: "assistant",
      text: "Your first draft is ready. Download the Word file below, then tell me what to change — each message regenerates the CV.",
    },
  ]);
  const [initialBlurb, setInitialBlurb] = useState("");
  const [text, setText] = useState("");

  useLayoutEffect(() => {
    if (!lastGen || initialBlurb) return;
    setInitialBlurb(formatGenSummary(lastGen));
  }, [lastGen, initialBlurb]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const t = text.trim();
    if (!t || busy) return;
    setText("");
    setThread((m) => [...m, { id: uid(), role: "user", text: t }]);
    try {
      const res = await onSubmitComment(t);
      setThread((m) => [...m, { id: uid(), role: "assistant", text: formatGenSummary(res) }]);
    } catch {
      setThread((m) => [
        ...m,
        {
          id: uid(),
          role: "assistant",
          text: "Something went wrong applying that comment. Check the error banner and try again.",
        },
      ]);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      <div
        className="chat-scroll"
        style={{ flex: 1, minHeight: 0, paddingTop: 8, paddingBottom: 40 }}
      >
        {thread.map((msg) =>
          msg.role === "assistant" ? (
            <AssistantBubble key={msg.id}>
              <p style={{ margin: 0 }}>{renderMarkdownLite(msg.text)}</p>
              {msg.id === "draft-ready" && (
                <>
                  {initialBlurb ? (
                    <p style={{ margin: "12px 0 0", fontSize: 14, color: "var(--text-muted)", whiteSpace: "pre-wrap" }}>
                      {renderMarkdownLite(initialBlurb)}
                    </p>
                  ) : null}
                  <OutputHistory sessionId={sessionId} files={files} />
                </>
              )}
            </AssistantBubble>
          ) : (
            <UserBubble key={msg.id}>
              <p style={{ margin: 0 }}>{msg.text}</p>
            </UserBubble>
          ),
        )}
      </div>

      <div className="chat-composer-wrap" style={{ borderTop: "none", paddingTop: 0 }}>
        <div className="chat-composer">
          <span className="chat-composer-label">Message</span>
          <form onSubmit={(e) => void handleSubmit(e)}>
            <textarea
              className="input-dark"
              rows={3}
              placeholder="e.g. Shorten employment history and foreground the ADB solar project…"
              value={text}
              onChange={(e) => setText(e.target.value)}
              disabled={busy}
            />
            <div className="composer-actions" style={{ marginTop: 10 }}>
              <button type="submit" className="btn-primary" disabled={busy || !text.trim()}>
                {busy ? "Regenerating…" : "Send & regenerate"}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
