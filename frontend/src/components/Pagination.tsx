import { Link } from 'react-router-dom';

interface Props {
  page: number;
  pageSize: number;
  count: number;
  hrefFor: (page: number) => string;
  /** Last page that may be opened (the server limits how deep a search can be paged). */
  lastPage?: number;
}

export default function Pagination({ page, pageSize, count, hrefFor, lastPage }: Props) {
  const pages = Math.min(Math.max(1, Math.ceil(count / pageSize)), lastPage ?? Infinity);
  return (
    <nav className="pagination" aria-label="Pages">
      {page > 1 ? (
        <Link to={hrefFor(page - 1)}>Previous</Link>
      ) : (
        <span aria-disabled="true">Previous</span>
      )}
      <span>
        Page {page} of {pages}
      </span>
      {page < pages ? (
        <Link to={hrefFor(page + 1)}>Next</Link>
      ) : (
        <span aria-disabled="true">Next</span>
      )}
    </nav>
  );
}
