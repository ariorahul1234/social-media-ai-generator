// Types mirror backend/app/schemas/api.py and backend/app/schemas/content.py.

export type Platform = "youtube" | "instagram" | "tiktok" | "facebook";
export type YouTubeFormat = "shorts" | "long_form";

export type VideoStatus =
  | "uploaded"
  | "queued"
  | "processing"
  | "analyzed"
  | "generating"
  | "completed"
  | "failed";

export type JobState = "queued" | "processing" | "completed" | "failed";

export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  user: User;
}

export interface GenerationOptions {
  topic: string | null;
  audience: string | null;
  language: string;
  tone: string | null;
  context: string | null;
  platforms: Platform[];
  youtube_formats: YouTubeFormat[];
}

export interface Job {
  id: string;
  video_id: string;
  job_type: "analyze" | "generate" | "regenerate";
  state: JobState;
  stage: string | null;
  progress: number;
  targets: string[];
  warnings: string[];
  error_code: string | null;
  error_message: string | null;
  recoverable: boolean;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface Frame {
  index: number;
  timestamp: number;
}

export interface Analysis {
  transcript_status: "completed" | "no_audio" | "no_speech" | "unavailable" | "failed" | string;
  transcript: string | null;
  transcript_language: string | null;
  visual_status: "completed" | "no_frames" | "unavailable" | "failed" | string;
  visual_summary: string | null;
  visual_observations: { frame: number; timestamp: number; description: string }[];
  on_screen_text: string[];
  frames: Frame[];
  media_info: Record<string, unknown>;
  content_brief: Record<string, unknown>;
  warnings: string[];
  provider: string;
  updated_at: string;
}

export interface Video {
  id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  duration_seconds: number | null;
  width: number | null;
  height: number | null;
  has_audio: boolean;
  status: VideoStatus;
  has_thumbnail: boolean;
  options: GenerationOptions;
  created_at: string;
  updated_at: string;
  latest_job: Job | null;
  analysis: Analysis | null;
}

export type ContentValue = string | string[] | null;
export type Content = Record<string, ContentValue>;

export interface Result {
  id: string;
  video_id: string;
  target: string;
  platform: Platform;
  format: string;
  label: string;
  content: Content;
  original: Content;
  is_edited: boolean;
  version: number;
  provider: string;
  created_at: string;
  updated_at: string;
}

export interface FieldSpec {
  name: string;
  label: string;
  kind: "text" | "textarea" | "list" | "hashtags";
  required: boolean;
  max_length: number | null;
  max_items: number | null;
  help: string;
}

export interface TargetSpec {
  key: string;
  platform: Platform;
  format: string;
  label: string;
  fields: FieldSpec[];
}

export interface HistoryItem {
  id: string;
  original_filename: string;
  status: VideoStatus;
  topic: string | null;
  duration_seconds: number | null;
  targets: string[];
  result_count: number;
  has_thumbnail: boolean;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface UserSettings {
  default_language: string;
  default_tone: string;
  default_audience: string;
  default_platforms: Platform[];
  default_youtube_formats: YouTubeFormat[];
}

export interface Usage {
  jobs_last_24h: number;
  daily_job_quota: number;
  max_upload_mb: number;
  max_duration_seconds: number;
  ai_provider: "mock" | "openai";
}

export interface ActivityItem {
  job_id: string;
  video_id: string;
  video_title: string;
  job_type: "analyze" | "generate" | "regenerate";
  state: JobState;
  error_code: string | null;
  target_count: number;
  field: string | null;
  at: string;
}

export interface Stats {
  total_videos: number;
  completed_videos: number;
  failed_videos: number;
  success_rate: number | null;
  total_drafts: number;
  edited_drafts: number;
  jobs_last_24h: number;
  daily_job_quota: number;
  days: string[];
  videos_per_day: number[];
  drafts_per_day: number[];
  jobs_per_day: number[];
  activity: ActivityItem[];
}

export interface Health {
  status: string;
  version: string;
  database: string;
  ffmpeg: string;
  ai_provider: "mock" | "openai";
  demo_login: boolean;
  task_backend: string;
  storage_backend: string;
  limits: { max_upload_mb: number; max_duration_seconds: number; allowed_extensions: string[] };
}
