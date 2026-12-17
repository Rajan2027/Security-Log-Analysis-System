import { STATUS_LABELS } from '../format';
import type { UploadStatus } from '../api/types';

/** Status is shown as a word with a border, never by colour alone. */
export default function StatusBadge({ status }: { status: UploadStatus }) {
  return <span className={`status-badge status-${status}`}>{STATUS_LABELS[status]}</span>;
}
