import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  FileSignature,
  Layers,
  Lock,
  MapPin,
  Plus,
  Save,
  Search,
  Store,
  TrendingUp,
  X,
} from 'lucide-react';
import apiClient from '../../../api/client';
import { useAuth } from '../../../context/AuthContext';
import type {
  AdminStoreContext,
  AdminStoreDetailResponse,
  AdminStoreLeaseItem,
  AdminStoreLeaseOptions,
  AdminStoreLocationForm,
  AdminStoreProfileForm,
  AdminStoreSearchItem,
  BranchOption,
} from '../../../types/adminMasterToko';

interface LeaseDraftRow {
  estimasi_opsi: string;
  estimasi_jatuh_tempo_opsi: string;
  total_investasi_pph_ppn: string;
  ppn: string;
  total_investasi_pph: string;
  ebitda_investasi: string;
  payback: string;
  nilai_sipil: string;
  jenis_bangunan: string;
  kepemilikan: string;
  sewa_per_tahun: string;
  sewa_murah: string;
  sewa_wajar: string;
  sewa_mahal: string;
  sipil_murah: string;
  sipil_wajar: string;
  sipil_mahal: string;
}

interface NewLeaseFormState extends LeaseDraftRow {
  periode_sewa: string;
}

const DEFAULT_LEASE_OPTIONS: AdminStoreLeaseOptions = {
  jenis_bangunan: ['Ruko/Ruang Usaha', 'BOT/Tanah Kosong', 'Rumah Tinggal'],
  kepemilikan: ['Sewa', 'Milik Sendiri', 'BOT', 'Kerjasama'],
};

const EMPTY_NEW_LEASE: NewLeaseFormState = {
  periode_sewa: '',
  estimasi_opsi: '',
  estimasi_jatuh_tempo_opsi: '',
  total_investasi_pph_ppn: '',
  ppn: '',
  total_investasi_pph: '',
  ebitda_investasi: '',
  payback: '',
  nilai_sipil: '',
  jenis_bangunan: '',
  kepemilikan: '',
  sewa_per_tahun: '',
  sewa_murah: '',
  sewa_wajar: '',
  sewa_mahal: '',
  sipil_murah: '',
  sipil_wajar: '',
  sipil_mahal: '',
};

function leaseItemToDraft(item: AdminStoreLeaseItem): LeaseDraftRow {
  const numStr = (v: number | null | undefined) => (v !== null && v !== undefined ? String(v) : '');
  return {
    estimasi_opsi: item.estimasi_opsi || '',
    estimasi_jatuh_tempo_opsi: item.estimasi_jatuh_tempo_opsi || '',
    total_investasi_pph_ppn: numStr(item.total_investasi_pph_ppn),
    ppn: numStr(item.ppn),
    total_investasi_pph: numStr(item.total_investasi_pph),
    ebitda_investasi: numStr(item.ebitda_investasi),
    payback: numStr(item.payback),
    nilai_sipil: numStr(item.nilai_sipil),
    jenis_bangunan: item.jenis_bangunan || '',
    kepemilikan: item.kepemilikan || '',
    sewa_per_tahun: numStr(item.sewa_per_tahun),
    sewa_murah: numStr(item.sewa_murah),
    sewa_wajar: numStr(item.sewa_wajar),
    sewa_mahal: numStr(item.sewa_mahal),
    sipil_murah: numStr(item.sipil_murah),
    sipil_wajar: numStr(item.sipil_wajar),
    sipil_mahal: numStr(item.sipil_mahal),
  };
}

export const EditMasterTokoTab: React.FC = () => {
  const { user } = useAuth();
  const isCabangRole = user?.role === 'CABANG';
  const lockedBranchCode = isCabangRole ? (user?.kode_cabang || user?.username || '').trim().toUpperCase() : '';

  const [query, setQuery] = useState<string>('');
  const [branchFilter, setBranchFilter] = useState<string>(lockedBranchCode);
  const [branches, setBranches] = useState<BranchOption[]>([]);
  const [searchResults, setSearchResults] = useState<AdminStoreSearchItem[]>([]);
  const [searching, setSearching] = useState<boolean>(false);

  const [selectedKdtk, setSelectedKdtk] = useState<string | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);
  const [saving, setSaving] = useState<boolean>(false);

  const [contextData, setContextData] = useState<AdminStoreContext | null>(null);
  const [locForm, setLocForm] = useState<AdminStoreLocationForm | null>(null);
  const [profForm, setProfForm] = useState<AdminStoreProfileForm | null>(null);

  // State Kontrak Sewa (fact_lease SCD Type 2)
  const [leases, setLeases] = useState<AdminStoreLeaseItem[]>([]);
  const [leaseDrafts, setLeaseDrafts] = useState<Record<string, LeaseDraftRow>>({});
  const [leaseOptions, setLeaseOptions] = useState<AdminStoreLeaseOptions>(DEFAULT_LEASE_OPTIONS);
  const [savingLeasePeriod, setSavingLeasePeriod] = useState<string | null>(null);
  const [showAddLeaseModal, setShowAddLeaseModal] = useState<boolean>(false);
  const [newLeaseForm, setNewLeaseForm] = useState<NewLeaseFormState>(EMPTY_NEW_LEASE);
  const [insertingLease, setInsertingLease] = useState<boolean>(false);

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const syncLeasesState = (items: AdminStoreLeaseItem[] | undefined) => {
    const list = items || [];
    setLeases(list);
    const nextDrafts: Record<string, LeaseDraftRow> = {};
    for (const row of list) {
      nextDrafts[row.periode_sewa] = leaseItemToDraft(row);
    }
    setLeaseDrafts(nextDrafts);
  };

  const handleSearch = async (e?: React.FormEvent, overrideQ?: string, overrideBranch?: string) => {
    if (e) e.preventDefault();
    setSearching(true);
    try {
      const qVal = overrideQ !== undefined ? overrideQ : query;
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
      setSearchResults(data.results || []);
      if (data.branches?.length) {
        setBranches(data.branches);
      }
      if (data.locked_branch_id) {
        setBranchFilter(data.locked_branch_id);
      }
    } catch {
      setFeedback({ type: 'error', message: 'Gagal mencari data Master Toko.' });
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    if (isCabangRole && lockedBranchCode) {
      setBranchFilter(lockedBranchCode);
    }
    handleSearch(undefined, '', lockedBranchCode);
  }, [isCabangRole, lockedBranchCode]);

  const loadStoreDetail = async (kdtk: string) => {
    setFeedback(null);
    setSelectedKdtk(kdtk);
    setLoadingDetail(true);
    setShowAddLeaseModal(false);
    try {
      const { data } = await apiClient.get<AdminStoreDetailResponse>(
        `/admin/master-toko/stores/${encodeURIComponent(kdtk)}/`
      );
      setContextData(data.context);
      setLocForm(data.location);
      setProfForm(data.profile);
      syncLeasesState(data.leases);
      if (data.lease_options) {
        setLeaseOptions(data.lease_options);
      }
      if (data.branches?.length) {
        setBranches(data.branches);
      }
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { detail?: string } } })?.response?.data;
      setFeedback({
        type: 'error',
        message: errData?.detail || `Gagal memuat detail toko ${kdtk}.`,
      });
    } finally {
      setLoadingDetail(false);
    }
  };

  const toNullableNumber = (val: string | number | null | undefined): number | null => {
    if (val === '' || val === null || val === undefined) return null;
    const parsed = Number(val);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const toNullableInt = (val: string | number | null | undefined): number | null => {
    if (val === '' || val === null || val === undefined) return null;
    const parsed = parseInt(String(val), 10);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const buildLeasePayloadFromDraft = (draft: LeaseDraftRow) => ({
    estimasi_opsi: draft.estimasi_opsi || null,
    estimasi_jatuh_tempo_opsi: draft.estimasi_jatuh_tempo_opsi || null,
    total_investasi_pph_ppn: toNullableNumber(draft.total_investasi_pph_ppn),
    ppn: toNullableNumber(draft.ppn),
    total_investasi_pph: toNullableNumber(draft.total_investasi_pph),
    ebitda_investasi: toNullableNumber(draft.ebitda_investasi),
    payback: toNullableNumber(draft.payback),
    nilai_sipil: toNullableNumber(draft.nilai_sipil),
    jenis_bangunan: draft.jenis_bangunan || null,
    kepemilikan: draft.kepemilikan || null,
    sewa_per_tahun: toNullableNumber(draft.sewa_per_tahun),
    sewa_murah: toNullableNumber(draft.sewa_murah),
    sewa_wajar: toNullableNumber(draft.sewa_wajar),
    sewa_mahal: toNullableNumber(draft.sewa_mahal),
    sipil_murah: toNullableNumber(draft.sipil_murah),
    sipil_wajar: toNullableNumber(draft.sipil_wajar),
    sipil_mahal: toNullableNumber(draft.sipil_mahal),
  });

  const handleSaveStore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedKdtk || !locForm || !profForm) return;

    setFeedback(null);
    setSaving(true);
    try {
      const payload = {
        location: {
          branch_id: isCabangRole ? lockedBranchCode : locForm.branch_id,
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
      if (data.leases) {
        syncLeasesState(data.leases);
      }
      setFeedback({
        type: 'success',
        message: data.detail || `Data Master Toko ${selectedKdtk} berhasil diperbarui.`,
      });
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

  const handleLeaseDraftChange = (periodeSewa: string, field: keyof LeaseDraftRow, value: string) => {
    setLeaseDrafts((prev) => ({
      ...prev,
      [periodeSewa]: {
        ...(prev[periodeSewa] || {}),
        [field]: value,
      },
    }));
  };

  const handleSaveLeaseRow = async (periodeSewa: string) => {
    if (!selectedKdtk) return;
    const draft = leaseDrafts[periodeSewa];
    if (!draft) return;

    setFeedback(null);
    setSavingLeasePeriod(periodeSewa);
    try {
      const { data } = await apiClient.patch<{
        detail?: string;
        leases: AdminStoreLeaseItem[];
      }>(
        `/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/leases/${encodeURIComponent(periodeSewa)}/`,
        buildLeasePayloadFromDraft(draft)
      );
      syncLeasesState(data.leases);
      setFeedback({
        type: 'success',
        message: data.detail || `Kontrak sewa periode ${periodeSewa} berhasil disimpan.`,
      });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { detail?: string } } })?.response?.data;
      setFeedback({
        type: 'error',
        message: errData?.detail || `Gagal menyimpan kontrak sewa periode ${periodeSewa}.`,
      });
    } finally {
      setSavingLeasePeriod(null);
    }
  };

  const handleInsertNewLease = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedKdtk) return;

    if (
      !newLeaseForm.periode_sewa ||
      !newLeaseForm.estimasi_opsi ||
      !newLeaseForm.estimasi_jatuh_tempo_opsi ||
      newLeaseForm.total_investasi_pph_ppn === '' ||
      newLeaseForm.ebitda_investasi === ''
    ) {
      setFeedback({
        type: 'error',
        message:
          '5 kolom wajib (Periode Sewa, Estimasi Opsi, Jatuh Tempo Opsi, Total Investasi PPh+PPN, dan EBITDA Investasi) harus diisi.',
      });
      return;
    }

    setFeedback(null);
    setInsertingLease(true);
    try {
      const payload = {
        periode_sewa: newLeaseForm.periode_sewa,
        ...buildLeasePayloadFromDraft(newLeaseForm),
      };
      const { data } = await apiClient.post<{
        detail?: string;
        leases: AdminStoreLeaseItem[];
      }>(`/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/leases/`, payload);

      syncLeasesState(data.leases);
      setNewLeaseForm(EMPTY_NEW_LEASE);
      setShowAddLeaseModal(false);
      setFeedback({
        type: 'success',
        message:
          data.detail ||
          `Periode sewa baru (${payload.periode_sewa}) berhasil ditambahkan sebagai kontrak aktif (SCD Type 2).`,
      });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { detail?: string } } })?.response?.data;
      setFeedback({
        type: 'error',
        message: errData?.detail || 'Gagal menambahkan periode sewa baru.',
      });
    } finally {
      setInsertingLease(false);
    }
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
      {/* Kiri (4 Kolom): Pencarian Toko */}
      <div className="xl:col-span-4 bg-white rounded-xl border border-slate-200 shadow-2xs flex flex-col overflow-hidden h-fit">
        <div className="p-4 border-b border-slate-100 bg-slate-50/60">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-800 flex items-center gap-2">
              <Search className="w-3.5 h-3.5 text-[#0066B3]" /> Cari Master Toko
            </h3>
            {isCabangRole && lockedBranchCode && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-sky-50 text-[#0066B3] border border-sky-200 text-[10px] font-bold">
                <Lock className="w-2.5 h-2.5" /> Cabang {lockedBranchCode}
              </span>
            )}
          </div>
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
                value={isCabangRole ? lockedBranchCode : branchFilter}
                disabled={isCabangRole}
                onChange={(e) => setBranchFilter(e.target.value)}
                className="flex-1 px-2.5 py-2 text-xs border border-slate-300 rounded-lg bg-white disabled:bg-slate-100 disabled:text-slate-600 focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
              >
                {!isCabangRole && <option value="">Semua Cabang</option>}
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

      {/* Kanan (8 Kolom): Kartu Resume Konteks + 4 Kelompok Field Edit + Kontrak Sewa fact_lease */}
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
              Gunakan panel pencarian di sebelah kiri berdasarkan KDTK, LOC ID, atau Nama Toko untuk membuka form edit profil toko dan kontrak sewa.
            </p>
          </div>
        ) : loadingDetail || !contextData || !locForm || !profForm ? (
          <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-xs text-slate-500">
            Memuat detail Master Toko {selectedKdtk}...
          </div>
        ) : (
          <div className="space-y-5">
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
                      value={isCabangRole ? lockedBranchCode : locForm.branch_id}
                      disabled={isCabangRole}
                      onChange={(e) => setLocForm({ ...locForm, branch_id: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white disabled:bg-slate-100 disabled:text-slate-600 focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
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
                  {saving ? 'Menyimpan Perubahan...' : 'Simpan Profil & Lokasi Toko'}
                </button>
              </div>
            </form>

            {/* KELOMPOK 5: MANAJEMEN KONTRAK SEWA & INVESTASI (fact_lease SCD Type 2) */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <div>
                  <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2">
                    <FileSignature className="w-4 h-4" /> 5. Kontrak Sewa &amp; Investasi (fact_lease — SCD Type 2)
                  </h4>
                  <p className="text-[11px] text-slate-500 mt-0.5">
                    Edit nilai baris periode yang ada lalu klik <strong>Save</strong>, atau tambah periode baru untuk mengaktifkan kontrak sewa terbaru secara otomatis.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setShowAddLeaseModal((prev) => !prev);
                    setNewLeaseForm(EMPTY_NEW_LEASE);
                  }}
                  className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-2xs transition cursor-pointer"
                >
                  {showAddLeaseModal ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
                  {showAddLeaseModal ? 'Tutup Form Tambah' : 'Tambah Periode Sewa'}
                </button>
              </div>

              {/* FORM TAMBAH PERIODE SEWA BARU (SCD TYPE 2 INSERT) */}
              {showAddLeaseModal && (
                <form
                  onSubmit={handleInsertNewLease}
                  className="p-4 rounded-xl bg-emerald-50/60 border border-emerald-200 space-y-4 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-extrabold text-emerald-900 uppercase tracking-wider">
                      Tambah Periode Kontrak Sewa Baru (Aktifkan sebagai IS_CURRENT = TRUE)
                    </span>
                    <span className="text-[11px] text-emerald-700 font-semibold">* Wajib diisi</span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                    <div>
                      <label className="block font-bold text-slate-700 mb-1">
                        Periode Sewa <span className="text-red-600">*</span>
                      </label>
                      <input
                        type="date"
                        required
                        value={newLeaseForm.periode_sewa}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, periode_sewa: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">
                        Estimasi Opsi <span className="text-red-600">*</span>
                      </label>
                      <input
                        type="date"
                        required
                        value={newLeaseForm.estimasi_opsi}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, estimasi_opsi: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">
                        Jatuh Tempo Opsi <span className="text-red-600">*</span>
                      </label>
                      <input
                        type="date"
                        required
                        value={newLeaseForm.estimasi_jatuh_tempo_opsi}
                        onChange={(e) =>
                          setNewLeaseForm({ ...newLeaseForm, estimasi_jatuh_tempo_opsi: e.target.value })
                        }
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">
                        Total Investasi (PPh + PPN) <span className="text-red-600">*</span>
                      </label>
                      <input
                        type="number"
                        step="any"
                        required
                        value={newLeaseForm.total_investasi_pph_ppn}
                        onChange={(e) =>
                          setNewLeaseForm({ ...newLeaseForm, total_investasi_pph_ppn: e.target.value })
                        }
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">
                        EBITDA Investasi <span className="text-red-600">*</span>
                      </label>
                      <input
                        type="number"
                        step="any"
                        required
                        value={newLeaseForm.ebitda_investasi}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, ebitda_investasi: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Payback (Tahun)</label>
                      <input
                        type="number"
                        step="0.01"
                        value={newLeaseForm.payback}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, payback: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">PPN</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.ppn}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, ppn: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Total Investasi PPh</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.total_investasi_pph}
                        onChange={(e) =>
                          setNewLeaseForm({ ...newLeaseForm, total_investasi_pph: e.target.value })
                        }
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Nilai Sipil</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.nilai_sipil}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, nilai_sipil: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Jenis Bangunan</label>
                      <select
                        value={newLeaseForm.jenis_bangunan}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, jenis_bangunan: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      >
                        <option value="">-- Pilih Jenis Bangunan --</option>
                        {leaseOptions.jenis_bangunan.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Kepemilikan</label>
                      <select
                        value={newLeaseForm.kepemilikan}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, kepemilikan: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      >
                        <option value="">-- Pilih Kepemilikan --</option>
                        {leaseOptions.kepemilikan.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sewa / Tahun</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sewa_per_tahun}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_per_tahun: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sewa Murah</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sewa_murah}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_murah: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sewa Wajar</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sewa_wajar}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_wajar: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sewa Mahal</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sewa_mahal}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_mahal: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sipil Murah</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sipil_murah}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sipil_murah: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sipil Wajar</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sipil_wajar}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sipil_wajar: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-700 mb-1">Sipil Mahal</label>
                      <input
                        type="number"
                        step="any"
                        value={newLeaseForm.sipil_mahal}
                        onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sipil_mahal: e.target.value })}
                        className="w-full px-2.5 py-1.5 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>
                  </div>

                  <div className="flex justify-end gap-2 pt-2">
                    <button
                      type="button"
                      onClick={() => setShowAddLeaseModal(false)}
                      className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-slate-700 font-bold cursor-pointer"
                    >
                      Batal
                    </button>
                    <button
                      type="submit"
                      disabled={insertingLease}
                      className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white font-bold inline-flex items-center gap-1.5 cursor-pointer"
                    >
                      <Plus className="w-3.5 h-3.5" />
                      {insertingLease ? 'Menyimpan Periode Baru...' : 'Insert Periode Sewa Baru'}
                    </button>
                  </div>
                </form>
              )}

              {/* TABEL RIWAYAT KONTRAK SEWA (INLINE EDIT + SAVE PER BARIS) */}
              {leases.length === 0 ? (
                <div className="p-6 text-center text-xs text-slate-400 border border-dashed border-slate-200 rounded-lg">
                  Belum ada data kontrak sewa (`fact_lease`) untuk toko {selectedKdtk}. Klik <strong>Tambah Periode Sewa</strong> untuk menambahkan kontrak pertama.
                </div>
              ) : (
                <div className="overflow-x-auto border border-slate-200 rounded-lg">
                  <table className="min-w-[1850px] w-full text-xs border-collapse">
                    <thead>
                      <tr className="bg-slate-800 text-white text-[11px] uppercase tracking-wider">
                        <th className="p-2.5 text-left sticky left-0 bg-slate-800 z-10">Periode Sewa</th>
                        <th className="p-2.5 text-left">Status</th>
                        <th className="p-2.5 text-left">Est. Opsi</th>
                        <th className="p-2.5 text-left">Jatuh Tempo Opsi</th>
                        <th className="p-2.5 text-left">Jenis Bangunan</th>
                        <th className="p-2.5 text-left">Kepemilikan</th>
                        <th className="p-2.5 text-right">Tot. Inv (PPh+PPN)</th>
                        <th className="p-2.5 text-right">PPN</th>
                        <th className="p-2.5 text-right">Tot. Inv PPh</th>
                        <th className="p-2.5 text-right">EBITDA Inv.</th>
                        <th className="p-2.5 text-right">Payback</th>
                        <th className="p-2.5 text-right">Nilai Sipil</th>
                        <th className="p-2.5 text-right">Sewa / Tahun</th>
                        <th className="p-2.5 text-right">Sewa Murah</th>
                        <th className="p-2.5 text-right">Sewa Wajar</th>
                        <th className="p-2.5 text-right">Sewa Mahal</th>
                        <th className="p-2.5 text-right">Sipil Murah</th>
                        <th className="p-2.5 text-right">Sipil Wajar</th>
                        <th className="p-2.5 text-right">Sipil Mahal</th>
                        <th className="p-2.5 text-center sticky right-0 bg-slate-800 z-10">Aksi</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {leases.map((row) => {
                        const draft = leaseDrafts[row.periode_sewa] || leaseItemToDraft(row);
                        const isSavingRow = savingLeasePeriod === row.periode_sewa;
                        return (
                          <tr
                            key={row.periode_sewa}
                            className={row.is_current ? 'bg-sky-50/40' : 'bg-white hover:bg-slate-50'}
                          >
                            <td className="p-2 font-mono font-bold text-slate-800 whitespace-nowrap sticky left-0 bg-inherit z-10">
                              {row.periode_sewa}
                            </td>
                            <td className="p-2 whitespace-nowrap">
                              {row.is_current ? (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-emerald-100 text-emerald-800">
                                  AKTIF
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-500">
                                  HISTORI
                                </span>
                              )}
                            </td>
                            <td className="p-1.5">
                              <input
                                type="date"
                                value={draft.estimasi_opsi}
                                onChange={(e) =>
                                  handleLeaseDraftChange(row.periode_sewa, 'estimasi_opsi', e.target.value)
                                }
                                className="px-2 py-1 border border-slate-300 rounded bg-white"
                              />
                            </td>
                            <td className="p-1.5">
                              <input
                                type="date"
                                value={draft.estimasi_jatuh_tempo_opsi}
                                onChange={(e) =>
                                  handleLeaseDraftChange(
                                    row.periode_sewa,
                                    'estimasi_jatuh_tempo_opsi',
                                    e.target.value
                                  )
                                }
                                className="px-2 py-1 border border-slate-300 rounded bg-white"
                              />
                            </td>
                            <td className="p-1.5">
                              <select
                                value={draft.jenis_bangunan}
                                onChange={(e) =>
                                  handleLeaseDraftChange(row.periode_sewa, 'jenis_bangunan', e.target.value)
                                }
                                className="w-40 px-2 py-1 border border-slate-300 rounded bg-white"
                              >
                                <option value="">-</option>
                                {leaseOptions.jenis_bangunan.map((opt) => (
                                  <option key={opt} value={opt}>
                                    {opt}
                                  </option>
                                ))}
                              </select>
                            </td>
                            <td className="p-1.5">
                              <select
                                value={draft.kepemilikan}
                                onChange={(e) =>
                                  handleLeaseDraftChange(row.periode_sewa, 'kepemilikan', e.target.value)
                                }
                                className="w-32 px-2 py-1 border border-slate-300 rounded bg-white"
                              >
                                <option value="">-</option>
                                {leaseOptions.kepemilikan.map((opt) => (
                                  <option key={opt} value={opt}>
                                    {opt}
                                  </option>
                                ))}
                              </select>
                            </td>
                            {(
                              [
                                'total_investasi_pph_ppn',
                                'ppn',
                                'total_investasi_pph',
                                'ebitda_investasi',
                                'payback',
                                'nilai_sipil',
                                'sewa_per_tahun',
                                'sewa_murah',
                                'sewa_wajar',
                                'sewa_mahal',
                                'sipil_murah',
                                'sipil_wajar',
                                'sipil_mahal',
                              ] as const
                            ).map((numField) => (
                              <td key={numField} className="p-1.5">
                                <input
                                  type="number"
                                  step="any"
                                  value={draft[numField]}
                                  onChange={(e) =>
                                    handleLeaseDraftChange(row.periode_sewa, numField, e.target.value)
                                  }
                                  className="w-28 px-2 py-1 text-right border border-slate-300 rounded bg-white"
                                />
                              </td>
                            ))}
                            <td className="p-1.5 text-center sticky right-0 bg-inherit z-10">
                              <button
                                type="button"
                                disabled={isSavingRow}
                                onClick={() => handleSaveLeaseRow(row.periode_sewa)}
                                className="px-3 py-1.5 rounded bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-[11px] font-bold inline-flex items-center gap-1 cursor-pointer"
                              >
                                <Save className="w-3 h-3" />
                                {isSavingRow ? '...' : 'Save'}
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
