import { Link, useSearchParams } from 'react-router-dom';

import { useUploads } from '../api/uploads';
import { useAuth } from '../auth/AuthContext';
import Pagination from '../components/Pagination';
import StatusBadge from '../components/StatusBadge';
import { formatUtc } from '../format';

export default function UploadsPage() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const page = Math.max(1, Number(params.get('page')) || 1);
  const query = useUploads(page);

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
        <h1>Upload history</h1>
        <p>Could not load the upload history.</p>
        <button type="button" className="button" onClick={() => void query.refetch()}>
          Try again
        </button>
      </section>
    );
  }

  const { results, count, page_size } = query.data;
  return (
    <section aria-labelledby="history-heading">
      <h1 id="history-heading">Upload history</h1>
      {results.length === 0 ? (
        <p>
          No logs have been uploaded yet.{' '}
          {user?.role !== 'viewer' && <Link to="/logs/upload">Upload your first log</Link>}
        </p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="data-table">
              <caption className="visually-hidden">Uploaded log files, newest first</caption>
              <thead>
                <tr>
                  <th scope="col">File</th>
                  <th scope="col">Source</th>
                  <th scope="col">Status</th>
                  <th scope="col">Lines read</th>
                  <th scope="col">Parsed</th>
                  <th scope="col">Failed</th>
                  <th scope="col">Uploaded</th>
                  <th scope="col">By</th>
                </tr>
              </thead>
              <tbody>
                {results.map((upload) => (
                  <tr key={upload.id}>
                    <td>
                      <Link to={`/logs/uploads/${upload.id}`} className="mono wrap">
                        {upload.original_filename}
                      </Link>
                    </td>
                    <td>{upload.source_name}</td>
                    <td>
                      <StatusBadge status={upload.status} />
                    </td>
                    <td>{upload.lines_read}</td>
                    <td>{upload.lines_parsed}</td>
                    <td>{upload.lines_failed}</td>
                    <td>{formatUtc(upload.created_at)}</td>
                    <td>{upload.uploaded_by ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            page={page}
            pageSize={page_size}
            count={count}
            hrefFor={(next) => `/logs/uploads?page=${next}`}
          />
        </>
      )}
    </section>
  );
}
