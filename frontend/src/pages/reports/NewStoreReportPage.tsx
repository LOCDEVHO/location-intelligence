import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ExternalLink, RefreshCw } from 'lucide-react';
import apiClient from '../../api/client';

interface NsaReportSession {
  id: number;
  published_at: string;
  published_by_nik?: number | null;
  published_by_name?: string | null;
  bulan_go_list?: string[];
  periode_evaluasi?: string | null;
  periode_spd_monthly: string;
  periode_spd_weekly?: string | null;
  periode_spd_weekly_list?: string[];
  periode_pnl: string;
  is_active?: boolean;
  progress_pct?: number;
  filled_count?: number;
  total_under?: number;
}

const fmtDate = (iso?: string | null) => {
  if (!iso) return '-';
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
};

const fmtMonth = (iso?: string | null) => {
  if (!iso) return '-';
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

export const NewStoreReportPage: React.FC = () => {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<NsaReportSession[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiClient.get<{ results: NsaReportSession[] }>(
        '/reports/nsa/sessions/'
      );
      setSessions(res.data.results || []);
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail || 'Gagal memuat daftar arsip report.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
  }, [loadSessions]);

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-extrabold text-slate-900">
            Report New Store Achievement
          </h1>
          <p className="text-xs text-slate-500">
            Daftar arsip publish evaluasi. Klik tombol Detail untuk melihat ringkasan dan mengunduh report PDF/XLSX.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadSessions()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-bold border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          {errorMsg}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200">
          <h2 className="text-sm font-extrabold text-slate-900">Archive Report</h2>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[980px] text-xs border-collapse">
            <thead>
              <tr className="bg-slate-900 text-white text-[10px] font-bold uppercase tracking-wider">
                <th className="px-3 py-3 text-center">Tanggal Evaluasi</th>
                <th className="px-3 py-3 text-left">Publisher &amp; Tanggal Publish</th>
                <th className="px-3 py-3 text-center">Bulan GO</th>
                <th className="px-3 py-3 text-center">Periode SPD Monthly</th>
                <th className="px-3 py-3 text-center">Periode SPD Weekly</th>
                <th className="px-3 py-3 text-center">Periode PNL</th>
                <th className="px-3 py-3 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    Memuat arsip report...
                  </td>
                </tr>
              ) : sessions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    Belum ada sesi publish.
                  </td>
                </tr>
              ) : (
                sessions.map((s) => {
                  const goList = (s.bulan_go_list || []).map((m) => fmtMonth(m));
                  const weeklyList =
                    s.periode_spd_weekly_list && s.periode_spd_weekly_list.length > 0
                      ? s.periode_spd_weekly_list
                      : s.periode_spd_weekly
                      ? [s.periode_spd_weekly]
                      : [];

                  return (
                    <tr key={s.id} className="hover:bg-slate-50 align-middle">
                      <td className="px-3 py-2.5 text-center font-mono font-semibold text-slate-800 whitespace-nowrap">
                        {fmtDate(s.periode_evaluasi || s.periode_spd_monthly)}
                      </td>
                      <td className="px-3 py-2.5 whitespace-nowrap">
                        <div className="font-semibold text-slate-900">
                          {s.published_by_name || s.published_by_nik || '-'}
                        </div>
                        <div className="text-[11px] text-slate-500">
                          {fmtDate(s.published_at)}
                        </div>
                      </td>
                      <td className="px-3 py-2.5 text-center">
                        {goList.length === 0 ? (
                          <span className="text-slate-400">-</span>
                        ) : (
                          <div className="flex flex-wrap justify-center gap-1 max-w-[220px] mx-auto">
                            {goList.map((lbl, idx) => (
                              <span
                                key={`${lbl}-${idx}`}
                                className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 text-[10px] font-semibold"
                              >
                                {lbl}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-center font-mono text-slate-700 whitespace-nowrap">
                        {fmtMonth(s.periode_spd_monthly)}
                      </td>
                      <td className="px-3 py-2.5 text-center">
                        {weeklyList.length === 0 ? (
                          <span className="text-slate-400">-</span>
                        ) : (
                          <div className="flex flex-wrap justify-center gap-1 max-w-[200px] mx-auto">
                            {weeklyList.map((w, idx) => (
                              <span
                                key={`${w}-${idx}`}
                                className="px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 text-[10px] font-mono font-semibold"
                              >
                                {fmtDate(w)}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-center font-mono text-slate-700 whitespace-nowrap">
                        {fmtMonth(s.periode_pnl)}
                      </td>
                      <td className="px-3 py-2.5 text-center whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() =>
                            navigate(`/reports/new-store-achievement/detail-report/${s.id}`)
                          }
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-brand-blue text-white hover:opacity-95 cursor-pointer"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                          <span>Detail</span>
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
