import type {
  CommentResponse,
  GenerateInitialResponse,
  SessionCreateResponse,
  SessionDetailResponse,
} from "../types/api";

/** Dev: Vite proxy maps /api -> backend. Override with VITE_API_BASE if needed. */
export const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

export async function createSession(formData: FormData): Promise<SessionCreateResponse> {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    throw new Error((await res.text()) || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function generateInitial(sessionId: string): Promise<GenerateInitialResponse> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/generate-initial`, {
    method: "POST",
  });
  if (!res.ok) {
    throw new Error((await res.text()) || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function postComment(sessionId: string, comment: string): Promise<CommentResponse> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/comments`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ comment }),
  });
  if (!res.ok) {
    throw new Error((await res.text()) || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function getSession(sessionId: string): Promise<SessionDetailResponse> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
  if (!res.ok) {
    throw new Error((await res.text()) || `HTTP ${res.status}`);
  }
  return res.json();
}

export function outputDownloadUrl(sessionId: string, filename: string): string {
  return `${API_BASE}/sessions/${sessionId}/outputs/${encodeURIComponent(filename)}`;
}
