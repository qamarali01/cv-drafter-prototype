import { outputDownloadUrl } from "../lib/api";

type Props = {
  sessionId: string;
  files: string[];
};

export function OutputHistory({ sessionId, files }: Props) {
  if (files.length === 0) return null;
  return (
    <div style={{ marginTop: 12 }}>
      <div style={{ fontSize: 12, fontWeight: 600, color: "var(--text-muted)", marginBottom: 8 }}>
        DOWNLOADS
      </div>
      <ul className="output-list">
        {files.map((name) => (
          <li key={name}>
            <a className="link-download" href={outputDownloadUrl(sessionId, name)} download={name}>
              {name}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
