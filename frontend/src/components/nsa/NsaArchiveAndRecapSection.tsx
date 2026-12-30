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

interface Props {
  sessions: NsaSessionRow[];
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
  onDownloadCsv,
  onDeleteSession,
}) => {
  return (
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
  );
};
