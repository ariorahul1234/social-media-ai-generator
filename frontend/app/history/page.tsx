"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import AppShell from "@/components/AppShell";
import AuthedImage from "@/components/AuthedImage";
import StatusBadge from "@/components/StatusBadge";
import { api, errorMessage } from "@/lib/api";
import { TARGET_LABELS, formatDate, formatDuration } from "@/lib/format";
import type { HistoryItem, Page } from "@/lib/types";

export default function HistoryPage() {
  return (
    <Suspense>
      <HistoryList />
    </Suspense>
  );
}

function HistoryList() {
  const params = useSearchParams();
  const initialQ = params.get("q") ?? "";
  const [data, setData] = useState<Page<HistoryItem> | null>(null);
  const [page, setPage] = useState(1);
  const [query, setQuery] = useState(initialQ);
  const [search, setSearch] = useState(initialQ);

  // The top-bar search navigates here with ?q=…
  useEffect(() => {
    setQuery(initialQ);
    setSearch(initialQ);
    setPage(1);
  }, [initialQ]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    api
      .history(page, search)
      .then(setData)
      .catch((e) => setError(errorMessage(e)));
  }, [page, search]);

  useEffect(load, [load]);

  const remove = async (item: HistoryItem) => {
    if (!window.confirm(`Permanently delete "${item.original_filename}", its analysis and all drafts? This cannot be undone.`))
      return;
    setError(null);
    try {
      await api.deleteVideo(item.id);
      setNotice(`Deleted "${item.original_filename}".`);
      load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <AppShell>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">History</h1>
          <p className="text-sm text-slate-400">All your uploaded videos and their saved drafts.</p>
        </div>
        <form
          className="flex gap-2"
          role="search"
          data-guide="history-search"
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            setSearch(query.trim());
          }}
        >
          <label htmlFor="q" className="sr-only">
            Search by filename or topic
          </label>
          <input id="q" className="input w-56" placeholder="Search filename or topic" value={query} onChange={(e) => setQuery(e.target.value)} />
          <button className="btn-secondary">Search</button>
        </form>
      </div>

      {error && <p role="alert" className="mt-3 rounded-lg bg-red-500/10 p-2 text-sm text-red-300">{error}</p>}
      {notice && <p role="status" className="mt-3 rounded-lg bg-emerald-500/10 p-2 text-sm text-emerald-300">{notice}</p>}

      <div className="card mt-4 overflow-hidden" data-guide="history-table">
        {data && data.items.length === 0 ? (
          <div className="p-8 text-center text-slate-300">
            {search ? "No matches." : "Nothing here yet."}{" "}
            <Link href="/upload" className="font-medium text-brand-300 hover:underline">
              Start a new generation
            </Link>
          </div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="bg-white/[0.03] text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-2">Video</th>
                <th className="hidden px-4 py-2 md:table-cell">Platforms</th>
                <th className="px-4 py-2">Status</th>
                <th className="hidden px-4 py-2 sm:table-cell">Created</th>
                <th className="px-4 py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {data?.items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      {item.has_thumbnail ? (
                        <AuthedImage
                          path={`/api/v1/videos/${item.id}/thumbnail`}
                          alt=""
                          className="h-10 w-16 flex-none rounded object-cover"
                        />
                      ) : (
                        <div className="h-10 w-16 flex-none rounded bg-white/5" />
                      )}
                      <div className="min-w-0">
                        <p className="truncate font-medium">{item.topic || item.original_filename}</p>
                        <p className="truncate text-xs text-slate-400">
                          {item.original_filename} · {formatDuration(item.duration_seconds)}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td className="hidden px-4 py-3 text-xs text-slate-300 md:table-cell">
                    {item.targets.map((t) => TARGET_LABELS[t] ?? t).join(", ")}
                    <span className="block text-slate-400">{item.result_count} draft(s)</span>
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={item.status} />
                  </td>
                  <td className="hidden px-4 py-3 text-xs text-slate-400 sm:table-cell">{formatDate(item.created_at)}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="flex justify-end gap-1" data-guide="history-row-actions">
                      <Link href={`/generations/${item.id}`} className="btn-secondary px-2.5 py-1.5 text-xs">
                        Open
                      </Link>
                      <button
                        className="btn-danger px-2.5 py-1.5 text-xs"
                        onClick={() => remove(item)}
                        aria-label={`Delete ${item.original_filename}`}
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {data && pages > 1 && (
        <nav className="mt-4 flex items-center justify-center gap-2" aria-label="Pagination">
          <button className="btn-secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span className="text-sm text-slate-300">
            Page {page} of {pages}
          </span>
          <button className="btn-secondary" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </nav>
      )}
    </AppShell>
  );
}
