import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  ExternalLink,
  Eye,
  FileSpreadsheet,
  FileText,
  Loader2,
  RefreshCw,
  X,
} from 'lucide-react';
import apiClient from '../../api/client';

interface NsaReportSession {
  id: number;
  published_at: string;
  published_by_name: string;
  bulan_go_list: string[];
  periode_evaluasi: string;
  periode_spd_monthly: string;
  periode_spd_weekly: string | null;
  periode_spd_weekly_list?: string[];
  periode_pnl: string;
}

const fmtMonth = (iso: string) => {
  if (!iso) return '-';
  const dt = new Date(`${iso.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

const fmtDateTime = (iso: string) => {
  if (!iso) return '-';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

const parseBlobError = async (err: any, fallback: string): Promise<string> => {
  if (err?.response?.status === 401) {
    return 'Sesi login berakhir (401 Unauthorized). Silakan login ulang.';
  }
  const blob = err?.response?.data;
  if (blob instanceof Blob) {
    if (blob.size === 0) {
      return 'Server mengembalikan respons kosong (net::ERR_EMPTY_RESPONSE).';
    }
    try {
      const json = JSON.parse(await blob.text());
      return json?.detail || json?.error || fallback;
    } catch {
      return fallback;
    }
  }
  return err?.response?.data?.detail || err?.message || fallback;
};

export const NewStoreReportPage: React.FC = () => {
  const [sessions, setSessions] = useState<NsaReportSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [previewSession, setPreviewSession] = useState<NsaReportSession | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);

  const loadSessions = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiClient.get<{ results: NsaReportSession[] }>('/reports/nsa/sessions/');
      setSessions(res.data.results || []);
    } catch (err: any) {
      setErrorMsg(await parseBlobError(err, 'Gagal memuat daftar report.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    return () => {
      if (previewUrl) window.URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleDownload = async (session: NsaReportSession, format: 'pdf' | 'xlsx') => {
    const key = `${session.id}-${format}`;
    setBusyKey(key);
    setErrorMsg(null);
    try {
      const urlPath =
        format === 'pdf'
          ? `/reports/nsa/sessions/${session.id}/export-pdf/`
          : `/reports/nsa/sessions/${session.id}/export-xlsx/`;
      const mime =
        format === 'pdf'
          ? 'application/pdf'
          : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';

      const res = await apiClient.get(urlPath, {
        responseType: 'blob',
        timeout: 120000,
      });
      const blob: Blob = res.data;
      if (!blob || blob.size === 0) {
        throw new Error('File kosong (0 byte / ERR_EMPTY_RESPONSE).');
      }

      const objectUrl = window.URL.createObjectURL(new Blob([blob], { type: mime }));
      const a = document.createElement('a');
      a.href = objectUrl;
      a.download = `Report_New_Store_Achievement_Session_${session.id}.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(objectUrl), 1000);
    } catch (err: any) {
      setErrorMsg(await parseBlobError(err, `Gagal mengunduh ${format.toUpperCase()}.`));
    } finally {
      setBusyKey(null);
    }
  };

  const handlePreview = async (session: NsaReportSession) => {
    if (previewUrl) {
      window.URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setPreviewSession(session);
    setLoadingPreview(true);
    try {
      const res = await apiClient.get(`/reports/nsa/sessions/${session.id}/export-pdf/`, {
        params: { inline: '1' },
        responseType: 'blob',
        timeout: 250000,
      });
      const blob: Blob = res.data;
      if (!blob || blob.size === 0) {
        throw new Error('Dokumen PDF kosong.');
      }
      setPreviewUrl(window.URL.createObjectURL(new Blob([blob], { type: 'application/pdf' })));
    } catch (err: any) {
      setErrorMsg(await parseBlobError(err, 'Gagal memuat preview PDF.'));
      setPreviewSession(null);
    } finally {
      setLoadingPreview(false);
    }
  };

  const closePreview = () => {
    if (previewUrl) window.URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setPreviewSession(null);
  };

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-extrabold text-slate-900">
            Report — New Store Achievement
          </h1>
          <p className="text-xs text-slate-500">
            Arsip laporan berdasarkan Periode Evaluasi yang telah dipublikasikan.
          </p>
        </div>
        <button
          type="button"
          onClick={loadSessions}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-bold border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {errorMsg && (
        <div className="px-4 py-3 rounded-xl border border-red-200 bg-red-50 text-red-800 text-xs font-medium flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
          <button
            type="button"
            onClick={() => setErrorMsg(null)}
            className="p-1 rounded hover:bg-red-100 cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto max-h-[560px] overflow-y-auto">
          <table className="w-full min-w-[1120px] text-xs border-collapse">
            <thead className="sticky top-0 z-10">
              <tr className="bg-slate-900 text-white text-[10px] font-bold uppercase tracking-wider">
                <th className="w-52 min-w-[190px] px-3 py-3 text-center align-middle whitespace-nowrap">
                  Periode Evaluasi &amp; Publisher
                </th>
                <th className="w-80 min-w-[280px] px-3 py-3 text-center align-middle whitespace-nowrap">
                  Bulan GO
                </th>
                <th className="w-36 min-w-[130px] px-3 py-3 text-center align-middle whitespace-nowrap">
                  Periode SPD Monthly
                </th>
                <th className="w-56 min-w-[210px] px-3 py-3 text-center align-middle whitespace-nowrap">
                  Periode SPD Weekly
                </th>
                <th className="w-32 min-w-[115px] px-3 py-3 text-center align-middle whitespace-nowrap">
                  Periode PNL
                </th>
                <th className="w-40 min-w-[150px] px-3 py-3 text-center align-middle whitespace-nowrap">
                  Action
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center align-middle text-slate-400">
                    Memuat data report...
                  </td>
                </tr>
              ) : sessions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center align-middle text-slate-400">
                    Belum ada data report.
                  </td>
                </tr>
              ) : (
                sessions.map((s) => {
                  const goItems = (s.bulan_go_list || []).map(fmtMonth);
                  const weeklyItems = s.periode_spd_weekly_list?.length
                    ? s.periode_spd_weekly_list
                    : s.periode_spd_weekly
                    ? [s.periode_spd_weekly]
                    : [];

                  return (
                    <tr key={s.id} className="hover:bg-slate-50 align-middle">
                      <td className="w-52 min-w-[190px] px-3 py-3 text-center align-middle">
                        <div className="font-bold text-slate-900 whitespace-nowrap">
                          {s.periode_evaluasi || s.periode_spd_monthly}
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          {s.published_by_name} • {fmtDateTime(s.published_at)}
                        </div>
                      </td>

                      {/* Bulan GO: Fixed Grid S = 2 col, M = 3 col, L = 4 col */}
                      <td className="w-80 min-w-[280px] px-3 py-3 text-center align-middle text-slate-700">
                        {goItems.length === 0 ? (
                          '-'
                        ) : (
                          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-1.5 w-full">
                            {goItems.map((lbl, idx) => (
                              <span
                                key={`${lbl}-${idx}`}
                                className="inline-flex items-center justify-center px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-semibold leading-tight text-center whitespace-nowrap"
                              >
                                {lbl}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>

                      <td className="w-36 min-w-[130px] px-3 py-3 text-center align-middle font-mono text-slate-700 whitespace-nowrap">
                        {s.periode_spd_monthly}
                      </td>

                      {/* Periode SPD Weekly: Fixed Grid 2 col */}
                      <td className="w-56 min-w-[210px] px-3 py-3 text-center align-middle font-mono text-slate-700">
                        {weeklyItems.length === 0 ? (
                          '-'
                        ) : (
                          <div className="grid grid-cols-2 gap-1.5 w-full">
                            {weeklyItems.map((wVal, idx) => (
                              <span
                                key={`${wVal}-${idx}`}
                                className="inline-flex items-center justify-center px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 text-[11px] font-medium leading-tight text-center whitespace-nowrap"
                              >
                                {wVal}
                              </span>
                            ))}
                          </div>
                        )}
                      </td>

                      <td className="w-32 min-w-[115px] px-3 py-3 text-center align-middle font-mono text-slate-700 whitespace-nowrap">
                        {s.periode_pnl}
                      </td>

                      <td className="w-40 min-w-[150px] px-3 py-3 text-center align-middle">
                        <div className="flex flex-col items-center gap-1.5 w-32 mx-auto">
                          <button
                            type="button"
                            onClick={() => handlePreview(s)}
                            className="w-32 h-7 shrink-0 whitespace-nowrap inline-flex items-center justify-center gap-1.5 px-2.5 rounded-lg text-[11px] font-bold bg-sky-50 text-sky-800 border border-sky-200 hover:bg-sky-100 cursor-pointer"
                          >
                            <Eye className="w-3.5 h-3.5 shrink-0" />
                            <span>Preview PDF</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDownload(s, 'pdf')}
                            disabled={busyKey === `${s.id}-pdf`}
                            className="w-32 h-7 shrink-0 whitespace-nowrap inline-flex items-center justify-center gap-1.5 px-2.5 rounded-lg text-[11px] font-bold bg-red-50 text-red-700 border border-red-200 hover:bg-red-100 cursor-pointer disabled:opacity-50"
                          >
                            {busyKey === `${s.id}-pdf` ? (
                              <Loader2 className="w-3.5 h-3.5 shrink-0 animate-spin" />
                            ) : (
                              <FileText className="w-3.5 h-3.5 shrink-0" />
                            )}
                            <span>Download PDF</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDownload(s, 'xlsx')}
                            disabled={busyKey === `${s.id}-xlsx`}
                            className="w-32 h-7 shrink-0 whitespace-nowrap inline-flex items-center justify-center gap-1.5 px-2.5 rounded-lg text-[11px] font-bold bg-emerald-600 text-white hover:bg-emerald-700 cursor-pointer disabled:opacity-50"
                          >
                            {busyKey === `${s.id}-xlsx` ? (
                              <Loader2 className="w-3.5 h-3.5 shrink-0 animate-spin" />
                            ) : (
                              <FileSpreadsheet className="w-3.5 h-3.5 shrink-0" />
                            )}
                            <span>Download XLSX</span>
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

      {previewSession && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-6xl h-[90vh] flex flex-col overflow-hidden">
            <div className="px-5 py-3 bg-slate-900 text-white flex items-center justify-between gap-2 shrink-0">
              <div className="text-xs md:text-sm font-bold">
                Preview PDF — Sesi #{previewSession.id} ({previewSession.periode_evaluasi})
              </div>
              <div className="flex items-center gap-2">
                {previewUrl && (
                  <a
                    href={previewUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-white/15 hover:bg-white/25"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                    <span>Tab Baru</span>
                  </a>
                )}
                <button
                  type="button"
                  onClick={closePreview}
                  className="p-1.5 rounded-lg bg-white/15 hover:bg-white/25 cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
            <div className="flex-1 bg-slate-100 overflow-hidden">
              {loadingPreview || !previewUrl ? (
                <div className="h-full flex flex-col items-center justify-center gap-2 text-xs text-slate-600">
                  <Loader2 className="w-6 h-6 animate-spin text-brand-blue" />
                  <span>Memuat dokumen PDF...</span>
                </div>
              ) : (
                <iframe src={previewUrl} title="Preview PDF" className="w-full h-full border-0" />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
