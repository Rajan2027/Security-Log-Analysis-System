import { Link, useParams, useSearchParams } from 'react-router-dom';

import { useFailures } from '../api/uploads';
import Pagination from '../components/Pagination';
import { REASON_LABELS } from '../format';

export default function FailuresPage() {
  const id = Number(useParams().id);
  const [params] = useSearchParams();
  const page = Math.max(1, Number(params.get('page')) || 1);
  const query = useFailures(id, page);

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
        <h1>Failed lines</h1>
        <p>Could not load the failed lines for this upload.</p>
        <Link to="/logs/uploads">Back to upload history</Link>
      </section>
    );
  }
  const { results, count, page_size } = query.data;
  return (
    <section aria-labelledby="failures-heading">
      <h1 id="failures-heading">Failed lines for upload #{id}</h1>
      <p>
        <Link to={`/logs/uploads/${id}`}>Back to this upload</Link>
      </p>
      {results.length === 0 ? (
        <p>No lines failed.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="data-table">
              <caption className="visually-hidden">Lines that could not be parsed</caption>
              <thead>
                <tr>
                  <th scope="col">Line</th>
                  <th scope="col">Why it failed</th>
                  <th scope="col">Text (shown as plain text)</th>
                </tr>
              </thead>
              <tbody>
                {results.map((failure) => (
                  <tr key={failure.id}>
                    <td>{failure.line_no}</td>
                    <td>
                      {REASON_LABELS[failure.reason] ?? failure.reason}{' '}
                      <span className="mono hint">({failure.reason})</span>
                    </td>
                    <td className="mono wrap">{failure.raw_line}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            page={page}
            pageSize={page_size}
            count={count}
            hrefFor={(next) => `/logs/uploads/${id}/failures?page=${next}`}
          />
        </>
      )}
    </section>
  );
}
