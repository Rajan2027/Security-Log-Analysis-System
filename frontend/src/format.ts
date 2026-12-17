export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/** Fixed, unambiguous UTC rendering ("2026-12-04 05:12:01 UTC"): same for every viewer. */
export function formatUtc(iso: string | null): string {
  if (!iso) return '—';
  return `${iso.replace('T', ' ').slice(0, 19)} UTC`;
}

export const STATUS_LABELS = {
  queued: 'Queued',
  running: 'Processing',
  done: 'Done',
  failed: 'Failed',
} as const;

export const REASON_LABELS: Record<string, string> = {
  unrecognized_envelope: 'Not a recognised log line',
  invalid_timestamp: 'Invalid date or time',
  year_required: 'Year required for this timestamp',
  parser_error: 'Unexpected parser error',
};

export const EVENT_TYPE_LABELS: Record<string, string> = {
  'auth.failed_password': 'Failed password',
  'auth.failed_publickey': 'Failed public key',
  'auth.invalid_user': 'Invalid user',
  'auth.pam_failure': 'PAM authentication failure',
  'auth.login_success': 'Login succeeded',
  'session.opened': 'Session opened',
  'session.closed': 'Session closed',
  'privilege.sudo_command': 'Sudo command',
  'privilege.sudo_auth_failure': 'Sudo: wrong password',
  'privilege.sudo_denied': 'Sudo denied',
  'connection.closed': 'Connection closed',
  'connection.disconnected': 'Disconnected',
  'connection.disconnect_received': 'Disconnect received',
  'log.repeated_message': 'Repeated-message notice',
  'log.unclassified': 'Other log line',
};

export function eventTypeLabel(type: string): string {
  return EVENT_TYPE_LABELS[type] ?? type;
}
