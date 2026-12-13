import React from 'react';
import { Download, Trash2 } from 'lucide-react';

export interface NsaSessionRow {
  id: number;
  published_at: string;
  published_by_name?: string;
  bulan_go_list: string[];
  periode_evaluasi?: string | null;
  periode_spd_monthly: string;
  periode_spd_weekly?: string | null;
  periode_pnl: string;
  progress_label?: string;
  filled_count?: number;
  total_under?: number;
}

export interface CategoryRecapItem {
  category_name: string;
  store_count: number;
  pct_share?: number;
}

interface Props {
  sessions: NsaSessionRow[];
  selectedRecapSessionId: number | null;
  onSelectRecapSession: (sessionId: number) => void;
  recapItems: CategoryRecapItem[];
  recapLoading?: boolean;
  onDownloadCsv: (session: NsaSessionRow) => void;
  onDeleteSession: (session: NsaSessionRow) => void;
}

const fmtDate = (iso?: string | null) => {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' });
};

const fmtGoItems = (list: string[] = []): string[] =>
  list.map((x) => {
    const d = new Date(`${x.slice(0, 10)}T00:00:00`);
    return Number.isNaN(d.getTime())
      ? x
      : d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
  });

export const NsaArchiveAndRecapSection: React.FC<Props> = ({
  sessions,
  selectedRecapSessionId,
  onSelectRecapSession,
  recapItems,
  recapLoading = false,
  onDownloadCsv,
  onDeleteSession,
}) => {
  const activeRecapSession =
    sessions.find((s) => s.id === selectedRecapSessionId) || sessions[0] || null;

  return (
    <div className="space-y-5">
      {/* Archive Publish & Progress Cabang */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="px-4 py-3.5 border-b border-slate-200">
          <h2 className="text-sm md:text-base font-extrabold text-slate-900">
            Archive Publish &amp; Progress Cabang
          </h2>
        </div>

        {/* Maksimal tinggi 5 baris (~280px), jika lebih otomatis scroll vertikal */}
        <div className="overflow-x-auto max-h-[280px] overflow-y-auto">
          <table className="w-full min-w-[820px] table-fixed text-xs border-collapse">
            <thead className="sticky top-0 z-10">
              <tr className="bg-slate-900 text-white text-[10px] font-bold uppercase tracking-wider">
                <th className="w-32 px-3 py-3 text-center align-middle">Publish Date</th>
                <th className="w-96 px-3 py-3 text-center align-middle">Bulan GO</th>
                <th className="w-36 px-3 py-3 text-center align-middle">Periode Evaluasi</th>
                <th className="w-28 px-3 py-3 text-center align-middle">Periode PNL</th>
                <th className="w-28 px-3 py-3 text-center align-middle">Progress</th>
                <th className="w-28 px-3 py-3 text-center align-middle">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {sessions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center align-middle text-slate-400">
                    Belum ada data publish.
                  </td>
                </tr>
              ) : (
                sessions.map((s) => {
                  const prog =
                    s.progress_label ??
                    `${s.filled_count ?? 0}/${s.total_under ?? 0}`;
                  const goItems = fmtGoItems(s.bulan_go_list);
                  return (
                    <tr key={s.id} className="hover:bg-slate-50 align-middle">
                      <td className="w-32 px-3 py-2.5 text-center align-middle font-medium text-slate-800 break-words">
                        {fmtDate(s.published_at)}
                      </td>
                      <td className="w-96 px-3 py-2.5 text-center align-middle text-slate-700">
                        {goItems.length === 0 ? (
                          '-'
                        ) : (
                          /* Fixed grid: S = 2 col, M = 3 col, L = 4 col; item baru mengalir dari kolom pertama */
                          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-1.5 w-full">
                            {goItems.map((lbl, idx) => (
                              <span
                                key={`${lbl}-${idx}`}
                                className="inline-flex items-center justify-center px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-semibold leading-tight text-center"
                              >
                                {lbl}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>
                      <td className="w-36 px-3 py-2.5 text-center align-middle font-mono text-slate-800 break-words">
                        {s.periode_evaluasi || s.periode_spd_monthly}
                      </td>
                      <td className="w-28 px-3 py-2.5 text-center align-middle font-mono text-slate-700 break-words">
                        {s.periode_pnl?.slice(0, 7)}
                      </td>
                      <td className="w-28 px-3 py-2.5 text-center align-middle font-mono font-semibold text-slate-800 break-words">
                        {prog}
                      </td>
                      <td className="w-28 px-3 py-2.5 text-center align-middle">
                        <div className="flex items-center justify-center gap-2">
                          <button
                            type="button"
                            onClick={() => onDownloadCsv(s)}
                            title="Download CSV"
                            aria-label="Download CSV"
                            className="p-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 cursor-pointer"
                          >
                            <Download className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onDeleteSession(s)}
                            title="Hapus Sesi"
                            aria-label="Hapus Sesi"
                            className="p-1.5 rounded-lg border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Rekap Category Under */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="px-4 py-3.5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2.5">
          <div>
            <h2 className="text-sm md:text-base font-extrabold text-slate-900">
              Rekap Category Under
            </h2>
            {activeRecapSession && (
              <p className="text-[11px] text-slate-500 mt-0.5">
                Publish: <span className="font-semibold text-slate-700">{activeRecapSession.published_at.slice(0, 10)}</span>
                {' · '}
                Periode Evaluasi: <span className="font-mono font-semibold text-slate-700">{activeRecapSession.periode_evaluasi || activeRecapSession.periode_spd_monthly}</span>
                {' · '}
                Total Toko Under: <span className="font-mono font-semibold text-slate-700">{activeRecapSession.total_under ?? 0}</span>
              </p>
            )}
          </div>

          {sessions.length > 0 && (
            <div className="flex items-center gap-2">
              <label htmlFor="recap-publish-filter" className="text-xs font-bold text-slate-700 whitespace-nowrap">
                Periode Publish
              </label>
              <select
                id="recap-publish-filter"
                value={activeRecapSession?.id ?? ''}
                onChange={(e) => onSelectRecapSession(Number(e.target.value))}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800"
              >
                {sessions.map((s) => {
                  const pubDate = s.published_at.slice(0, 10);
                  const evalDate = s.periode_evaluasi || s.periode_spd_monthly;
                  return (
                    <option key={s.id} value={s.id}>
                      {`PUB:${pubDate}; EVA: ${evalDate}`}
                    </option>
                  );
                })}
              </select>
            </div>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-slate-800 text-white text-[10px] font-bold uppercase tracking-wider">
                <th className="px-4 py-2.5 text-left">Kategori Under</th>
                <th className="px-4 py-2.5 text-right">Jumlah Toko</th>
                <th className="px-4 py-2.5 text-right">Proporsi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {recapLoading ? (
                <tr>
                  <td colSpan={3} className="px-4 py-6 text-center text-slate-400">
                    Memuat rekap kategori under...
                  </td>
                </tr>
              ) : recapItems.length === 0 ? (
                <tr>
                  <td colSpan={3} className="px-4 py-6 text-center text-slate-400">
                    Belum ada rekap kategori under.
                  </td>
                </tr>
              ) : (
                recapItems.map((item, idx) => (
                  <tr key={`${item.category_name}-${idx}`} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-medium text-slate-800">
                      {item.category_name}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-slate-800">
                      {item.store_count}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono text-slate-600">
                      {item.pct_share != null ? `${item.pct_share.toFixed(1)}%` : '-'}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
