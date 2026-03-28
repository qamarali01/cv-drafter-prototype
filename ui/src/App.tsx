import { Wizard } from "./components/Wizard";
import { RevisionChat } from "./components/RevisionChat";
import { useSessionFlow } from "./hooks/useSessionFlow";

export default function App() {
  const { sessionId, busy, error, outputs, lastGen, createAndGenerate, applyComment } =
    useSessionFlow();

  return (
    <div className="app-shell">
      <header className="app-header">
        <h1>CV Drafter</h1>
        <p>Guided setup in chat, then iterate on your draft like a conversation.</p>
      </header>

      {error ? <div className="alert-error">{error}</div> : null}

      {!sessionId ? (
        <Wizard onSubmit={createAndGenerate} busy={busy} />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
          <div className="session-meta" style={{ padding: "0 20px 12px", flexShrink: 0 }}>
            Session <span style={{ color: "var(--text-muted)" }}>{sessionId}</span>
          </div>
          <RevisionChat
            key={sessionId}
            sessionId={sessionId}
            files={outputs}
            busy={busy}
            lastGen={lastGen}
            onSubmitComment={applyComment}
          />
        </div>
      )}
    </div>
  );
}
