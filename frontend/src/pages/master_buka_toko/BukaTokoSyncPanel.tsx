import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Database,
  History,
  Loader2,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import apiClient from '../../api/client';
import type { SyncOverviewResponse } from './types';

interface BukaTokoSyncPanelProps {
  activeTarget: 'gm' | 'bank_ulok' | 'ebt';
  onSyncCompleted?: () => void;
}

export const formatDateTimeWib = (iso: string | null | undefined): string => {
  if (!iso) return '-';
  try {
    return new Intl.DateTimeFormat('id-ID', {
      dateStyle: 'medium',
      timeStyle: 'short',
      timeZone: 'Asia/Jakarta',
    }).format(new Date(iso)) + ' WIB';
  } catch {
    return iso;
  }
};

export const BukaTokoSyncPanel: React.FC<BukaTokoSyncPanelProps> = ({
  activeTarget,
  onSyncCompleted,
}) => {
  const [data, setData] = useState<SyncOverviewResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [syncingTarget, setSyncingTarget] = useState<string | null>(null);
  const [showLogs, setShowLogs] = useState<boolean>(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(
    null
  );

  const fetchSyncStatus = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get<SyncOverviewResponse>('/master-buka-toko/sync-logs/');
      setData(res.data);
    } catch (err: any) {
      setFeedback({
        type: 'error',
        message: err?.response?.data?.detail || 'Gagal memuat status sinkronisasi Master Buka Toko.',
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSyncStatus();
  }, [fetchSyncStatus]);

  const handleTriggerSync = async (target: 'all' | 'gm' | 'bank_ulok' | 'ebt') => {
    if (syncingTarget) return;
    setSyncingTarget(target);
    setFeedback({
      type: 'success',
      message: `Sinkronisasi target "${target}" sedang berjalan... Mohon tunggu beberapa detik.`,
    });

    try {
      const res = await apiClient.post('/master-buka-toko/trigger-sync/', { target });

      // Jika selesai langsung (200)
      if (res.status === 200 && res.data?.result) {
        const notes = res.data?.result?.notes || res.data?.message || 'Sinkronisasi berhasil.';
        setFeedback({ type: 'success', message: notes });
        await fetchSyncStatus();
        if (onSyncCompleted) onSyncCompleted();
        return;
      }

      // Polling status setiap 2.5 detik sampai worker background selesai
      const maxAttempts = 72; // maksimal 3 menit
      for (let attempt = 0; attempt < maxAttempts; attempt++) {
        await new Promise((resolve) => setTimeout(resolve, 2500));
        const statusRes = await apiClient.get<SyncOverviewResponse>('/master-buka-toko/sync-logs/');
        setData(statusRes.data);

        const summary = statusRes.data?.summary;
        if (!summary?.is_syncing) {
          if (summary?.last_sync_error || summary?.last_sync_status === 'failed') {
            setFeedback({
              type: 'error',
              message: summary?.last_sync_error || summary?.last_sync_notes || 'Sinkronisasi gagal.',
            });
          } else {
            setFeedback({
              type: 'success',
              message: summary?.last_sync_notes || 'Sinkronisasi Master Buka Toko selesai.',
            });
          }
          if (onSyncCompleted) onSyncCompleted();
          return;
        }
      }

      setFeedback({
        type: 'error',
        message: 'Proses sinkronisasi masih berjalan di server. Klik Refresh Log beberapa saat lagi.',
      });
    } catch (err: any) {
      setFeedback({
        type: 'error',
        message:
          err?.response?.data?.detail ||
          `Gagal memulai sinkronisasi target "${target}" (${err?.message || 'Network/Server Error'}).`,
      });
      await fetchSyncStatus();
    } finally {
      setSyncingTarget(null);
    }
  };

  const summary = data?.summary;
  const bankUlokConfigured = summary?.bank_ulok_configured ?? false;

  const statusBadge = (st: string | null | undefined) => {
    if (st === 'success') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
          <CheckCircle2 className="w-3 h-3" /> SUCCESS
        </span>
      );
    }
    if (st === 'partial') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
          <AlertCircle className="w-3 h-3" /> PARTIAL
        </span>
      );
    }
    if (st === 'failed') {
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
          <AlertCircle className="w-3 h-3" /> FAILED
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-600">
        BELUM ADA LOG
      </span>
    );
  };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden mb-5">
      {/* Header Bar */}
      <div className="px-4 py-3 bg-slate-50/80 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#0066B3]/10 text-[#0066B3] flex items-center justify-center">
            <Database className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xs font-extrabold uppercase tracking-wider text-slate-800">
                One-Way Mirroring Pipeline (Google Sheets → Supabase)
              </h2>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-sky-50 text-[#0066B3] border border-sky-200">
                <ShieldCheck className="w-3 h-3" /> SUPERADMIN ONLY
              </span>
            </div>
            <p className="text-[11px] text-slate-500">
              Read-only mirroring otomatis &amp; manual tanpa mengubah sumber spreadsheet.
            </p>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={Boolean(syncingTarget)}
            onClick={() => handleTriggerSync('all')}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold bg-[#0066B3] text-white hover:bg-[#005291] disabled:opacity-50 transition cursor-pointer"
          >
            {syncingTarget === 'all' ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <RefreshCw className="w-3.5 h-3.5" />
            )}
            <span>Sync Semua</span>
          </button>

          <button
            type="button"
            disabled={Boolean(syncingTarget)}
            onClick={() => handleTriggerSync('gm')}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border transition cursor-pointer disabled:opacity-50 ${
              activeTarget === 'gm'
                ? 'bg-sky-50 border-[#0066B3] text-[#0066B3]'
                : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            {syncingTarget === 'gm' && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            <span>Sync GM</span>
          </button>

          <button
            type="button"
            disabled={Boolean(syncingTarget) || !bankUlokConfigured}
            onClick={() => handleTriggerSync('bank_ulok')}
            title={
              bankUlokConfigured
                ? 'Sinkronisasi tabel Bank ULOK'
                : 'SPREADSHEET_BANK_ULOK_ID belum dikonfigurasi'
            }
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border transition disabled:opacity-50 ${
              bankUlokConfigured
                ? activeTarget === 'bank_ulok'
                  ? 'bg-sky-50 border-[#0066B3] text-[#0066B3] cursor-pointer'
                  : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer'
                : 'bg-slate-50 border-slate-200 text-slate-400 cursor-not-allowed'
            }`}
          >
            {syncingTarget === 'bank_ulok' && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            <span>Sync Bank ULOK</span>
            {!bankUlokConfigured && (
              <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-amber-100 text-amber-800">
                PENDING ID
              </span>
            )}
          </button>

          <button
            type="button"
            disabled={Boolean(syncingTarget)}
            onClick={() => handleTriggerSync('ebt')}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border transition cursor-pointer disabled:opacity-50 ${
              activeTarget === 'ebt'
                ? 'bg-sky-50 border-[#0066B3] text-[#0066B3]'
                : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
            }`}
          >
            {syncingTarget === 'ebt' && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            <span>Sync EBT</span>
          </button>

          <button
            type="button"
            onClick={() => setShowLogs((prev) => !prev)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 text-slate-700 hover:bg-slate-200 transition cursor-pointer"
          >
            <History className="w-3.5 h-3.5" />
            <span>{showLogs ? 'Tutup Log Audit' : `Log Audit (${data?.logs.length ?? 0})`}</span>
          </button>
        </div>
      </div>

      {/* Feedback Banner */}
      {feedback && (
        <div
          className={`px-4 py-2.5 text-xs flex items-start gap-2 border-b ${
            feedback.type === 'success'
              ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
              : 'bg-rose-50 text-rose-800 border-rose-200'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5 text-emerald-600" />
          ) : (
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
          )}
          <span className="font-medium break-all">{feedback.message}</span>
        </div>
      )}

      {/* 4 Summary Metric Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-slate-100">
        <div className="p-3.5">
          <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Grand Map (GM)
          </p>
          <p className="text-xl font-extrabold text-slate-900 mt-0.5">
            {loading ? '...' : (summary?.gm_count ?? 0).toLocaleString('id-ID')}
          </p>
          <p className="text-[11px] text-emerald-600 font-medium mt-0.5">Sheet Terhubung</p>
        </div>

        <div className="p-3.5">
          <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Bank ULOK
          </p>
          <p className="text-xl font-extrabold text-slate-900 mt-0.5">
            {loading ? '...' : (summary?.bank_ulok_count ?? 0).toLocaleString('id-ID')}
          </p>
          <p
            className={`text-[11px] font-medium mt-0.5 ${
              bankUlokConfigured ? 'text-emerald-600' : 'text-amber-600'
            }`}
          >
            {bankUlokConfigured ? 'Sheet Terhubung' : 'Menunggu SPREADSHEET_BANK_ULOK_ID'}
          </p>
        </div>

        <div className="p-3.5">
          <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Evaluasi Buka Toko (EBT)
          </p>
          <p className="text-xl font-extrabold text-slate-900 mt-0.5">
            {loading ? '...' : (summary?.ebt_count ?? 0).toLocaleString('id-ID')}
          </p>
          <p className="text-[11px] text-emerald-600 font-medium mt-0.5">Sheet Terhubung</p>
        </div>

        <div className="p-3.5">
          <div className="flex items-center justify-between gap-2">
            <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
              Sync Terakhir
            </p>
            {statusBadge(summary?.last_sync_status)}
          </div>
          <p className="text-xs font-bold text-slate-800 mt-1.5 flex items-center gap-1">
            <Clock className="w-3.5 h-3.5 text-slate-400 shrink-0" />
            <span>{loading ? '...' : formatDateTimeWib(summary?.last_sync_at)}</span>
          </p>
          <p className="text-[11px] text-slate-500 truncate mt-0.5" title={summary?.last_sync_notes || ''}>
            {summary?.last_sync_notes || 'Belum ada riwayat eksekusi'}
          </p>
        </div>
      </div>

      {/* Collapsible Audit Log Table */}
      {showLogs && (
        <div className="border-t border-slate-200 bg-slate-50/40 p-4">
          <div className="flex items-center justify-between mb-2.5">
            <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
              Riwayat Eksekusi Sinkronisasi (20 Terakhir — public.sync_batch_log)
            </h3>
            <button
              type="button"
              onClick={fetchSyncStatus}
              className="text-[11px] font-semibold text-[#0066B3] hover:underline cursor-pointer"
            >
              Refresh Log
            </button>
          </div>
          <div className="overflow-x-auto bg-white rounded-lg border border-slate-200">
            <table className="min-w-full text-xs">
              <thead className="bg-slate-100 text-slate-600 font-bold uppercase text-[10px]">
                <tr>
                  <th className="px-3 py-2 text-left">Waktu Mulai</th>
                  <th className="px-3 py-2 text-left">Status</th>
                  <th className="px-3 py-2 text-left">Mode</th>
                  <th className="px-3 py-2 text-right">GM (Up/Skip)</th>
                  <th className="px-3 py-2 text-right">ULOK (Up/Skip)</th>
                  <th className="px-3 py-2 text-right">EBT (Up/Skip)</th>
                  <th className="px-3 py-2 text-left">Triggered By</th>
                  <th className="px-3 py-2 text-left">Catatan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.logs ?? []).length === 0 ? (
                  <tr>
                    <td colSpan={8} className="px-3 py-6 text-center text-slate-500">
                      Belum ada catatan sinkronisasi di public.sync_batch_log.
                    </td>
                  </tr>
                ) : (
                  data?.logs.map((log) => (
                    <tr key={log.id} className="hover:bg-slate-50">
                      <td className="px-3 py-2 whitespace-nowrap text-slate-700 font-medium">
                        {formatDateTimeWib(log.started_at)}
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap">{statusBadge(log.status)}</td>
                      <td className="px-3 py-2 whitespace-nowrap text-slate-600 font-mono text-[11px]">
                        {log.schedule_mode}
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap text-right font-mono">
                        <span className="text-emerald-700 font-bold">{log.gm_upserted}</span> /{' '}
                        <span className="text-slate-400">{log.gm_skipped}</span>
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap text-right font-mono">
                        <span className="text-emerald-700 font-bold">{log.ulok_upserted}</span> /{' '}
                        <span className="text-slate-400">{log.ulok_skipped}</span>
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap text-right font-mono">
                        <span className="text-emerald-700 font-bold">{log.ebt_upserted}</span> /{' '}
                        <span className="text-slate-400">{log.ebt_skipped}</span>
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap text-slate-700 font-medium">
                        {log.triggered_by}
                      </td>
                      <td className="px-3 py-2 text-slate-600 max-w-md truncate" title={log.notes || ''}>
                        {log.notes || '-'}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
