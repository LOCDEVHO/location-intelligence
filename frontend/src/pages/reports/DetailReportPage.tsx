import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  FileSpreadsheet,
  FileText,
  Loader2,
} from 'lucide-react';
import apiClient from '../../api/client';

interface NsaReportSession {
  id: number;
  published_at: string;
  published_by_name?: string | null;
  bulan_go_list?: string[];
  periode_evaluasi?: string | null;
  periode_spd_monthly: string;
  periode_spd_weekly?: string | null;
  periode_spd_weekly_list?: string[];
  periode_pnl: string;
  filled_count?: number;
  total_under?: number;
  progress_pct?: number;
}

type DownloadKind =
  | 'nsach-pdf'
  | 'nsach-xlsx'
  | 'investasi-pdf'
  | 'investasi-xlsx'
  | 'under-xlsx';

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

export const DetailReportPage: React.FC = () => {
  const { sessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();

  const [session, setSession] = useState<NsaReportSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busyKey, setBusyKey] = useState<DownloadKind | null>(null);

  const loadSession = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiClient.get<{ results: NsaReportSession[] }>(
        '/reports/nsa/sessions/'
      );
      const found = (res.data.results || []).find(
        (s) => String(s.id) === String(sessionId)
      );
      if (!found) {
        setErrorMsg(`Sesi report #${sessionId} tidak ditemukan.`);
        setSession(null);
      } else {
        setSession(found);
      }
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail || 'Gagal memuat detail report.'
      );
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  const handleDownload = async (kind: DownloadKind) => {
    if (!session) return;
    setBusyKey(kind);
    setErrorMsg(null);
    try {
      const configMap: Record<
        DownloadKind,
        { url: string; mime: string; filename: string }
      > = {
        'nsach-pdf': {
          url: `/reports/nsa/sessions/${session.id}/export-pdf/`,
          mime: 'application/pdf',
          filename: `Report_NSACH_Session_${session.id}.pdf`,
        },
        'nsach-xlsx': {
          url: `/reports/nsa/sessions/${session.id}/export-xlsx/`,
          mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
          filename: `Report_NSACH_Session_${session.id}.xlsx`,
        },
        'investasi-pdf': {
          url: `/reports/nsa/investment/export-pdf/?session_id=${session.id}`,
          mime: 'application/pdf',
          filename: `Report_Investasi_Session_${session.id}.pdf`,
        },
        'investasi-xlsx': {
          url: `/reports/nsa/investment/export-xlsx/?session_id=${session.id}`,
          mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
          filename: `Report_Investasi_Session_${session.id}.xlsx`,
        },
        'under-xlsx': {
          url: `/reports/nsa/sessions/${session.id}/export-under-store-xlsx/`,
          mime: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
          filename: `Report_Under_Store_Session_${session.id}.xlsx`,
        },
      };

      const target = configMap[kind];
      const res = await apiClient.get(target.url, {
        responseType: 'blob',
        timeout: 120000,
      });

      const url = window.URL.createObjectURL(
        new Blob([res.data], { type: target.mime })
      );
      const a = document.createElement('a');
      a.href = url;
      a.download = target.filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(url), 15000);
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail || `Gagal mengunduh file (${kind}).`
      );
    } finally {
      setBusyKey(null);
    }
  };

  const isWeeklyEval = (() => {
    if (!session?.periode_evaluasi) return false;
    const evalDate = session.periode_evaluasi.slice(0, 10);
    const monthlyDate = session.periode_spd_monthly.slice(0, 10);
    if (evalDate === monthlyDate) return false;
    if (
      session.periode_spd_weekly &&
      evalDate === session.periode_spd_weekly.slice(0, 10)
    ) {
      return true;
    }
    if (
      (session.periode_spd_weekly_list || []).some(
        (d) => d.slice(0, 10) === evalDate
      )
    ) {
      return true;
    }
    return true;
  })();

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => navigate('/reports/new-store-achievement/report')}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Kembali</span>
          </button>
          <div>
            <h1 className="text-lg font-extrabold text-slate-900">
              Detail Report #{sessionId}
            </h1>
            <p className="text-xs text-slate-500">
              Ringkasan sesi publish dan unduhan file report PDF / XLSX.
            </p>
          </div>
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-700">
          {errorMsg}
        </div>
      )}

      {loading ? (
        <div className="bg-white rounded-xl border border-slate-200 px-6 py-12 text-center text-xs text-slate-400">
          Memuat detail report...
        </div>
      ) : session ? (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-[11px] font-bold uppercase text-slate-400">
                Tanggal Evaluasi
              </p>
              <p className="text-sm font-mono font-bold text-slate-900 mt-1">
                {fmtDate(session.periode_evaluasi || session.periode_spd_monthly)}
              </p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-[11px] font-bold uppercase text-slate-400">
                Publisher &amp; Tanggal Publish
              </p>
              <p className="text-sm font-bold text-slate-900 mt-1">
                {session.published_by_name || '-'}
              </p>
              <p className="text-[11px] text-slate-500">
                {fmtDate(session.published_at)}
              </p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-[11px] font-bold uppercase text-slate-400">
                Progress Pengisian Under-Store
              </p>
              <p className="text-sm font-mono font-bold text-slate-900 mt-1">
                {session.filled_count ?? 0}/{session.total_under ?? 0} (
                {session.progress_pct ?? 0}%)
              </p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-[11px] font-bold uppercase text-slate-400">
                Periode SPD Monthly
              </p>
              <p className="text-sm font-mono font-bold text-slate-900 mt-1">
                {fmtMonth(session.periode_spd_monthly)}
              </p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-[11px] font-bold uppercase text-slate-400">
                Periode PNL
              </p>
              <p className="text-sm font-mono font-bold text-slate-900 mt-1">
                {fmtMonth(session.periode_pnl)}
              </p>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <p className="text-[11px] font-bold uppercase text-slate-400">
                Bulan GO
              </p>
              <p className="text-xs font-semibold text-slate-800 mt-1">
                {(session.bulan_go_list || []).map((m) => fmtMonth(m)).join(', ') || '-'}
              </p>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200">
              <h2 className="text-sm font-extrabold text-slate-900">
                Download &amp; Preview Report
              </h2>
            </div>

            <div className="divide-y divide-slate-200">
              {/* Row 1: Report NSACH */}
              <div className="grid grid-cols-2 items-center px-5 py-3.5 hover:bg-slate-50">
                <span className="text-xs font-bold text-slate-800">
                  Report NSACH
                </span>
                <div className="flex items-center justify-end gap-2">
                  <button
                    type="button"
                    title="Download Report NSACH (PDF)"
                    aria-label="Download Report NSACH PDF"
                    onClick={() => void handleDownload('nsach-pdf')}
                    disabled={busyKey !== null}
                    className="inline-flex items-center justify-center w-9 h-9 rounded-lg border border-red-200 bg-red-50 text-red-600 hover:bg-red-100 cursor-pointer disabled:opacity-50"
                  >
                    {busyKey === 'nsach-pdf' ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <FileText className="w-4 h-4" />
                    )}
                  </button>
                  <button
                    type="button"
                    title="Download Report NSACH (XLSX)"
                    aria-label="Download Report NSACH XLSX"
                    onClick={() => void handleDownload('nsach-xlsx')}
                    disabled={busyKey !== null}
                    className="inline-flex items-center justify-center w-9 h-9 rounded-lg border border-emerald-200 bg-emerald-50 text-emerald-600 hover:bg-emerald-100 cursor-pointer disabled:opacity-50"
                  >
                    {busyKey === 'nsach-xlsx' ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <FileSpreadsheet className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>

              {/* Row 2: Report Investasi (hanya tampil untuk evaluasi SPD Monthly) */}
              {!isWeeklyEval && (
                <div className="grid grid-cols-2 items-center px-5 py-3.5 hover:bg-slate-50">
                  <span className="text-xs font-bold text-slate-800">
                    Report Investasi
                  </span>
                  <div className="flex items-center justify-end gap-2">
                    <button
                      type="button"
                      title="Download Report Investasi (PDF)"
                      aria-label="Download Report Investasi PDF"
                      onClick={() => void handleDownload('investasi-pdf')}
                      disabled={busyKey !== null}
                      className="inline-flex items-center justify-center w-9 h-9 rounded-lg border border-red-200 bg-red-50 text-red-600 hover:bg-red-100 cursor-pointer disabled:opacity-50"
                    >
                      {busyKey === 'investasi-pdf' ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <FileText className="w-4 h-4" />
                      )}
                    </button>
                    <button
                      type="button"
                      title="Download Report Investasi (XLSX)"
                      aria-label="Download Report Investasi XLSX"
                      onClick={() => void handleDownload('investasi-xlsx')}
                      disabled={busyKey !== null}
                      className="inline-flex items-center justify-center w-9 h-9 rounded-lg border border-emerald-200 bg-emerald-50 text-emerald-600 hover:bg-emerald-100 cursor-pointer disabled:opacity-50"
                    >
                      {busyKey === 'investasi-xlsx' ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <FileSpreadsheet className="w-4 h-4" />
                      )}
                    </button>
                  </div>
                </div>
              )}

              {/* Row 3: Under Performance Store List */}
              <div className="grid grid-cols-2 items-center px-5 py-3.5 hover:bg-slate-50">
                <span className="text-xs font-bold text-slate-800">
                  Under Performance Store List
                </span>
                <div className="flex items-center justify-end gap-2">
                  <button
                    type="button"
                    title="Download Under Performance Store List (XLSX)"
                    aria-label="Download Under Performance Store List XLSX"
                    onClick={() => void handleDownload('under-xlsx')}
                    disabled={busyKey !== null}
                    className="inline-flex items-center justify-center w-9 h-9 rounded-lg border border-emerald-200 bg-emerald-50 text-emerald-600 hover:bg-emerald-100 cursor-pointer disabled:opacity-50"
                  >
                    {busyKey === 'under-xlsx' ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <FileSpreadsheet className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
};
