import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  Check,
  CheckCircle2,
  CheckSquare,
  Eye,
  Loader2,
  RefreshCw,
  Search,
  X,
  XCircle,
} from 'lucide-react';
import apiClient from '../../../api/client';
import { useAuth } from '../../../context/AuthContext';
import type { StoreEditRequestItem, StoreEditRequestStatus } from '../../../types/storeEditWorkflow';

const STATUS_BADGE_MAP: Record<StoreEditRequestStatus, { label: string; className: string }> = {
  REQUESTED: {
    label: 'Requested',
    className: 'bg-amber-50 text-amber-800 border border-amber-200',
  },
  ALLOWED: {
    label: 'Allowed',
    className: 'bg-emerald-50 text-emerald-800 border border-emerald-200',
  },
  EDITED: {
    label: 'Edited',
    className: 'bg-sky-50 text-[#0066B3] border border-sky-200',
  },
  PUBLISHED: {
    label: 'Published',
    className: 'bg-slate-100 text-slate-700 border border-slate-200',
  },
  REJECTED: {
    label: 'Rejected',
    className: 'bg-red-50 text-red-700 border border-red-200',
  },
  REVERTED: {
    label: 'Reverted',
    className: 'bg-orange-50 text-orange-700 border border-orange-200',
  },
};

function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export const ApprovalEditTokoPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const isSuperadmin = Boolean(user?.is_superadmin);
  const canAccess = isSuperadmin || user?.role === 'LOCAM';

  const [items, setItems] = useState<StoreEditRequestItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [actingId, setActingId] = useState<number | null>(null);
  const [branchFilter, setBranchFilter] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const mountedRef = useRef<boolean>(true);

  const fetchList = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const { data } = await apiClient.get<{
        count: number;
        results: StoreEditRequestItem[];
      }>('/admin/master-toko/store-edit-requests/', {
        params: {
          limit: 200,
          ...(branchFilter ? { branch_id: branchFilter } : {}),
          ...(statusFilter ? { status: statusFilter } : {}),
        },
        // @ts-expect-error custom flag handled in client interceptor
        skipErrorRedirect: silent,
      });
      if (!mountedRef.current) return;
      setItems(data.results || []);
    } catch {
      if (!silent && mountedRef.current) {
        setFeedback({ type: 'error', message: 'Gagal memuat daftar Approval Edit Toko.' });
      }
    } finally {
      if (!silent && mountedRef.current) setLoading(false);
    }
  }, [branchFilter, statusFilter]);

  useEffect(() => {
    if (!canAccess) return;
    mountedRef.current = true;
    void fetchList(false);

    const intervalId = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        void fetchList(true);
      }
    }, 30000);

    return () => {
      mountedRef.current = false;
      window.clearInterval(intervalId);
    };
  }, [canAccess, fetchList]);

  if (!canAccess) {
    return (
      <div className="bg-white rounded-xl border border-red-200 p-8 text-center text-xs text-red-700">
        Halaman ini hanya dapat diakses oleh role <strong>LOCAM</strong> dan <strong>SUPERADMIN</strong>.
      </div>
    );
  }

  const branchOptions = Array.from(new Set(items.map((i) => i.branch_id).filter(Boolean))).sort();

  const handleApprove = async (item: StoreEditRequestItem) => {
    setActingId(item.id);
    setFeedback(null);
    try {
      const { data } = await apiClient.post<{ detail?: string }>(
        `/admin/master-toko/store-edit-requests/${item.id}/approve/`
      );
      setFeedback({
        type: 'success',
        message: data.detail || `Request #${item.id} (${item.kdtk}) berhasil di-approve.`,
      });
      await fetchList(true);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        `Gagal approve request #${item.id}.`;
      setFeedback({ type: 'error', message: msg });
    } finally {
      setActingId(null);
    }
  };

  const handleReject = async (item: StoreEditRequestItem) => {
    const reason = window.prompt(
      `Tolak request edit toko ${item.kdtk} (${item.store_name || '-'})? Masukkan alasan penolakan (opsional):`,
      ''
    );
    if (reason === null) return;

    setActingId(item.id);
    setFeedback(null);
    try {
      const { data } = await apiClient.post<{ detail?: string }>(
        `/admin/master-toko/store-edit-requests/${item.id}/reject/`,
        { reason }
      );
      setFeedback({
        type: 'success',
        message: data.detail || `Request #${item.id} (${item.kdtk}) telah di-reject.`,
      });
      await fetchList(true);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        `Gagal reject request #${item.id}.`;
      setFeedback({ type: 'error', message: msg });
    } finally {
      setActingId(null);
    }
  };

  const filteredItems = items.filter((item) => {
    if (!isSuperadmin && !['REQUESTED', 'ALLOWED', 'EDITED'].includes(item.status)) {
      return false;
    }
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    const hay = `${item.kdtk} ${item.store_name || ''} ${item.branch_id} ${item.requested_by_name || ''} ${item.status}`.toLowerCase();
    return hay.includes(q);
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[10px] font-extrabold uppercase tracking-[0.18em] text-[#0066B3]">
            {isSuperadmin ? 'SUPERADMIN — ANTREAN & FULL HISTORY' : 'LOCAM — ANTREAN APPROVAL CABANG'}
          </span>
          <h1 className="text-lg md:text-xl font-extrabold text-slate-900 mt-0.5 flex items-center gap-2">
            <CheckSquare className="w-5 h-5 text-[#0066B3]" /> Approval Edit Toko
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            {isSuperadmin
              ? 'Kelola seluruh request edit aktif maupun arsip riwayat Published, Rejected, dan Reverted dari seluruh cabang.'
              : 'Proses izin edit toko dari cabang di bawah wilayah Anda sebelum perubahan di-publish ke Master Toko.'}
          </p>
        </div>

        <button
          type="button"
          onClick={() => void fetchList(false)}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 cursor-pointer transition"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Feedback Banner */}
      {feedback && (
        <div
          className={`p-3.5 rounded-xl border flex items-start justify-between gap-2.5 text-xs font-medium ${
            feedback.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          <div className="flex items-start gap-2.5">
            {feedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600 mt-0.5" />
            ) : (
              <AlertCircle className="w-4 h-4 shrink-0 text-[#E31E24] mt-0.5" />
            )}
            <span>{feedback.message}</span>
          </div>
          <button
            type="button"
            onClick={() => setFeedback(null)}
            className="p-0.5 rounded hover:bg-black/5 cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-2xs grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Cari KDTK, Nama Toko, Pengaju..."
            className="w-full pl-8 pr-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
          />
        </div>

        <select
          value={branchFilter}
          onChange={(e) => setBranchFilter(e.target.value)}
          className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
        >
          <option value="">Semua Cabang</option>
          {branchOptions.map((b) => (
            <option key={b} value={b}>
              Cabang {b}
            </option>
          ))}
        </select>

        {isSuperadmin && (
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
          >
            <option value="">Semua Status (Aktif + History)</option>
            <option value="REQUESTED">Requested</option>
            <option value="ALLOWED">Allowed</option>
            <option value="EDITED">Edited</option>
            <option value="PUBLISHED">Published</option>
            <option value="REJECTED">Rejected</option>
            <option value="REVERTED">Reverted</option>
          </select>
        )}
      </div>

      {/* Tabel Approval Edit Store */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-xs font-extrabold uppercase tracking-wider text-slate-800">
            Tabel Approval Edit Store ({filteredItems.length})
          </h2>
          <span className="text-[11px] text-slate-500">Auto-refresh 30 detik</span>
        </div>

        <div className="overflow-x-auto max-h-[540px] overflow-y-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="sticky top-0 z-10 bg-slate-900 text-white text-[10px] font-extrabold uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">KDTK - Nama</th>
                <th className="py-3 px-4 whitespace-nowrap">Request Date</th>
                <th className="py-3 px-4 text-center whitespace-nowrap">Status</th>
                {isSuperadmin && (
                  <>
                    <th className="py-3 px-4 whitespace-nowrap">Published Date</th>
                    <th className="py-3 px-4 whitespace-nowrap">Published By</th>
                  </>
                )}
                <th className="py-3 px-4 text-right whitespace-nowrap">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && items.length === 0 ? (
                <tr>
                  <td colSpan={isSuperadmin ? 6 : 4} className="py-10 text-center text-slate-400">
                    Memuat antrean approval...
                  </td>
                </tr>
              ) : filteredItems.length === 0 ? (
                <tr>
                  <td colSpan={isSuperadmin ? 6 : 4} className="py-10 text-center text-slate-400">
                    Tidak ada tiket approval edit toko yang sesuai filter.
                  </td>
                </tr>
              ) : (
                filteredItems.map((item) => {
                  const badge = STATUS_BADGE_MAP[item.status] || {
                    label: item.status,
                    className: 'bg-slate-100 text-slate-700',
                  };
                  const isBusy = actingId === item.id;

                  return (
                    <tr key={item.id} className="hover:bg-slate-50 transition">
                      <td className="py-3 px-4">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono font-bold text-[#0066B3]">{item.kdtk}</span>
                          <span className="text-slate-300">-</span>
                          <span className="font-semibold text-slate-800">{item.store_name || '-'}</span>
                          <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-mono text-[10px] font-bold">
                            {item.branch_id}
                          </span>
                        </div>
                      </td>

                      <td className="py-3 px-4 whitespace-nowrap">
                        <div className="font-mono text-slate-700">{formatDateTime(item.requested_at)}</div>
                        <div className="text-[11px] text-slate-500">
                          {item.requested_by_name || item.requested_by_nik}
                        </div>
                      </td>

                      <td className="py-3 px-4 text-center whitespace-nowrap">
                        <span
                          className={`inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold ${badge.className}`}
                        >
                          {badge.label}
                        </span>
                      </td>

                      {isSuperadmin && (
                        <>
                          <td className="py-3 px-4 font-mono text-slate-600 whitespace-nowrap">
                            {item.status === 'PUBLISHED' ? formatDateTime(item.published_at) : '—'}
                          </td>
                          <td className="py-3 px-4 text-slate-700 whitespace-nowrap">
                            {item.status === 'PUBLISHED'
                              ? item.published_by_name
                                ? `${item.published_by_name} (${item.published_by_nik || '-'})`
                                : item.published_by_nik || '—'
                              : '—'}
                          </td>
                        </>
                      )}

                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        {item.status === 'REQUESTED' && (
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => void handleApprove(item)}
                              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-bold cursor-pointer transition"
                            >
                              {isBusy ? (
                                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                              ) : (
                                <Check className="w-3.5 h-3.5" />
                              )}
                              Approve
                            </button>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => void handleReject(item)}
                              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white text-xs font-bold cursor-pointer transition"
                            >
                              <XCircle className="w-3.5 h-3.5" />
                              Reject
                            </button>
                          </div>
                        )}

                        {item.status === 'ALLOWED' && (
                          <span className="inline-flex items-center px-2.5 py-1.5 rounded-lg bg-slate-100 text-slate-400 text-xs font-semibold cursor-not-allowed">
                            Menunggu Edit
                          </span>
                        )}

                        {(item.status === 'EDITED' ||
                          (isSuperadmin && (item.status === 'PUBLISHED' || item.status === 'REVERTED'))) && (
                          <button
                            type="button"
                            onClick={() => navigate(`/master-toko/admin/approval/${item.id}`)}
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] text-white text-xs font-bold cursor-pointer transition shadow-2xs"
                          >
                            <Eye className="w-3.5 h-3.5" />
                            Detail
                          </button>
                        )}

                        {item.status === 'REJECTED' && (
                          <span className="text-[11px] text-slate-400 italic">Ditolak</span>
                        )}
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
