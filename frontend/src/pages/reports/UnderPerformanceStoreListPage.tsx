import React, { useCallback, useEffect, useMemo, useState } from 'react';
import apiClient from '../../api/client';
import {
  NsaUnderStoreTable,
  type UnderStoreRow,
} from '../../components/nsa/NsaUnderStoreTable';

interface CategoryDto {
  id: number;
  name: string;
}

interface StoreDto {
  id: number;
  tgl_publish?: string;
  periode_evaluasi?: string;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string | null;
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
  categories: CategoryDto[];
  stores: StoreDto[];
}

export const UnderPerformanceStoreListPage: React.FC = () => {
  const [categories, setCategories] = useState<CategoryDto[]>([]);
  const [rows, setRows] = useState<UnderStoreRow[]>([]);
  const [dirtyIds, setDirtyIds] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [statusMsg, setStatusMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setStatusMsg(null);
    try {
      const res = await apiClient.get<UnderStoresApiResponse>('/reports/nsa/under-stores/');
      const sess = res.data.session;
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
      setStatusMsg({
        type: 'err',
        text: err?.response?.data?.detail || 'Gagal memuat daftar toko Under Performance.',
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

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

      const res = await apiClient.patch('/reports/nsa/under-stores/', { items });
      setStatusMsg({
        type: 'ok',
        text: res.data?.detail || 'Perubahan berhasil disimpan.',
      });
      await loadData();
    } catch (err: any) {
      setStatusMsg({
        type: 'err',
        text: err?.response?.data?.detail || 'Gagal menyimpan perubahan.',
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4">
        <h1 className="text-lg font-extrabold text-slate-900">
          Under Performance Store List
        </h1>
        <p className="text-xs text-slate-500">
          Isi Kategori Under serta Penjelasan dan Action Plan untuk setiap toko pada sesi aktif.
        </p>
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
