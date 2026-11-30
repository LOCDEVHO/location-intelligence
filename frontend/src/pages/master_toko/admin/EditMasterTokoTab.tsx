import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  Layers,
  MapPin,
  Save,
  Search,
  Store,
  TrendingUp,
} from 'lucide-react';
import apiClient from '../../../api/client';
import type {
  AdminStoreContext,
  AdminStoreDetailResponse,
  AdminStoreLocationForm,
  AdminStoreProfileForm,
  AdminStoreSearchItem,
  BranchOption,
} from '../../../types/adminMasterToko';

export const EditMasterTokoTab: React.FC = () => {
  const [query, setQuery] = useState<string>('');
  const [branchFilter, setBranchFilter] = useState<string>('');
  const [branches, setBranches] = useState<BranchOption[]>([]);
  const [searchResults, setSearchResults] = useState<AdminStoreSearchItem[]>([]);
  const [searching, setSearching] = useState<boolean>(false);

  const [selectedKdtk, setSelectedKdtk] = useState<string | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);
  const [saving, setSaving] = useState<boolean>(false);

  const [contextData, setContextData] = useState<AdminStoreContext | null>(null);
  const [locForm, setLocForm] = useState<AdminStoreLocationForm | null>(null);
  const [profForm, setProfForm] = useState<AdminStoreProfileForm | null>(null);

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const handleSearch = async (e?: React.FormEvent, overrideQ?: string, overrideBranch?: string) => {
    if (e) e.preventDefault();
    setSearching(true);
    try {
      const qVal = overrideQ !== undefined ? overrideQ : query;
      const bVal = overrideBranch !== undefined ? overrideBranch : branchFilter;
      const { data } = await apiClient.get<{
        count: number;
        results: AdminStoreSearchItem[];
        branches: BranchOption[];
      }>('/admin/master-toko/stores/', {
        params: { q: qVal, branch_id: bVal, limit: 30 },
      });
      setSearchResults(data.results || []);
      if (data.branches?.length) {
        setBranches(data.branches);
      }
    } catch {
      setFeedback({ type: 'error', message: 'Gagal mencari data Master Toko.' });
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    handleSearch(undefined, '', '');
  }, []);

  const loadStoreDetail = async (kdtk: string) => {
    setFeedback(null);
    setSelectedKdtk(kdtk);
    setLoadingDetail(true);
    try {
      const { data } = await apiClient.get<AdminStoreDetailResponse>(
        `/admin/master-toko/stores/${encodeURIComponent(kdtk)}/`
      );
      setContextData(data.context);
      setLocForm(data.location);
      setProfForm(data.profile);
      if (data.branches?.length) {
        setBranches(data.branches);
      }
    } catch {
      setFeedback({ type: 'error', message: `Gagal memuat detail toko ${kdtk}.` });
    } finally {
      setLoadingDetail(false);
    }
  };

  const toNullableNumber = (val: string | number | null): number | null => {
    if (val === '' || val === null || val === undefined) return null;
    const parsed = Number(val);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const toNullableInt = (val: string | number | null): number | null => {
    if (val === '' || val === null || val === undefined) return null;
    const parsed = parseInt(String(val), 10);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const handleSaveStore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedKdtk || !locForm || !profForm) return;

    setFeedback(null);
    setSaving(true);
    try {
      const payload = {
        location: {
          branch_id: locForm.branch_id,
          status: locForm.status,
          province: locForm.province || null,
          regency: locForm.regency || null,
          district: locForm.district || null,
          village: locForm.village || null,
        },
        profile: {
          store_name: profForm.store_name,
          is_current: profForm.is_current,
          store_format: profForm.store_format || null,
          store_type: profForm.store_type || null,
          class: profForm.class || null,
          subclass: profForm.subclass || null,
          domain: profForm.domain || null,
          subdomain: profForm.subdomain || null,
          socioclass: profForm.socioclass || null,
          dc: profForm.dc || null,
          spdrab: toNullableNumber(profForm.spdrab),
          spdrab_dry: toNullableNumber(profForm.spdrab_dry),
          spdrab_coffee: toNullableNumber(profForm.spdrab_coffee),
          spdrab_noncoffee: toNullableNumber(profForm.spdrab_noncoffee),
          tglbuka: profForm.tglbuka || null,
          tglpkm: profForm.tglpkm || null,
          tgltutup: profForm.tgltutup || null,
          modis: toNullableInt(profForm.modis),
          cooler: toNullableInt(profForm.cooler),
        },
      };

      const { data } = await apiClient.patch<AdminStoreDetailResponse>(
        `/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/`,
        payload
      );
      setContextData(data.context);
      setLocForm(data.location);
      setProfForm(data.profile);
      setFeedback({
        type: 'success',
        message: data.detail || `Data Master Toko ${selectedKdtk} berhasil diperbarui.`,
      });
      // Refresh daftar pencarian kiri agar status/nama terbaru langsung terlihat
      handleSearch();
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: Record<string, unknown> } })?.response?.data;
      const msg =
        (typeof errData?.detail === 'string' && errData.detail) ||
        'Gagal menyimpan perubahan Master Toko. Periksa kembali isian form.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
      {/* Kiri (4 Kolom): Pencarian Toko */}
      <div className="xl:col-span-4 bg-white rounded-xl border border-slate-200 shadow-2xs flex flex-col overflow-hidden h-fit">
        <div className="p-4 border-b border-slate-100 bg-slate-50/60">
          <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-800 mb-3 flex items-center gap-2">
            <Search className="w-3.5 h-3.5 text-[#0066B3]" /> Cari Master Toko
          </h3>
          <form onSubmit={handleSearch} className="space-y-2.5">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ketik KDTK, LOC ID, atau Nama Toko..."
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30 focus:border-[#0066B3]"
            />
            <div className="flex gap-2">
              <select
                value={branchFilter}
                onChange={(e) => setBranchFilter(e.target.value)}
                className="flex-1 px-2.5 py-2 text-xs border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
              >
                <option value="">Semua Cabang</option>
                {branches.map((b) => (
                  <option key={b.branch_id} value={b.branch_id}>
                    {b.branch_id} — {b.name}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                disabled={searching}
                className="px-3.5 py-2 rounded-lg bg-[#0066B3] hover:bg-[#005291] text-white text-xs font-bold cursor-pointer transition"
              >
                {searching ? '...' : 'Cari'}
              </button>
            </div>
          </form>
        </div>

        <div className="divide-y divide-slate-100 max-h-[620px] overflow-y-auto">
          {searchResults.length === 0 ? (
            <div className="p-6 text-center text-xs text-slate-400">
              {searching ? 'Mencari toko...' : 'Tidak ada toko yang sesuai pencarian.'}
            </div>
          ) : (
            searchResults.map((st) => {
              const isSelected = selectedKdtk === st.kdtk;
              return (
                <button
                  key={st.kdtk}
                  type="button"
                  onClick={() => loadStoreDetail(st.kdtk)}
                  className={`w-full text-left p-3.5 transition cursor-pointer flex items-start justify-between gap-2 ${
                    isSelected ? 'bg-[#0066B3]/10 border-l-4 border-[#0066B3]' : 'hover:bg-slate-50'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-xs font-extrabold text-[#0066B3]">{st.kdtk}</span>
                      <span className="text-[10px] text-slate-400">• {st.loc_id}</span>
                      {!st.is_current && (
                        <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-amber-100 text-amber-800">
                          HISTORI
                        </span>
                      )}
                    </div>
                    <p className="text-xs font-bold text-slate-800 truncate mt-0.5">{st.store_name}</p>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      {st.branch_id} • {st.store_format || '-'}
                    </p>
                  </div>
                  <span
                    className={`shrink-0 px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      st.status === 'ACTIVE'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                        : 'bg-red-50 text-red-700 border border-red-200'
                    }`}
                  >
                    {st.status}
                  </span>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Kanan (8 Kolom): Kartu Resume Konteks + 4 Kelompok Field Edit Operasional */}
      <div className="xl:col-span-8 space-y-5">
        {feedback && (
          <div
            className={`p-3.5 rounded-xl border flex items-start gap-2.5 text-xs font-medium ${
              feedback.type === 'success'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-red-50 border-red-200 text-red-700'
            }`}
          >
            {feedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600 mt-0.5" />
            ) : (
              <AlertCircle className="w-4 h-4 shrink-0 text-[#E31E24] mt-0.5" />
            )}
            <span>{feedback.message}</span>
          </div>
        )}

        {!selectedKdtk ? (
          <div className="bg-white rounded-xl border border-dashed border-slate-300 p-12 text-center">
            <Store className="w-10 h-10 text-slate-300 mx-auto mb-3" />
            <h4 className="text-sm font-bold text-slate-700">Pilih Toko untuk Diedit</h4>
            <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
              Gunakan panel pencarian di sebelah kiri berdasarkan KDTK, LOC ID, Nama Toko, atau Cabang untuk membuka form edit atribut operasional.
            </p>
          </div>
        ) : loadingDetail || !contextData || !locForm || !profForm ? (
          <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-xs text-slate-500">
            Memuat detail Master Toko {selectedKdtk}...
          </div>
        ) : (
          <form onSubmit={handleSaveStore} className="space-y-5">
            {/* KARTU RESUME / HEADER KONTEKS TOKO (READ-ONLY) */}
            <div className="bg-gradient-to-r from-slate-900 to-slate-800 text-white rounded-xl p-5 shadow-sm border border-slate-700">
              <div className="flex flex-wrap items-start justify-between gap-3 pb-3 border-b border-slate-700/80">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded bg-[#0066B3] text-white font-mono text-xs font-extrabold">
                      {contextData.kdtk}
                    </span>
                    <span className="text-xs font-mono text-slate-300">LOC: {contextData.loc_id}</span>
                    {contextData.predecessor && (
                      <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[11px] font-semibold">
                        Predecessor: {contextData.predecessor}
                      </span>
                    )}
                  </div>
                  <h3 className="text-base font-extrabold mt-1.5">{profForm.store_name}</h3>
                </div>

                <div className="flex items-center gap-2">
                  <span
                    className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                      contextData.is_current
                        ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                        : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                    }`}
                  >
                    {contextData.is_current ? 'IS_CURRENT: TRUE' : 'IS_CURRENT: FALSE'}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-3 text-xs">
                <div className="flex items-center gap-2 text-slate-300">
                  <Building2 className="w-3.5 h-3.5 text-[#FFCC00] shrink-0" />
                  <span className="truncate">
                    <strong className="text-white">{contextData.region}</strong> • SM:{' '}
                    <strong className="text-white">{contextData.sm}</strong> • RLM:{' '}
                    <strong className="text-white">{contextData.rlm}</strong> • LOCAM:{' '}
                    <strong className="text-white">{contextData.locam}</strong> • Cabang:{' '}
                    <strong className="text-white">{contextData.branch_id}</strong>
                  </span>
                </div>

                <div className="flex items-center gap-2 text-slate-300 md:justify-end">
                  <Clock className="w-3.5 h-3.5 text-sky-400 shrink-0" />
                  <span>
                    Audit Terakhir:{' '}
                    <strong className="text-white">
                      {contextData.updated_at
                        ? new Date(contextData.updated_at).toLocaleString('id-ID')
                        : 'Belum tercatat'}
                    </strong>
                    {contextData.updated_by_id
                      ? ` oleh ${contextData.updated_by_name || contextData.updated_by_id}`
                      : ''}
                  </span>
                </div>
              </div>
            </div>

            {/* KELOMPOK 1: LOKASI & STATUS (store_location) */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
                <MapPin className="w-4 h-4" /> 1. Lokasi &amp; Status Operasional (store_location)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Cabang (branch_id)</label>
                  <select
                    value={locForm.branch_id}
                    onChange={(e) => setLocForm({ ...locForm, branch_id: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  >
                    {branches.map((b) => (
                      <option key={b.branch_id} value={b.branch_id}>
                        {b.branch_id} — {b.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Status Lokasi</label>
                  <select
                    value={locForm.status}
                    onChange={(e) => setLocForm({ ...locForm, status: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  >
                    <option value="ACTIVE">ACTIVE</option>
                    <option value="INACTIVE">INACTIVE</option>
                    <option value="CLOSED">CLOSED</option>
                  </select>
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Provinsi</label>
                  <input
                    type="text"
                    value={locForm.province}
                    onChange={(e) => setLocForm({ ...locForm, province: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Kabupaten / Kota</label>
                  <input
                    type="text"
                    value={locForm.regency}
                    onChange={(e) => setLocForm({ ...locForm, regency: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Kecamatan</label>
                  <input
                    type="text"
                    value={locForm.district}
                    onChange={(e) => setLocForm({ ...locForm, district: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Kelurahan / Desa</label>
                  <input
                    type="text"
                    value={locForm.village}
                    onChange={(e) => setLocForm({ ...locForm, village: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
              </div>
            </div>

            {/* KELOMPOK 2: IDENTITAS & KLASIFIKASI (store_profile) */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
                <Layers className="w-4 h-4" /> 2. Identitas &amp; Klasifikasi Toko (store_profile)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
                <div className="sm:col-span-2">
                  <label className="block font-bold text-slate-600 mb-1">Nama Toko (store_name)</label>
                  <input
                    type="text"
                    required
                    value={profForm.store_name}
                    onChange={(e) => setProfForm({ ...profForm, store_name: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div className="flex items-end pb-2">
                  <label className="inline-flex items-center gap-2.5 cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={profForm.is_current}
                      onChange={(e) => setProfForm({ ...profForm, is_current: e.target.checked })}
                      className="w-4 h-4 rounded border-slate-300 text-[#0066B3] focus:ring-[#0066B3]"
                    />
                    <span className="font-bold text-slate-700">Profil Aktif (is_current)</span>
                  </label>
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Store Format</label>
                  <input
                    type="text"
                    placeholder="REG / FRC / POINT"
                    value={profForm.store_format}
                    onChange={(e) => setProfForm({ ...profForm, store_format: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Store Type</label>
                  <input
                    type="text"
                    value={profForm.store_type}
                    onChange={(e) => setProfForm({ ...profForm, store_type: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">DC (Distribution Center)</label>
                  <input
                    type="text"
                    value={profForm.dc}
                    onChange={(e) => setProfForm({ ...profForm, dc: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Class</label>
                  <input
                    type="text"
                    value={profForm.class}
                    onChange={(e) => setProfForm({ ...profForm, class: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Subclass</label>
                  <input
                    type="text"
                    value={profForm.subclass}
                    onChange={(e) => setProfForm({ ...profForm, subclass: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Socioclass</label>
                  <input
                    type="text"
                    value={profForm.socioclass}
                    onChange={(e) => setProfForm({ ...profForm, socioclass: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Domain</label>
                  <input
                    type="text"
                    value={profForm.domain}
                    onChange={(e) => setProfForm({ ...profForm, domain: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>

                <div>
                  <label className="block font-bold text-slate-600 mb-1">Subdomain</label>
                  <input
                    type="text"
                    value={profForm.subdomain}
                    onChange={(e) => setProfForm({ ...profForm, subdomain: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
              </div>
            </div>

            {/* KELOMPOK 3: TARGET SPDRAB (store_profile) */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
                <TrendingUp className="w-4 h-4" /> 3. Target SPDRAB (store_profile)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
                <div>
                  <label className="block font-bold text-slate-600 mb-1">SPDRAB Total</label>
                  <input
                    type="number"
                    step="any"
                    value={profForm.spdrab ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, spdrab: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">SPDRAB Dry</label>
                  <input
                    type="number"
                    step="any"
                    value={profForm.spdrab_dry ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, spdrab_dry: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">SPDRAB Coffee</label>
                  <input
                    type="number"
                    step="any"
                    value={profForm.spdrab_coffee ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, spdrab_coffee: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">SPDRAB Non-Coffee</label>
                  <input
                    type="number"
                    step="any"
                    value={profForm.spdrab_noncoffee ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, spdrab_noncoffee: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
              </div>
            </div>

            {/* KELOMPOK 4: TANGGAL & ASET (store_profile) */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
                <Calendar className="w-4 h-4" /> 4. Tanggal Operasional &amp; Aset Rak (store_profile)
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 text-xs">
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Tanggal Buka (tglbuka)</label>
                  <input
                    type="date"
                    value={profForm.tglbuka ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, tglbuka: e.target.value || null })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Tanggal PKM (tglpkm)</label>
                  <input
                    type="date"
                    value={profForm.tglpkm ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, tglpkm: e.target.value || null })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Tanggal Tutup (tgltutup)</label>
                  <input
                    type="date"
                    value={profForm.tgltutup ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, tgltutup: e.target.value || null })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Jumlah Modis</label>
                  <input
                    type="number"
                    value={profForm.modis ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, modis: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-600 mb-1">Jumlah Cooler</label>
                  <input
                    type="number"
                    value={profForm.cooler ?? ''}
                    onChange={(e) => setProfForm({ ...profForm, cooler: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
                  />
                </div>
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={saving}
                className="px-6 py-2.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider inline-flex items-center gap-2 shadow-xs transition cursor-pointer"
              >
                <Save className="w-4 h-4" />
                {saving ? 'Menyimpan Perubahan...' : 'Simpan Perubahan Master Toko'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
};
