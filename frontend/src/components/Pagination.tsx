import React from 'react';

interface PaginationProps {
  page: number;
  pageCount: number;
  total: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  className?: string;
}

const getPageItems = (page: number, pageCount: number): Array<number | 'ellipsis-left' | 'ellipsis-right'> => {
  if (pageCount <= 7) return Array.from({ length: pageCount }, (_, index) => index + 1);
  if (page <= 4) return [1, 2, 3, 4, 5, 'ellipsis-right', pageCount];
  if (page >= pageCount - 3) return [1, 'ellipsis-left', pageCount - 4, pageCount - 3, pageCount - 2, pageCount - 1, pageCount];
  return [1, 'ellipsis-left', page - 1, page, page + 1, 'ellipsis-right', pageCount];
};

export const Pagination: React.FC<PaginationProps> = ({ page, pageCount, total, pageSize, onPageChange, className = '' }) => {
  if (total === 0 || pageCount <= 1) return null;

  const safePage = Math.min(Math.max(page, 1), pageCount);
  const start = (safePage - 1) * pageSize + 1;
  const end = Math.min(safePage * pageSize, total);

  return (
    <div className={`mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-4 dark:border-slate-700 ${className}`}>
      <p className="text-sm text-slate-500">Showing {start}–{end} of {total}</p>
      <div className="flex items-center gap-1" aria-label="Pagination">
        <button type="button" disabled={safePage === 1} onClick={() => onPageChange(safePage - 1)} className="rounded-lg border px-2.5 py-1.5 text-sm disabled:cursor-not-allowed disabled:opacity-40">Previous</button>
        {getPageItems(safePage, pageCount).map((item) => item === 'ellipsis-left' || item === 'ellipsis-right' ? <span key={item} className="px-1.5 text-slate-400">…</span> : <button type="button" key={item} aria-current={safePage === item ? 'page' : undefined} onClick={() => onPageChange(item)} className={`h-8 min-w-8 rounded-lg border px-2 text-sm ${safePage === item ? 'border-emerald-800 bg-emerald-800 text-white' : 'hover:bg-slate-50 dark:hover:bg-white/10'}`}>{item}</button>)}
        <button type="button" disabled={safePage === pageCount} onClick={() => onPageChange(safePage + 1)} className="rounded-lg border px-2.5 py-1.5 text-sm disabled:cursor-not-allowed disabled:opacity-40">Next</button>
      </div>
    </div>
  );
};
