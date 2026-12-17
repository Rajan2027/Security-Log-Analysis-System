import { Link, useParams } from 'react-router-dom';

import { ApiError } from '../api/client';
import { useUpload } from '../api/uploads';
import { useAuth } from '../auth/AuthContext';
import StatusBadge from '../components/StatusBadge';
import { formatBytes, formatUtc } from '../format';

export default function UploadDetailPage() {
  const id = Number(useParams().id);
  const { user } = useAuth();
  const query = useUpload(id);

  if (!Number.isInteger(id) || (query.error instanceof ApiError && query.error.status === 404)) {
    return (
      <>
        <h1>Upload not found</h1>
        <p>
          <Link to="/logs/uploads">Back to upload history</Link>
        </p>
      </>
    );
  }
  if (query.isPending) {
    return (
      <p role="status" className="status-text">
        Loading…
      </p>
    );
  }
  if (query.isError) {
    return (
      <section className="status-panel" role="alert">
        <h1>Could not load this upload</h1>
        <p>The server could not be reached.</p>
        <button type="button" className="button" onClick={() => void query.refetch()}>
          Try again
        </button>
      </section>
    );
  }

  const upload = query.data;
  const working = upload.status === 'queued' || upload.status === 'running';
  return (
    <section aria-labelledby="upload-title">
      <h1 id="upload-title">
        Upload #{upload.id}: <span className="mono">{upload.original_filename}</span>
      </h1>
      <p>
        <StatusBadge status={upload.status} />
      </p>
      <div role="status" aria-live="polite">
        {upload.status === 'queued' && (
          <p>Waiting for the background worker to pick this file up…</p>
        )}
        {upload.status === 'running' && <p>Processing the file…</p>}
        {upload.status === 'done' && <p>Processing finished.</p>}
      </div>
      {upload.status === 'failed' && (
        <div role="alert" className="form-error">
          <strong>Error:</strong> {upload.error_message || 'Processing failed.'}
        </div>
      )}
      {upload.warnings.length > 0 && (
        <div className="notice">
          <strong>Please note</strong>
          <ul>
            {upload.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      {!working && upload.status === 'done' && (
        <table className="data-table summary-table">
          <caption>What happened to each line</caption>
          <tbody>
            <tr>
              <th scope="row">Lines read</th>
              <td>{upload.lines_read}</td>
            </tr>
            <tr>
              <th scope="row">Parsed into events</th>
              <td>{upload.lines_parsed}</td>
            </tr>
            <tr>
              <th scope="row">New events stored</th>
              <td>{upload.events_stored}</td>
            </tr>
            <tr>
              <th scope="row">Duplicates skipped</th>
              <td>{upload.duplicates_skipped}</td>
            </tr>
            <tr>
              <th scope="row">Lines that failed</th>
              <td>{upload.lines_failed}</td>
            </tr>
            <tr>
              <th scope="row">Blank lines</th>
              <td>{upload.lines_blank}</td>
            </tr>
          </tbody>
        </table>
      )}

      <dl className="summary-list">
        <dt>Log source</dt>
        <dd>{upload.source_name}</dd>
        <dt>Time zone / year</dt>
        <dd>
          {upload.timezone} / {upload.assumed_year ?? '—'}
        </dd>
        <dt>Size</dt>
        <dd>{formatBytes(upload.size_bytes)}</dd>
        <dt>SHA-256</dt>
        <dd className="mono wrap">{upload.sha256}</dd>
        <dt>Uploaded by</dt>
        <dd>{upload.uploaded_by ?? '—'}</dd>
        <dt>Uploaded</dt>
        <dd>{formatUtc(upload.created_at)}</dd>
        <dt>Finished</dt>
        <dd>{formatUtc(upload.finished_at)}</dd>
      </dl>

      <p className="actions">
        {upload.lines_failed > 0 && (
          <Link to={`/logs/uploads/${upload.id}/failures`}>
            View the {upload.lines_failed} failed line{upload.lines_failed === 1 ? '' : 's'}
          </Link>
        )}
        {upload.lines_parsed > 0 && (
          <Link to={`/events?upload=${upload.id}`}>View the events from this upload</Link>
        )}
        <Link to="/logs/uploads">Upload history</Link>
        {user?.role !== 'viewer' && <Link to="/logs/upload">Upload another log</Link>}
      </p>
    </section>
  );
}
