import { useCallback, useState } from "react";
import {
  createSession,
  generateInitial,
  getSession,
  postComment,
} from "../lib/api";
import type { CommentResponse, GenerateInitialResponse } from "../types/api";

export function useSessionFlow() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [outputs, setOutputs] = useState<string[]>([]);
  const [lastGen, setLastGen] = useState<GenerateInitialResponse | null>(null);

  const createAndGenerate = useCallback(async (formData: FormData) => {
    setBusy(true);
    setError(null);
    try {
      const created = await createSession(formData);
      setSessionId(created.session_id);
      const gen = await generateInitial(created.session_id);
      setLastGen(gen);
      const detail = await getSession(created.session_id);
      setOutputs(detail.output_files);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      throw e;
    } finally {
      setBusy(false);
    }
  }, []);

  const applyComment = useCallback(async (comment: string): Promise<CommentResponse> => {
    if (!sessionId) throw new Error("No session");
    setBusy(true);
    setError(null);
    try {
      const res = await postComment(sessionId, comment);
      setLastGen(res);
      const detail = await getSession(sessionId);
      setOutputs(detail.output_files);
      return res;
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      throw e;
    } finally {
      setBusy(false);
    }
  }, [sessionId]);

  return {
    sessionId,
    busy,
    error,
    outputs,
    lastGen,
    createAndGenerate,
    applyComment,
  };
}
