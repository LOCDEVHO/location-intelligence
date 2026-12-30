import React, { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  FileSpreadsheet,
  Loader2,
  RefreshCw,
  X,
} from 'lucide-react';
import apiClient from '../../api/client';
import {
  NsaUnderCategoryMasterCard,
  type UnderCategoryItem,
} from '../../components/nsa/NsaUnderCategoryMasterCard';

interface NsaSessionItem {
  id: number;
  published_at: string;
  bulan_go_list?: string[];
  periode_evaluasi?: string | null;
  periode_spd_monthly: string;
  periode_pnl: string;
  is_active?: boolean;
  is_monthly_cutoff?: boolean;
  filled_count?: number;
  total_under?: number;
  progress_label?: string;
}

interface CategoryRecapItem {
  category_name: string;
  store_count: number;
  pct_share?: number;
}

interface NoticeModalState {
  type: 'success' | 'error';
  title: string;
  message: string;
}

const fmtDate = (iso?: string | null) => {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
};

const fmtGoItems = (list: string[] = []): string[] =>
  list.map((x) => {
    const d = new Date(`${x.slice(0, 10)}T00:00:00`);
    return Number.isNaN(d.getTime())
      ? x
      : d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
  });

export const ControlUnderStoresPage: React.FC = () => {
  const [sessions, setSessions] = useState<NsaSessionItem[]>([]);
  const [savedActiveId, setSavedActiveId] = useState<number | null>(null);
  const [draftActiveId, setDraftActiveId] = useState<number | null>(null);

  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
  const [recapItems, setRecapItems] = useState<CategoryRecapItem[]>([]);
  const [recapLoading, setRecapLoading] = useState(false);

  const [categories, setCategories] = useState<UnderCategoryItem[]>([]);
  const [publishingActive, setPublishingActive] = useState(false);
  const [busyXlsxId, setBusyXlsxId] = useState<number | null>(null);
  const [noticeModal, setNoticeModal] = useState<NoticeModalState | null>(null);

  const fetchCategoryRecap = useCallback(async (sessionId: number) => {
    setRecapLoading(true);
    try {
      const recapRes = await apiClient.get<{
        recap: Array<{ category_name: string; store_count: number; percentage: number }>;
      }>(`/reports/nsa/sessions/${sessionId}/category-recap/`);
      setRecapItems(
        (recapRes.data.recap || []).map((r) => ({
          category_name: r.category_name,
          store_count: r.store_count,
          pct_share: r.percentage,
        }))
      );
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Memuat Rekap',
        message: err?.response?.data?.detail || 'Gagal memuat rekap kategori under.',
      });
    } finally {
      setRecapLoading(false);
    }
  }, []);

  const loadAll = useCallback(async () => {
    try {
      const [sessRes, catRes] = await Promise.all([
        apiClient.get<{ results: NsaSessionItem[] }>('/reports/nsa/sessions/'),
        apiClient.get<{ results: UnderCategoryItem[] }>('/reports/nsa/categories/', {
          params: { include_inactive: '1' },
        }),
      ]);
      const sessList = sessRes.data.results || [];
      setSessions(sessList);
      setCategories(catRes.data.results || []);

      const currentActive = sessList.find((s) => s.is_active)?.id ?? null;
      setSavedActiveId(currentActive);
      setDraftActiveId(currentActive);

      if (sessList.length > 0) {
        setSelectedSessionId((prevId) => {
          const targetId =
            prevId && sessList.some((s) => s.id === prevId)
              ? prevId
              : currentActive ?? sessList[0].id;
          void fetchCategoryRecap(targetId);
          return targetId;
        });
      } else {
        setSelectedSessionId(null);
        setRecapItems([]);
      }
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Memuat Data',
        message: err?.response?.data?.detail || 'Gagal memuat data Control Under-Stores.',
      });
    }
  }, [fetchCategoryRecap]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const activeRecapSession =
    sessions.find((s) => s.id === selectedSessionId) || sessions[0] || null;

  const isDirty = draftActiveId !== savedActiveId;

  const handleToggleRow = (session: NsaSessionItem) => {
    setDraftActiveId((prev) => (prev === session.id ? null : session.id));
  };

  const handlePublishActive = async () => {
    if (sessions.length === 0) return;
    setPublishingActive(true);
    try {
      const targetId = draftActiveId ?? savedActiveId ?? sessions[0].id;
      const res = await apiClient.post<{ detail?: string; active_session_id?: number | null }>(
        `/reports/nsa/sessions/${targetId}/set-active/`,
        { deactivate_all: draftActiveId === null }
      );
      await loadAll();
      setNoticeModal({
        type: 'success',
        title: 'Berhasil',
        message:
          res.data?.detail ||
          (draftActiveId === null
            ? 'Seluruh sesi dinonaktifkan. Input cabang ditutup.'
            : `Sesi #${draftActiveId} berhasil diaktifkan untuk input cabang.`),
      });
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Mempublish Sesi Aktif',
        message:
          err?.response?.data?.detail ||
          'Terjadi kesalahan saat mengubah status sesi aktif.',
      });
    } finally {
      setPublishingActive(false);
    }
  };

  const handleDownloadUnderXlsx = async (session: NsaSessionItem) => {
    setBusyXlsxId(session.id);
    try {
      const res = await apiClient.get(
        `/reports/nsa/sessions/${session.id}/export-under-store-xlsx/`,
        { responseType: 'blob', timeout: 120000 }
      );
      const url = window.URL.createObjectURL(
        new Blob([res.data], {
          type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })
      );
      const a = document.createElement('a');
      a.href = url;
      a.download = `Report_Under_Store_Session_${session.id}_${session.periode_evaluasi || session.periode_spd_monthly}.xlsx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(url), 1000);
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Mengunduh XLSX',
        message:
          err?.response?.data?.detail || 'Gagal mengunduh Report Under-store XLSX.',
      });
    } finally {
      setBusyXlsxId(null);
    }
  };

  const handleCreateCategory = async (name: string) => {
    try {
      await apiClient.post('/reports/nsa/categories/', { name, is_active: true });
      await loadAll();
      setNoticeModal({
        type: 'success',
        title: 'Berhasil',
        message: `Kategori "${name}" berhasil ditambahkan.`,
      });
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Menambahkan Kategori',
        message: err?.response?.data?.detail || 'Gagal menambahkan kategori.',
      });
    }
  };

  const handleUpdateCategory = async (
    cat: UnderCategoryItem,
    payload: { name?: string; is_active?: boolean }
  ) => {
    try {
      await apiClient.patch(`/reports/nsa/categories/${cat.id}/`, payload);
      await loadAll();
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Memperbarui Kategori',
        message: err?.response?.data?.detail || 'Gagal memperbarui kategori.',
      });
    }
  };

  const handleDeleteCategory = async (cat: UnderCategoryItem) => {
    if (!window.confirm(`Hapus kategori "${cat.name}"?`)) return;
    try {
      await apiClient.delete(`/reports/nsa/categories/${cat.id}/`);
      await loadAll();
    } catch (err: any) {
      setNoticeModal({
        type: 'error',
        title: 'Gagal Menghapus Kategori',
        message: err?.response?.data?.detail || 'Gagal menghapus kategori.',
      });
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4 flex items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-extrabold text-slate-900">Control Under-Stores</h1>
          <p className="text-xs text-slate-500">
            Pilih satu sesi aktif melalui tabel Archive Publish, klik Publish untuk menerapkan ke cabang, pantau rekap kategori, dan atur master kategori penyebab under.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadAll()}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-bold border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Refresh</span>
        </button>
      </div>

      {/* Archive Publish & Active Session Table */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        <div className="px-4 py-3.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm md:text-base font-extrabold text-slate-900">
              Archive Publish &amp; Active Session
            </h2>
            <p className="text-[11px] text-slate-500 mt-0.5">
              Hanya 1 sesi yang dapat diaktifkan. Toggle switch lalu tekan{' '}
              <span className="font-bold text-slate-700">PUBLISH</span> untuk menyimpan perubahan.
            </p>
          </div>

          <button
            type="button"
            onClick={() => void handlePublishActive()}
            disabled={publishingActive || !isDirty}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-extrabold tracking-wider bg-brand-blue text-white hover:opacity-95 disabled:opacity-50 cursor-pointer"
          >
            {publishingActive && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
            <span>{publishingActive ? 'PROSES...' : 'PUBLISH'}</span>
          </button>
        </div>

        <div className="overflow-x-auto max-h-[320px] overflow-y-auto">
          <table className="w-full min-w-[820px] text-xs border-collapse">
            <thead className="sticky top-0 z-10">
              <tr className="bg-slate-900 text-white text-[10px] font-bold uppercase tracking-wider">
                <th className="px-3 py-3 text-center">Publish Date</th>
                <th className="px-3 py-3 text-center">Periode Evaluasi</th>
                <th className="px-3 py-3 text-center">Bulan GO</th>
                <th className="px-3 py-3 text-center">Progress</th>
                <th className="px-3 py-3 text-center">Status</th>
                <th className="px-3 py-3 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {sessions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                    Belum ada sesi publish.
                  </td>
                </tr>
              ) : (
                sessions.map((s) => {
                  const isDraftActive = draftActiveId === s.id;
                  const isSavedActive = savedActiveId === s.id;
                  const goItems = fmtGoItems(s.bulan_go_list || []);
                  const prog =
                    s.progress_label ?? `${s.filled_count ?? 0}/${s.total_under ?? 0}`;

                  return (
                    <tr
                      key={s.id}
                      className={`align-middle transition-colors ${
                        isDraftActive ? 'bg-emerald-50/60' : 'hover:bg-slate-50'
                      }`}
                    >
                      <td className="px-3 py-2.5 text-center font-medium text-slate-800 whitespace-nowrap">
                        {fmtDate(s.published_at)}
                      </td>
                      <td className="px-3 py-2.5 text-center font-mono font-semibold text-slate-800 whitespace-nowrap">
                        {s.periode_evaluasi || s.periode_spd_monthly}
                      </td>
                      <td className="px-3 py-2.5 text-center">
                        {goItems.length === 0 ? (
                          <span className="text-slate-400">-</span>
                        ) : (
                          <div className="flex flex-wrap justify-center gap-1 max-w-[260px] mx-auto">
                            {goItems.map((lbl, idx) => (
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
                      <td className="px-3 py-2.5 text-center font-mono font-semibold text-slate-800 whitespace-nowrap">
                        {prog}
                      </td>
                      <td className="px-3 py-2.5 text-center whitespace-nowrap">
                        {isSavedActive ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                            AKTIF
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 text-slate-500 border border-slate-200">
                            NONAKTIF
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-center whitespace-nowrap">
                        <div className="inline-flex items-center gap-3">
                          <button
                            type="button"
                            role="switch"
                            aria-checked={isDraftActive}
                            aria-label={`Aktifkan sesi ${s.periode_evaluasi || s.id}`}
                            onClick={() => handleToggleRow(s)}
                            disabled={publishingActive}
                            className={`relative inline-flex h-5 w-10 items-center rounded-full transition-colors cursor-pointer disabled:opacity-50 ${
                              isDraftActive ? 'bg-emerald-600' : 'bg-slate-300'
                            }`}
                          >
                            <span
                              className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow transition-transform ${
                                isDraftActive ? 'translate-x-5.5' : 'translate-x-1'
                              }`}
                            />
                          </button>

                          <button
                            type="button"
                            onClick={() => void handleDownloadUnderXlsx(s)}
                            disabled={busyXlsxId === s.id}
                            title="Download Report Under-store XLSX"
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-bold bg-emerald-600 text-white hover:bg-emerald-700 cursor-pointer disabled:opacity-50"
                          >
                            {busyXlsxId === s.id ? (
                              <Loader2 className="w-3 h-3 animate-spin" />
                            ) : (
                              <FileSpreadsheet className="w-3 h-3" />
                            )}
                            <span>XLSX</span>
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
        <div className="px-4 py-3.5 border-b border-slate-200 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
          <div>
            <h2 className="text-sm md:text-base font-extrabold text-slate-900">
              Rekap Category Under
            </h2>
            {activeRecapSession && (
              <p className="text-[11px] text-slate-500 mt-0.5">
                Publish:{' '}
                <span className="font-semibold text-slate-700">
                  {activeRecapSession.published_at.slice(0, 10)}
                </span>
                {' · '}
                Periode Evaluasi:{' '}
                <span className="font-mono font-semibold text-slate-700">
                  {activeRecapSession.periode_evaluasi || activeRecapSession.periode_spd_monthly}
                </span>
                {' · '}
                Progress:{' '}
                <span className="font-mono font-semibold text-slate-700">
                  {activeRecapSession.progress_label ??
                    `${activeRecapSession.filled_count ?? 0}/${activeRecapSession.total_under ?? 0}`}
                </span>
              </p>
            )}
          </div>

          {sessions.length > 0 && activeRecapSession && (
            <select
              value={activeRecapSession.id}
              onChange={(e) => {
                const id = Number(e.target.value);
                setSelectedSessionId(id);
                void fetchCategoryRecap(id);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800"
            >
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {`PUB:${s.published_at.slice(0, 10)}; EVA:${s.periode_evaluasi || s.periode_spd_monthly}${s.is_active ? ' [AKTIF]' : ''}`}
                </option>
              ))}
            </select>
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

      {/* Master Kategori Penyebab Under */}
      <NsaUnderCategoryMasterCard
        categories={categories}
        onCreate={handleCreateCategory}
        onUpdate={handleUpdateCategory}
        onDelete={handleDeleteCategory}
      />

      {/* Pop-up Modal Notifikasi Berhasil / Gagal */}
      {noticeModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 flex items-start justify-between gap-3">
              <div className="flex items-start gap-3">
                <div
                  className={`p-2 rounded-xl shrink-0 ${
                    noticeModal.type === 'success'
                      ? 'bg-emerald-50 text-emerald-600'
                      : 'bg-red-50 text-red-600'
                  }`}
                >
                  {noticeModal.type === 'success' ? (
                    <CheckCircle2 className="w-5 h-5" />
                  ) : (
                    <AlertCircle className="w-5 h-5" />
                  )}
                </div>
                <div>
                  <h3 className="text-sm font-extrabold text-slate-900">
                    {noticeModal.title}
                  </h3>
                  <p className="text-xs text-slate-600 mt-1 leading-relaxed">
                    {noticeModal.message}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setNoticeModal(null)}
                className="p-1 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-600 cursor-pointer"
                aria-label="Tutup notifikasi"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="px-5 py-3 bg-slate-50 border-t border-slate-200 flex justify-end">
              <button
                type="button"
                onClick={() => setNoticeModal(null)}
                className={`px-4 py-1.5 rounded-lg text-xs font-bold text-white cursor-pointer ${
                  noticeModal.type === 'success'
                    ? 'bg-emerald-600 hover:bg-emerald-700'
                    : 'bg-red-600 hover:bg-red-700'
                }`}
              >
                Tutup
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
