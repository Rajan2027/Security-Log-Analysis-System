export type UploadStatus = 'queued' | 'running' | 'done' | 'failed';

export interface Upload {
  id: number;
  original_filename: string;
  source_name: string;
  log_type: string;
  timezone: string;
  assumed_year: number | null;
  status: UploadStatus;
  size_bytes: number;
  sha256: string;
  lines_read: number;
  lines_blank: number;
  lines_parsed: number;
  events_stored: number;
  duplicates_skipped: number;
  lines_failed: number;
  failures_capped: boolean;
  year_rollovers: number;
  alerts_created: number;
  error_message: string;
  uploaded_by: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  warnings: string[];
}

export interface Failure {
  id: number;
  line_no: number;
  reason: string;
  raw_line: string;
}

export interface Page<T> {
  count: number;
  page: number;
  page_size: number;
  results: T[];
}

export type Severity = 'info' | 'low' | 'medium' | 'high' | 'critical';

export interface EventRow {
  id: number;
  event_time: string;
  source_ip: string | null;
  username: string;
  hostname: string;
  event_type: string;
  category: string;
  severity: Severity;
  process: string;
  message: string;
  message_truncated: boolean;
  source_name: string;
  upload_id: number;
  line_no: number;
}

export interface EventPage extends Page<EventRow> {
  window_limit: number;
}

export interface EventDetail {
  id: number;
  event_time: string;
  ingested_at: string;
  source_ip: string | null;
  dest_ip: string | null;
  username: string;
  hostname: string;
  category: string;
  event_type: string;
  severity: Severity;
  protocol: string;
  port: number | null;
  process: string;
  pid: number | null;
  message: string;
  raw_line: string;
  raw_truncated: boolean;
  attributes: Record<string, unknown>;
  line_no: number;
  source_id: number;
  source_name: string;
  upload: { id: number; original_filename: string };
}

export interface Facets {
  severities: { value: Severity; label: string }[];
  event_types: { value: string; category: string; severity: Severity }[];
  sources: { id: number; name: string }[];
}
