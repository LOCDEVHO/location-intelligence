import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Calendar, Filter, RefreshCw } from 'lucide-react';
import apiClient from '../../api/client';
import {
  NsaUnderStoreTable,
  type UnderStoreRow,
} from '../../components/nsa/NsaUnderStoreTable';

interface CategoryDto {
  id: number;
  name: string;
}

interface SessionOptionDto {
  id: number;
  periode_evaluasi: string;
  published_at: string;
  bulan_go_list?: string[];
}

interface StoreDto {
  id: number;
  tgl_publish?: string;
  periode_evaluasi?: string;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string | null;
  usia_toko?: number | null;
  spdrab: number;
  spd: number;
  perf_pct: number;
  range_bucket: string;
  category_id: number | null;
  category_name: string | null;
  penjelasan_action_plan: string;
}

interface UnderStoresApiResponse {
  session: {
    id: number;
    published_at: string;
    periode_evaluasi?: string;
    periode_spd_monthly: string;
  } | null;
  available_sessions?: SessionOptionDto[];
  categories: CategoryDto[];
  stores: StoreDto[];
  summary?: {
    total: number;
    filled: number;
    progress_pct: number;
  };
}

const fmtShortDateTime = (iso?: string) => {
  if (!iso) return '-';
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso.slice(0, 10);
  return dt.toLocaleString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
};

export const UnderPerformanceStoreListPage: React.FC = () => {
  const [availableSessions, setAvailableSessions] = useState<SessionOptionDto[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
  const [categories, setCategories] = useState<CategoryDto[]>([]);
  const [rows, setRows] = useState<UnderStoreRow[]>([]);
  const [dirtyIds, setDirtyIds] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  const loadData = useCallback(async (targetSessionId?: number | null) => {
    setLoading(true);
    setStatusMsg(null);
    setLoadError(null);
    try {
      const params: Record<string, number> = {};
      if (targetSessionId) {
        params.session_id = targetSessionId;
      }

      const res = await apiClient.get<UnderStoresApiResponse>('/reports/nsa/under-stores/', {
        params,
      });
      const sess = res.data.session;
      const sessionsList = res.data.available_sessions || [];
      setAvailableSessions(sessionsList);

      if (sess?.id) {
        setSelectedSessionId(sess.id);
      } else if (sessionsList.length > 0 && !targetSessionId) {
        setSelectedSessionId(sessionsList[0].id);
      }

      const defaultPub = sess?.published_at ? sess.published_at.slice(0, 10) : '-';
      const defaultEval = sess?.periode_evaluasi || sess?.periode_spd_monthly || '-';

      setCategories(res.data.categories || []);
      setRows(
        (res.data.stores || []).map((s) => ({
          id: s.id,
          tgl_publish: s.tgl_publish || defaultPub,
          periode_evaluasi: s.periode_evaluasi || defaultEval,
          cabang: s.cabang,
          kdtk: s.kdtk,
          nama_toko: s.nama_toko,
          tgl_go: s.tgl_go || '-',
          usia_toko: typeof s.usia_toko === 'number' ? s.usia_toko : null,
          spdrab: s.spdrab,
          spd: s.spd,
          perf_pct: s.perf_pct,
          range_bucket: s.range_bucket,
          kategori_under: s.category_name || '',
          penjelasan_action_plan: s.penjelasan_action_plan || '',
        }))
      );
      setDirtyIds(new Set());
    } catch (err: any) {
      const msg =
        err?.response?.data?.detail || 'Gagal memuat daftar toko Under Performance.';
      setRows([]);
      setAvailableSessions([]);
      setCategories([]);
      setDirtyIds(new Set());
      setLoadError(msg);
      setStatusMsg(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData(null);
  }, [loadData]);

  const handleSessionChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const val = e.target.value;
    const nextId = val ? Number(val) : null;
    setSelectedSessionId(nextId);
    void loadData(nextId);
  };

  const categoryOptions = useMemo(() => categories.map((c) => c.name), [categories]);
  const categoryIdByName = useMemo(() => {
    const m = new Map<string, number>();
    for (const c of categories) m.set(c.name, c.id);
    return m;
  }, [categories]);

  const handleChangeCategory = (row: UnderStoreRow, nextCat: string) => {
    setRows((prev) =>
      prev.map((r) => (r.id === row.id ? { ...r, kategori_under: nextCat } : r))
    );
    setDirtyIds((prev) => new Set(prev).add(row.id));
  };

  const handleChangePlan = (row: UnderStoreRow, nextPlan: string) => {
    setRows((prev) =>
      prev.map((r) => (r.id === row.id ? { ...r, penjelasan_action_plan: nextPlan } : r))
    );
    setDirtyIds((prev) => new Set(prev).add(row.id));
  };

  const handlePublish = async () => {
    if (dirtyIds.size === 0) return;
    setSaving(true);
    setStatusMsg(null);
    try {
      const items = rows
        .filter((r) => dirtyIds.has(r.id))
        .map((r) => ({
          id: r.id,
          category_id: r.kategori_under ? (categoryIdByName.get(r.kategori_under) ?? null) : null,
          penjelasan_action_plan: r.penjelasan_action_plan,
        }));

      const res = await apiClient.patch('/reports/nsa/under-stores/', {
        session_id: selectedSessionId,
        items,
      });
      setStatusMsg({
        type: 'ok',
        text: res.data?.detail || 'Perubahan berhasil disimpan.',
      });
      await loadData(selectedSessionId);
    } catch (err: any) {
      setStatusMsg({
        type: 'err',
        text: err?.response?.data?.detail || 'Gagal menyimpan perubahan.',
      });
    } finally {
      setSaving(false);
    }
  };

  const filledCount = useMemo(
    () =>
      rows.filter(
        (r) => r.kategori_under.trim() !== '' && r.penjelasan_action_plan.trim() !== ''
      ).length,
    [rows]
  );

  if (!loading && loadError) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 px-6 py-16 text-center space-y-2">
        <p className="text-4xl font-extrabold text-slate-300">404</p>
        <h2 className="text-base font-bold text-slate-800">
          Halaman atau Data Tidak Tersedia
        </h2>
        <p className="text-xs text-slate-500 max-w-md mx-auto">{loadError}</p>
        <button
          type="button"
          onClick={() => void loadData(selectedSessionId)}
          className="mt-3 inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold bg-brand-blue text-white hover:opacity-95 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Coba Lagi</span>
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4">
        <h1 className="text-lg font-extrabold text-slate-900">
          Under Performance Store List
        </h1>
        <p className="text-xs text-slate-500">
          Isi Kategori Under serta Penjelasan dan Action Plan untuk setiap toko pada periode evaluasi terpilih.
        </p>
      </div>

      {/* Filter Section: Periode Evaluasi + Tgl Publish */}
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-3.5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-700">
            <Filter className="w-3.5 h-3.5 text-brand-blue" />
            <span>Periode Evaluasi:</span>
          </div>

          <div className="relative min-w-[260px]">
            <Calendar className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <select
              value={selectedSessionId ?? ''}
              onChange={handleSessionChange}
              disabled={loading || availableSessions.length === 0}
              className="w-full pl-8 pr-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-800 focus:outline-none focus:ring-2 focus:ring-brand-blue/30 focus:border-brand-blue disabled:opacity-60"
            >
              {availableSessions.length === 0 ? (
                <option value="">Belum ada periode evaluasi</option>
              ) : (
                availableSessions.map((sess, idx) => (
                  <option key={sess.id} value={sess.id}>
                    {sess.periode_evaluasi} — Publish {fmtShortDateTime(sess.published_at)}
                    {idx === 0 ? ' (Terbaru)' : ''}
                  </option>
                ))
              )}
            </select>
          </div>

          <button
            type="button"
            onClick={() => void loadData(selectedSessionId)}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-200 text-slate-700 hover:bg-slate-50 cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>

        <div className="text-xs text-slate-600">
          Progress Pengisian:{' '}
          <span className="font-extrabold text-slate-900">
            {filledCount} / {rows.length}
          </span>{' '}
          toko
        </div>
      </div>

      {statusMsg && (
        <div
          className={`px-4 py-3 rounded-xl border text-xs font-semibold ${
            statusMsg.type === 'ok'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {statusMsg.text}
        </div>
      )}

      {loading ? (
        <div className="bg-white rounded-xl border border-slate-200 p-10 text-center text-xs text-slate-400">
          Memuat daftar toko...
        </div>
      ) : (
        <>
          <NsaUnderStoreTable
            rows={rows}
            categoryOptions={categoryOptions}
            onChangeCategory={handleChangeCategory}
            onChangePlan={handleChangePlan}
          />

          <div className="bg-white rounded-xl border border-slate-200 px-5 py-3.5 flex items-center justify-between gap-3">
            <span className="text-xs text-slate-500">
              {dirtyIds.size > 0
                ? `${dirtyIds.size} baris toko siap dipublish.`
                : 'Belum ada perubahan pada baris toko.'}
            </span>
            <button
              type="button"
              onClick={handlePublish}
              disabled={saving || dirtyIds.size === 0}
              className="px-5 py-2 rounded-lg text-xs font-extrabold tracking-wider bg-brand-blue text-white hover:opacity-95 disabled:opacity-50 cursor-pointer"
            >
              {saving ? 'PROSES...' : 'PUBLISH'}
            </button>
          </div>
        </>
      )}
    </div>
  );
};
