/** How often the status page asks the server whether processing has finished. */
export const POLL_INTERVAL_MS = 2000;
/** Convenience limit only: the server enforces its own (SLA_MAX_UPLOAD_BYTES). */
export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
