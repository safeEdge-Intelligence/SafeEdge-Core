export default function Pagination({ skip, limit, total, onPrev, onNext }) {
  const start = total === 0 ? 0 : skip + 1;
  const end = Math.min(skip + limit, total);

  return (
    <div className="pagination">
      <span>
        Showing {start}-{end} of {total}
      </span>
      <div className="pagination-buttons">
        <button type="button" className="btn-secondary" onClick={onPrev} disabled={skip === 0}>
          Previous
        </button>
        <button type="button" className="btn-secondary" onClick={onNext} disabled={end >= total}>
          Next
        </button>
      </div>
    </div>
  );
}
