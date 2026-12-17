  import React, { useCallback, useEffect, useRef, useState } from 'react';
  import { useNavigate } from 'react-router-dom';
  import {
    AlertCircle,
    CheckCircle2,
    Edit3,
    FileEdit,
    Loader2,
    Lock,
    RefreshCw,
    Search,
    Send,
    X,
  } from 'lucide-react';
  import apiClient from '../../../api/client';
  import { useAuth } from '../../../context/AuthContext';
  import type { AdminStoreSearchItem, BranchOption } from '../../../types/adminMasterToko';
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
      className: 'bg-sky-50 text-brand-blue border border-sky-200',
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
  }

  export const EditMasterTokoTab: React.FC = () => {
    const { user } = useAuth();
    const navigate = useNavigate();

    const isCabangRole = user?.role === 'CABANG';
    const lockedBranchCode = isCabangRole
      ? (user?.kode_cabang || user?.username || '').trim().toUpperCase()
      : '';

    // Pencarian & multiselect toko
    const [searchQuery, setSearchQuery] = useState<string>('');
    const [branchFilter, setBranchFilter] = useState<string>(lockedBranchCode);
    const [branches, setBranches] = useState<BranchOption[]>([]);
    const [storeOptions, setStoreOptions] = useState<AdminStoreSearchItem[]>([]);
    const [searching, setSearching] = useState<boolean>(false);
    const [selectedStores, setSelectedStores] = useState<AdminStoreSearchItem[]>([]);
    const [submittingRequest, setSubmittingRequest] = useState<boolean>(false);

    // Daftar tiket request edit toko
    const [requests, setRequests] = useState<StoreEditRequestItem[]>([]);
    const [loadingRequests, setLoadingRequests] = useState<boolean>(true);
    const [tableFilter, setTableFilter] = useState<string>('');

    const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
    const mountedRef = useRef<boolean>(true);

    const fetchStoreOptions = useCallback(
      async (overrideQ?: string, overrideBranch?: string) => {
        setSearching(true);
        try {
          const qVal = overrideQ !== undefined ? overrideQ : searchQuery;
          const bVal = isCabangRole
            ? lockedBranchCode
            : overrideBranch !== undefined
              ? overrideBranch
              : branchFilter;

          const { data } = await apiClient.get<{
            count: number;
            results: AdminStoreSearchItem[];
            branches: BranchOption[];
            locked_branch_id?: string | null;
          }>('/admin/master-toko/stores/', {
            params: { q: qVal, branch_id: bVal, limit: 50 },
          });
          if (!mountedRef.current) return;
          setStoreOptions(data.results || []);
          if (data.branches?.length) {
            setBranches(data.branches);
          }
          if (data.locked_branch_id) {
            setBranchFilter(data.locked_branch_id);
          }
        } catch {
          if (!mountedRef.current) return;
          setFeedback({ type: 'error', message: 'Gagal memuat daftar toko untuk pencarian.' });
        } finally {
          if (mountedRef.current) setSearching(false);
        }
      },
      [branchFilter, isCabangRole, lockedBranchCode, searchQuery]
    );

    const fetchRequests = useCallback(async (silent = false) => {
      if (!silent) setLoadingRequests(true);
      try {
        const { data } = await apiClient.get<{
          count: number;
          results: StoreEditRequestItem[];
        }>('/admin/master-toko/store-edit-requests/', {
          params: { limit: 100 },
          // @ts-expect-error custom flag handled in client interceptor
          skipErrorRedirect: silent,
        });
        if (!mountedRef.current) return;
        setRequests(data.results || []);
      } catch {
        if (!silent && mountedRef.current) {
          setFeedback({ type: 'error', message: 'Gagal memuat daftar request edit toko.' });
        }
      } finally {
        if (!silent && mountedRef.current) setLoadingRequests(false);
      }
    }, []);

    useEffect(() => {
      mountedRef.current = true;
      void fetchStoreOptions('', lockedBranchCode);
      void fetchRequests(false);

      const intervalId = window.setInterval(() => {
        if (document.visibilityState === 'visible') {
          void fetchRequests(true);
        }
      }, 30000);

      return () => {
        mountedRef.current = false;
        window.clearInterval(intervalId);
      };
    }, [fetchRequests, fetchStoreOptions, lockedBranchCode]);

    const handleSearchSubmit = (e: React.FormEvent) => {
      e.preventDefault();
      void fetchStoreOptions(searchQuery, branchFilter);
    };

    const toggleSelectStore = (store: AdminStoreSearchItem) => {
      setSelectedStores((prev) => {
        const exists = prev.some((s) => s.kdtk === store.kdtk);
        if (exists) return prev.filter((s) => s.kdtk !== store.kdtk);
        return [...prev, store];
      });
    };

    const removeSelectedChip = (kdtk: string) => {
      setSelectedStores((prev) => prev.filter((s) => s.kdtk !== kdtk));
    };

    const handleBulkRequest = async () => {
      if (selectedStores.length === 0) return;
      setFeedback(null);
      setSubmittingRequest(true);

      const successes: string[] = [];
      const errors: string[] = [];

      for (const store of selectedStores) {
        try {
          await apiClient.post('/admin/master-toko/store-edit-requests/', {
            kdtk: store.kdtk,
          });
          successes.push(store.kdtk);
        } catch (err: unknown) {
          const msg =
            (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
            `Gagal mengajukan ${store.kdtk}`;
          errors.push(`${store.kdtk}: ${msg}`);
        }
      }

      setSubmittingRequest(false);

      if (successes.length > 0) {
        setSelectedStores((prev) => prev.filter((s) => !successes.includes(s.kdtk)));
        await fetchRequests(false);
      }

      if (errors.length === 0) {
        setFeedback({
          type: 'success',
          message: `${successes.length} request edit toko berhasil diajukan (${successes.join(', ')}). Menunggu persetujuan LOCAM / Superadmin.`,
        });
      } else if (successes.length > 0) {
        setFeedback({
          type: 'error',
          message: `Berhasil: ${successes.join(', ')}. Gagal: ${errors.join(' | ')}`,
        });
      } else {
        setFeedback({
          type: 'error',
          message: errors.join(' | '),
        });
      }
    };

    const filteredRequests = requests.filter((item) => {
      // Tampilkan hanya tiket aktif (REQUESTED, ALLOWED, EDITED) di halaman pengaju
      if (!['REQUESTED', 'ALLOWED', 'EDITED'].includes(item.status)) {
        return false;
      }
      const q = tableFilter.trim().toLowerCase();
      if (!q) return true;
      const hay = `${item.kdtk} ${item.store_name || ''} ${item.branch_id} ${item.status}`.toLowerCase();
      return hay.includes(q);
    });

    return (
      <div className="space-y-6">
        {/* 1. HEADER */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-[10px] font-extrabold uppercase tracking-[0.18em] text-brand-blue">
              {isCabangRole ? `MASTER TOKO CABANG — ${lockedBranchCode}` : 'ADMINISTRATOR — MASTER TOKO'}
            </span>
            <h1 className="text-lg md:text-xl font-extrabold text-slate-900 mt-0.5 flex items-center gap-2">
              <FileEdit className="w-5 h-5 text-brand-blue" /> Request Edit Master Toko
            </h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Ajukan izin edit toko ke LOCAM / Superadmin. Tombol <strong>Edit</strong> akan aktif otomatis setelah status berubah menjadi <strong>Allowed</strong>.
            </p>
          </div>

          <div className="flex items-center gap-2">
            {isCabangRole && lockedBranchCode && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-50 text-brand-blue border border-sky-200 text-xs font-bold">
                <Lock className="w-3.5 h-3.5" /> Scope Cabang: {lockedBranchCode}
              </span>
            )}
            <button
              type="button"
              onClick={() => void fetchRequests(false)}
              disabled={loadingRequests}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 cursor-pointer transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingRequests ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>

        {/* 2. AREA FILTER & PENGAJUAN REQUEST (Multiselect + Chips + Tombol Request) */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-extrabold uppercase tracking-wider text-slate-800 flex items-center gap-2">
              <Search className="w-4 h-4 text-brand-blue" /> Cari &amp; Pilih Toko (Multiselect)
            </h2>
            <span className="text-[11px] text-slate-500">
              {searching ? 'Mencari toko...' : `${storeOptions.length} toko ditemukan`}
            </span>
          </div>

          <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="md:col-span-2 flex gap-2">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Ketik KDTK, LOC ID, atau Nama Toko..."
                className="flex-1 px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30 focus:border-brand-blue"
              />
              <button
                type="submit"
                disabled={searching}
                className="px-4 py-2 rounded-lg bg-brand-blue hover:bg-[#005291] text-white font-bold cursor-pointer transition shrink-0"
              >
                {searching ? '...' : 'Search'}
              </button>
            </div>

            <div>
              <select
                value={isCabangRole ? lockedBranchCode : branchFilter}
                disabled={isCabangRole}
                onChange={(e) => {
                  const nextBranch = e.target.value;
                  setBranchFilter(nextBranch);
                  void fetchStoreOptions(searchQuery, nextBranch);
                }}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white disabled:bg-slate-100 disabled:text-slate-600 focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              >
                {!isCabangRole && <option value="">Semua Cabang</option>}
                {branches.map((b) => (
                  <option key={b.branch_id} value={b.branch_id}>
                    {b.branch_id} — {b.name}
                  </option>
                ))}
              </select>
            </div>
          </form>

          {/* Daftar Hasil Pencarian (Multiselect Checkboxes) */}
          <div className="border border-slate-200 rounded-lg max-h-52 overflow-y-auto divide-y divide-slate-100">
            {storeOptions.length === 0 ? (
              <div className="p-4 text-center text-xs text-slate-400">
                {searching ? 'Memuat daftar toko...' : 'Tidak ada toko yang sesuai pencarian.'}
              </div>
            ) : (
              storeOptions.map((st) => {
                const isChecked = selectedStores.some((s) => s.kdtk === st.kdtk);
                return (
                  <label
                    key={st.kdtk}
                    className={`flex items-center justify-between gap-3 px-3.5 py-2.5 text-xs cursor-pointer transition ${
                      isChecked ? 'bg-sky-50/70' : 'hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleSelectStore(st)}
                        className="w-4 h-4 rounded border-slate-300 text-brand-blue focus:ring-brand-blue"
                      />
                      <div className="min-w-0">
                        <span className="font-mono font-bold text-brand-blue">{st.kdtk}</span>
                        <span className="mx-1.5 text-slate-300">-</span>
                        <span className="font-semibold text-slate-800">{st.store_name}</span>
                      </div>
                    </div>
                    <span className="shrink-0 text-[11px] font-mono text-slate-500">
                      {st.branch_id} • {st.status}
                    </span>
                  </label>
                );
              })
            )}
          </div>

          {/* Bar Horizontal Filter Aktif (Selected Chips) + Tombol Request */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-2 border-t border-slate-100">
            <div className="flex flex-wrap items-center gap-2 min-h-8.5">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider shrink-0">
                Filter Aktif ({selectedStores.length}):
              </span>
              {selectedStores.length === 0 ? (
                <span className="text-xs text-slate-400 italic">Belum ada toko dipilih</span>
              ) : (
                selectedStores.map((st) => (
                  <span
                    key={st.kdtk}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-sky-50 text-brand-blue border border-sky-200 text-xs font-semibold"
                  >
                    <span className="font-mono font-bold">{st.kdtk}</span> - {st.store_name}
                    <button
                      type="button"
                      onClick={() => removeSelectedChip(st.kdtk)}
                      className="p-0.5 rounded-full hover:bg-sky-200/70 transition cursor-pointer"
                      title="Hapus pilihan"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))
              )}
            </div>

            <button
              type="button"
              disabled={selectedStores.length === 0 || submittingRequest}
              onClick={() => void handleBulkRequest()}
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg bg-brand-blue hover:bg-[#005291] disabled:opacity-50 text-white text-xs font-extrabold uppercase tracking-wider cursor-pointer transition shrink-0 shadow-xs"
            >
              {submittingRequest ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Send className="w-3.5 h-3.5" />
              )}
              {submittingRequest ? 'Mengajukan...' : `Request (${selectedStores.length})`}
            </button>
          </div>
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
                <AlertCircle className="w-4 h-4 shrink-0 text-brand-red mt-0.5" />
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

        {/* 3. TABEL REQUEST EDIT STORE (Fixed-Height Scrollable, max ~10 rows) */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-100 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xs font-extrabold uppercase tracking-wider text-slate-800">
                Tabel Request Edit Store ({filteredRequests.length})
              </h2>
              <p className="text-[11px] text-slate-500 mt-0.5">
                Auto-refresh setiap 30 detik saat tab aktif.
              </p>
            </div>
            <div className="relative w-full sm:w-64">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={tableFilter}
                onChange={(e) => setTableFilter(e.target.value)}
                placeholder="Filter KDTK / Nama / Status..."
                className="w-full pl-8 pr-3 py-1.5 text-xs border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>
          </div>

          <div className="overflow-x-auto max-h-120 overflow-y-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead className="sticky top-0 z-10 bg-slate-900 text-white text-[10px] font-extrabold uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4">KDTK - Nama Toko</th>
                  <th className="py-3 px-4 whitespace-nowrap">Request Date</th>
                  <th className="py-3 px-4 text-center whitespace-nowrap">Status</th>
                  <th className="py-3 px-4 text-right whitespace-nowrap">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loadingRequests && requests.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="py-10 text-center text-slate-400">
                      Memuat daftar request edit toko...
                    </td>
                  </tr>
                ) : filteredRequests.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="py-10 text-center text-slate-400">
                      Belum ada request edit aktif. Pilih toko di atas dan klik <strong>Request</strong> untuk mengajukan.
                    </td>
                  </tr>
                ) : (
                  filteredRequests.map((item) => {
                    const badge = STATUS_BADGE_MAP[item.status] || {
                      label: item.status,
                      className: 'bg-slate-100 text-slate-700',
                    };
                    const canEdit = item.status === 'ALLOWED';

                    return (
                      <tr key={item.id} className="hover:bg-slate-50 transition">
                        <td className="py-3 px-4">
                          <span className="font-mono font-bold text-brand-blue">{item.kdtk}</span>
                          <span className="mx-1.5 text-slate-300">-</span>
                          <span className="font-semibold text-slate-800">{item.store_name || '-'}</span>
                        </td>
                        <td className="py-3 px-4 font-mono text-slate-600 whitespace-nowrap">
                          {formatDateTime(item.requested_at)}
                        </td>
                        <td className="py-3 px-4 text-center whitespace-nowrap">
                          <span
                            className={`inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold ${badge.className}`}
                          >
                            {badge.label}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-right whitespace-nowrap">
                          <button
                            type="button"
                            disabled={!canEdit}
                            onClick={() =>
                              navigate(
                                `/master-toko/admin/store/${encodeURIComponent(item.kdtk)}/edit`,
                                { state: { requestId: item.id } }
                              )
                            }
                            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition ${
                              canEdit
                                ? 'bg-brand-blue hover:bg-[#005291] text-white cursor-pointer shadow-2xs'
                                : 'bg-slate-100 text-slate-400 cursor-not-allowed'
                            }`}
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                            Edit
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
