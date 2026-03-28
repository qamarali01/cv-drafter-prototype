export type SessionCreateResponse = {
  session_id: string;
  message?: string;
};

export type GenerateInitialResponse = {
  output_filename: string;
  output_path: string;
  revision_summary: string;
  condensation_summary: string;
};

export type CommentResponse = GenerateInitialResponse;

export type SessionDetailResponse = {
  session_id: string;
  session_dir: string;
  target_format: string;
  terms_of_reference: string;
  job_description: string;
  page_limit: number | null;
  recruiter_comments_history: string[];
  output_files: string[];
  created_at: string | null;
};
