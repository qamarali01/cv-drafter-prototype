import { useCallback, useEffect, useRef, useState } from "react";
import { AssistantBubble, UserBubble } from "./chat/ChatBubbles";
import { FORMAT_OPTIONS } from "../config/wizardQuestions";

const ASSISTANT_PROMPTS: string[] = [
  "Welcome. To begin, upload your source CV as a **Word document (.docx)**. I’ll extract the content and map it into the format you choose.",
  "Which **output format** should we use for the exported CV? Pick the donor or agency template you need.",
  "Do you have a **Terms of Reference (ToR)** we should align the draft with? This helps match tasks and emphasis to the assignment.",
  "Do you have a **job description** for this role? It complements the ToR when both are available.",
  "Is there a **maximum page limit** for the final CV (for example, 4 pages for some agencies)?",
  "Optional: add **initial instructions** for the expert draft. You can refine the CV later in chat after the first generation.",
  "Here’s a **summary** of your setup. When you’re ready, I’ll create your session and run the first draft generation.",
];

type ChatMsg = { id: string; role: "assistant" | "user"; text: string };

type Props = {
  onSubmit: (formData: FormData) => Promise<void>;
  busy: boolean;
};

function uid() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

export function Wizard({ onSubmit, busy }: Props) {
  const [step, setStep] = useState(0);
  const [messages, setMessages] = useState<ChatMsg[]>(() => [
    { id: "welcome", role: "assistant", text: ASSISTANT_PROMPTS[0] },
  ]);
  const [file, setFile] = useState<File | null>(null);
  const [targetFormat, setTargetFormat] = useState("world_bank");
  const [torProvided, setTorProvided] = useState<boolean | null>(null);
  const [torText, setTorText] = useState("");
  const [jdProvided, setJdProvided] = useState<boolean | null>(null);
  const [jdText, setJdText] = useState("");
  const [pageLimitEnabled, setPageLimitEnabled] = useState<boolean | null>(null);
  const [pageLimit, setPageLimit] = useState("");
  const [recruiterComments, setRecruiterComments] = useState("");

  const scrollRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, step, scrollToBottom]);

  function buildFormData(): FormData {
    if (!file) throw new Error("CV file is required");
    const fd = new FormData();
    fd.append("cv", file);
    fd.append("target_format", targetFormat);
    fd.append("tor_provided", torProvided ? "true" : "false");
    fd.append("terms_of_reference", torProvided ? torText : "");
    fd.append("jd_provided", jdProvided ? "true" : "false");
    fd.append("job_description", jdProvided ? jdText : "");
    fd.append("page_limit_enabled", pageLimitEnabled ? "true" : "false");
    if (pageLimitEnabled && pageLimit.trim() !== "") {
      fd.append("page_limit", String(parseInt(pageLimit, 10)));
    }
    fd.append("recruiter_comments", recruiterComments.trim());
    return fd;
  }

  function userSummaryForStep(s: number): string {
    switch (s) {
      case 0:
        return file ? `Uploaded **${file.name}**` : "";
      case 1: {
        const label = FORMAT_OPTIONS.find((o) => o.value === targetFormat)?.label ?? targetFormat;
        return `Format: **${label}**`;
      }
      case 2:
        return torProvided
          ? `Yes — ToR provided (${torText.trim().length} characters)`
          : "No ToR for this run";
      case 3:
        return jdProvided
          ? `Yes — job description provided (${jdText.trim().length} characters)`
          : "No job description for this run";
      case 4:
        return pageLimitEnabled && pageLimit.trim() !== ""
          ? `Yes — max **${pageLimit}** pages`
          : "No fixed page limit";
      case 5:
        return recruiterComments.trim()
          ? `Initial notes: ${recruiterComments.trim().slice(0, 200)}${recruiterComments.length > 200 ? "…" : ""}`
          : "No initial notes — I’ll use defaults";
      case 6:
        return "Confirmed — **create session** and generate the first draft.";
      default:
        return "";
    }
  }

  function canProceed(): boolean {
    switch (step) {
      case 0:
        return !!file;
      case 1:
        return !!targetFormat;
      case 2:
        return torProvided !== null && (!torProvided || torText.trim().length > 0);
      case 3:
        return jdProvided !== null && (!jdProvided || jdText.trim().length > 0);
      case 4:
        return (
          pageLimitEnabled !== null &&
          (!pageLimitEnabled ||
            (pageLimit.trim() !== "" &&
              !Number.isNaN(parseInt(pageLimit, 10)) &&
              parseInt(pageLimit, 10) > 0))
        );
      case 5:
        return true;
      case 6:
        return true;
      default:
        return false;
    }
  }

  async function handleContinue() {
    if (!canProceed() || busy) return;
    const summary = userSummaryForStep(step);
    if (summary) {
      setMessages((m) => [...m, { id: uid(), role: "user", text: summary }]);
    }
    if (step === 6) {
      await onSubmit(buildFormData());
      return;
    }
    const next = step + 1;
    setStep(next);
    setMessages((m) => [...m, { id: uid(), role: "assistant", text: ASSISTANT_PROMPTS[next] }]);
  }

  function handleBack() {
    if (step === 0 || busy) return;
    setMessages((m) => {
      const copy = [...m];
      if (copy.length >= 1 && copy[copy.length - 1].role === "assistant") copy.pop();
      if (copy.length >= 1 && copy[copy.length - 1].role === "user") copy.pop();
      return copy;
    });
    setStep((s) => s - 1);
  }

  function renderMarkdownLite(text: string) {
    const parts = text.split(/(\*\*[^*]+\*\*)/g);
    return parts.map((part, i) => {
      const m = part.match(/^\*\*(.+)\*\*$/);
      if (m) return <strong key={i}>{m[1]}</strong>;
      return <span key={i}>{part}</span>;
    });
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
      <div className="chat-scroll" ref={scrollRef}>
        {messages.map((msg) =>
          msg.role === "assistant" ? (
            <AssistantBubble key={msg.id}>
              <p style={{ margin: 0 }}>{renderMarkdownLite(msg.text)}</p>
            </AssistantBubble>
          ) : (
            <UserBubble key={msg.id}>
              <p style={{ margin: 0 }}>{renderMarkdownLite(msg.text)}</p>
            </UserBubble>
          ),
        )}
      </div>

      <div className="chat-composer-wrap">
        <div className="chat-composer">
          {step === 0 && (
            <>
              <span className="chat-composer-label">Your answer</span>
              <input
                type="file"
                className="input-file-dark"
                accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                disabled={busy}
              />
              <p className="hint">Use a standard .docx file. Content is sent to your backend for parsing.</p>
            </>
          )}

          {step === 1 && (
            <>
              <span className="chat-composer-label">Choose one</span>
              <div className="choice-group">
                {FORMAT_OPTIONS.map((o) => (
                  <button
                    key={o.value}
                    type="button"
                    className={`choice-chip ${targetFormat === o.value ? "choice-chip-active" : ""}`}
                    onClick={() => setTargetFormat(o.value)}
                    disabled={busy}
                  >
                    {o.label}
                  </button>
                ))}
              </div>
            </>
          )}

          {step === 2 && (
            <>
              <span className="chat-composer-label">Terms of Reference</span>
              <div className="choice-group">
                <button
                  type="button"
                  className={`choice-chip ${torProvided === true ? "choice-chip-active" : ""}`}
                  onClick={() => setTorProvided(true)}
                  disabled={busy}
                >
                  Yes, I have a ToR
                </button>
                <button
                  type="button"
                  className={`choice-chip ${torProvided === false ? "choice-chip-active" : ""}`}
                  onClick={() => setTorProvided(false)}
                  disabled={busy}
                >
                  No
                </button>
              </div>
              {torProvided && (
                <textarea
                  className="input-dark"
                  rows={5}
                  style={{ marginTop: 12 }}
                  placeholder="Paste the ToR text here…"
                  value={torText}
                  onChange={(e) => setTorText(e.target.value)}
                  disabled={busy}
                />
              )}
            </>
          )}

          {step === 3 && (
            <>
              <span className="chat-composer-label">Job description</span>
              <div className="choice-group">
                <button
                  type="button"
                  className={`choice-chip ${jdProvided === true ? "choice-chip-active" : ""}`}
                  onClick={() => setJdProvided(true)}
                  disabled={busy}
                >
                  Yes
                </button>
                <button
                  type="button"
                  className={`choice-chip ${jdProvided === false ? "choice-chip-active" : ""}`}
                  onClick={() => setJdProvided(false)}
                  disabled={busy}
                >
                  No
                </button>
              </div>
              {jdProvided && (
                <textarea
                  className="input-dark"
                  rows={5}
                  style={{ marginTop: 12 }}
                  placeholder="Paste the job description…"
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                  disabled={busy}
                />
              )}
            </>
          )}

          {step === 4 && (
            <>
              <span className="chat-composer-label">Page limit</span>
              <div className="choice-group">
                <button
                  type="button"
                  className={`choice-chip ${pageLimitEnabled === true ? "choice-chip-active" : ""}`}
                  onClick={() => setPageLimitEnabled(true)}
                  disabled={busy}
                >
                  Yes, set a max
                </button>
                <button
                  type="button"
                  className={`choice-chip ${pageLimitEnabled === false ? "choice-chip-active" : ""}`}
                  onClick={() => setPageLimitEnabled(false)}
                  disabled={busy}
                >
                  No limit
                </button>
              </div>
              {pageLimitEnabled && (
                <label style={{ display: "flex", alignItems: "center", gap: 10, marginTop: 12 }}>
                  <span style={{ color: "var(--text-muted)", fontSize: 14 }}>Max pages</span>
                  <input
                    type="number"
                    className="input-dark"
                    min={1}
                    max={50}
                    value={pageLimit}
                    onChange={(e) => setPageLimit(e.target.value)}
                    disabled={busy}
                  />
                </label>
              )}
            </>
          )}

          {step === 5 && (
            <>
              <span className="chat-composer-label">Initial instructions (optional)</span>
              <textarea
                className="input-dark"
                rows={4}
                placeholder="e.g. Emphasize renewable energy and ADB experience…"
                value={recruiterComments}
                onChange={(e) => setRecruiterComments(e.target.value)}
                disabled={busy}
              />
            </>
          )}

          {step === 6 && (
            <>
              <span className="chat-composer-label">Review</span>
              <ul className="review-list">
                <li>
                  <strong style={{ color: "var(--text)" }}>Format:</strong>{" "}
                  {FORMAT_OPTIONS.find((o) => o.value === targetFormat)?.label ?? targetFormat}
                </li>
                <li>
                  <strong style={{ color: "var(--text)" }}>CV:</strong> {file?.name ?? "—"}
                </li>
                <li>
                  <strong style={{ color: "var(--text)" }}>ToR:</strong>{" "}
                  {torProvided ? "Provided" : "Skipped"}
                </li>
                <li>
                  <strong style={{ color: "var(--text)" }}>Job description:</strong>{" "}
                  {jdProvided ? "Provided" : "Skipped"}
                </li>
                <li>
                  <strong style={{ color: "var(--text)" }}>Page limit:</strong>{" "}
                  {pageLimitEnabled ? pageLimit || "—" : "None"}
                </li>
                <li>
                  <strong style={{ color: "var(--text)" }}>Initial notes:</strong>{" "}
                  {recruiterComments.trim() ? "Yes" : "None"}
                </li>
              </ul>
            </>
          )}

          <div className="composer-actions">
            {step > 0 && (
              <button type="button" className="btn-ghost" onClick={handleBack} disabled={busy}>
                Back
              </button>
            )}
            <button
              type="button"
              className="btn-primary"
              onClick={() => void handleContinue()}
              disabled={busy || !canProceed()}
            >
              {busy && step === 6
                ? "Creating session…"
                : step === 6
                  ? "Create session & generate draft"
                  : "Continue"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
