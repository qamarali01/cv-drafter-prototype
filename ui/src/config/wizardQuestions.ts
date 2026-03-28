/**
 * Fixed MCQ wizard step definitions (Claude-style guided flow).
 * Values map to FormData keys expected by the FastAPI POST /sessions handler.
 */

export type WizardStepId =
  | "cv"
  | "format"
  | "tor"
  | "jd"
  | "pageLimit"
  | "comments"
  | "review";

export const FORMAT_OPTIONS = [
  { value: "world_bank", label: "World Bank" },
  { value: "giz", label: "GIZ" },
] as const;
