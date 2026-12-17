import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  FileEdit,
  FileSignature,
  Layers,
  Lock,
  MapPin,
  Plus,
  Save,
  Search,
  Send,
  Store,
  Trash2,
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
  const [savingAll, setSavingAll] = useState<boolean>(false);

  const [contextData, setContextData] = useState<AdminStoreContext | null>(null);
  const [locForm, setLocForm] = useState<AdminStoreLocationForm | null>(null);
  const [profForm, setProfForm] = useState<AdminStoreProfileForm | null>(null);

  // State Kontrak Sewa (fact_lease SCD Type 2)
  const [leases, setLeases] = useState<AdminStoreLeaseItem[]>([]);
  const [selectedLeasePeriod, setSelectedLeasePeriod] = useState<string>('');
  const [leaseDrafts, setLeaseDrafts] = useState<Record<string, LeaseDraftRow>>({});
  const [leaseOptions, setLeaseOptions] = useState<AdminStoreLeaseOptions>(DEFAULT_LEASE_OPTIONS);

  const [showPublishNewLease, setShowPublishNewLease] = useState<boolean>(false);
  const [newLeaseForm, setNewLeaseForm] = useState<NewLeaseFormState>(EMPTY_NEW_LEASE);
  const [publishingLease, setPublishingLease] = useState<boolean>(false);
  const [deletingLeasePeriod, setDeletingLeasePeriod] = useState<string | null>(null);

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const syncLeasesState = (items: AdminStoreLeaseItem[] | undefined, preferredPeriod?: string) => {
    const list = items || [];
    setLeases(list);
    const nextDrafts: Record<string, LeaseDraftRow> = {};
    for (const row of list) {
      nextDrafts[row.periode_sewa] = leaseItemToDraft(row);
    }
    setLeaseDrafts(nextDrafts);

    if (list.length === 0) {
      setSelectedLeasePeriod('');
    } else if (preferredPeriod && list.some((r) => r.periode_sewa === preferredPeriod)) {
      setSelectedLeasePeriod(preferredPeriod);
    } else {
      const currentRow = list.find((r) => r.is_current) || list[0];
      setSelectedLeasePeriod(currentRow.periode_sewa);
    }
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
    if (!kdtk) return;
    setFeedback(null);
    setSelectedKdtk(kdtk);
    setLoadingDetail(true);
    setShowPublishNewLease(false);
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

  // Tombol SAVE Utama: menyimpan Lokasi, Profil, dan baris Kontrak Sewa yang sedang dipilih (jika ada)
  const handleSaveAll = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedKdtk || !locForm || !profForm) return;

    setFeedback(null);
    setSavingAll(true);
    try {
      const storePayload = {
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

      const { data: storeResp } = await apiClient.patch<AdminStoreDetailResponse>(
        `/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/`,
        storePayload
      );

      setContextData(storeResp.context);
      setLocForm(storeResp.location);
      setProfForm(storeResp.profile);

      let latestLeases = storeResp.leases;
      if (selectedLeasePeriod && leaseDrafts[selectedLeasePeriod]) {
        const { data: leaseResp } = await apiClient.patch<{
          detail?: string;
          leases: AdminStoreLeaseItem[];
        }>(
          `/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/leases/${encodeURIComponent(selectedLeasePeriod)}/`,
          buildLeasePayloadFromDraft(leaseDrafts[selectedLeasePeriod])
        );
        latestLeases = leaseResp.leases;
      }

      if (latestLeases) {
        syncLeasesState(latestLeases, selectedLeasePeriod);
      }

      setFeedback({
        type: 'success',
        message: `Perubahan Master Toko ${selectedKdtk}${selectedLeasePeriod ? ` & Kontrak Sewa (${selectedLeasePeriod})` : ''} berhasil disimpan.`,
      });
      handleSearch();
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: Record<string, unknown> } })?.response?.data;
      const msg =
        (typeof errData?.detail === 'string' && errData.detail) ||
        'Gagal menyimpan perubahan Master Toko. Periksa kembali isian form.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setSavingAll(false);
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

  // Tombol Publish: Insert periode sewa baru (SCD Type 2 -> is_current = TRUE, periode lama otomatis FALSE)
  const handlePublishNewLease = async () => {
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
          '5 kolom wajib (Periode Sewa, Estimasi Opsi, Jatuh Tempo Opsi, Total Investasi PPh+PPN, dan EBITDA Investasi) harus diisi sebelum Publish.',
      });
      return;
    }

    setFeedback(null);
    setPublishingLease(true);
    try {
      const payload = {
        periode_sewa: newLeaseForm.periode_sewa,
        ...buildLeasePayloadFromDraft(newLeaseForm),
      };
      const { data } = await apiClient.post<{
        detail?: string;
        leases: AdminStoreLeaseItem[];
      }>(`/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/leases/`, payload);

      syncLeasesState(data.leases, payload.periode_sewa);
      setNewLeaseForm(EMPTY_NEW_LEASE);
      setShowPublishNewLease(false);
      setFeedback({
        type: 'success',
        message:
          data.detail ||
          `Periode sewa baru (${payload.periode_sewa}) berhasil di-Publish sebagai kontrak aktif (SCD Type 2).`,
      });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { detail?: string } } })?.response?.data;
      setFeedback({
        type: 'error',
        message: errData?.detail || 'Gagal mem-publish periode sewa baru.',
      });
    } finally {
      setPublishingLease(false);
    }
  };

  // Tombol Delete: Hapus baris periode sewa terpilih dari fact_lease
  const handleDeleteLeasePeriod = async (periodeSewa: string) => {
    if (!selectedKdtk || !periodeSewa) return;
    const confirmed = window.confirm(
      `Hapus data kontrak sewa toko ${selectedKdtk} untuk periode ${periodeSewa}? Tindakan ini tidak dapat dibatalkan.`
    );
    if (!confirmed) return;

    setFeedback(null);
    setDeletingLeasePeriod(periodeSewa);
    try {
      const { data } = await apiClient.delete<{
        detail?: string;
        leases: AdminStoreLeaseItem[];
      }>(
        `/admin/master-toko/stores/${encodeURIComponent(selectedKdtk)}/leases/${encodeURIComponent(periodeSewa)}/`
      );
      syncLeasesState(data.leases);
      setFeedback({
        type: 'success',
        message: data.detail || `Kontrak sewa periode ${periodeSewa} berhasil dihapus.`,
      });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { detail?: string } } })?.response?.data;
      setFeedback({
        type: 'error',
        message: errData?.detail || `Gagal menghapus kontrak sewa periode ${periodeSewa}.`,
      });
    } finally {
      setDeletingLeasePeriod(null);
    }
  };

  const activeLeaseObj = leases.find((r) => r.periode_sewa === selectedLeasePeriod) || null;
  const activeLeaseDraft = selectedLeasePeriod ? leaseDrafts[selectedLeasePeriod] || null : null;

  return (
    <div className="space-y-6">
      {/* ===================================================================== */}
      {/* 1. HEADER                                                             */}
      {/* ===================================================================== */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[10px] font-extrabold uppercase tracking-[0.18em] text-brand-blue">
            {isCabangRole ? `MASTER TOKO CABANG — ${lockedBranchCode}` : 'ADMINISTRATOR — MASTER TOKO'}
          </span>
          <h1 className="text-lg md:text-xl font-extrabold text-slate-900 mt-0.5 flex items-center gap-2">
            <FileEdit className="w-5 h-5 text-brand-blue" /> Edit Master Toko &amp; Kontrak Sewa
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Kelola lokasi operasional, identitas profil, target SPDRAB, aset rak, dan riwayat kontrak sewa toko.
          </p>
        </div>

        {isCabangRole && lockedBranchCode && (
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-50 text-brand-blue border border-sky-200 text-xs font-bold">
            <Lock className="w-3.5 h-3.5" /> Scope Cabang: {lockedBranchCode}
          </span>
        )}
      </div>

      {/* ===================================================================== */}
      {/* 2. FILTER                                                             */}
      {/* ===================================================================== */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xs font-extrabold uppercase tracking-wider text-slate-800 flex items-center gap-2">
            <Search className="w-4 h-4 text-brand-blue" /> Filter &amp; Pencarian Toko
          </h2>
          <span className="text-[11px] text-slate-500">
            {searching ? 'Memuat daftar toko...' : `${searchResults.length} toko ditemukan`}
          </span>
        </div>

        {/* Grid Filter: 1 kolom di layar S, 2 kolom di layar M ke atas */}
        <form onSubmit={handleSearch} className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-bold text-slate-600 mb-1">Kata Kunci (KDTK / LOC ID / Nama Toko)</label>
            <div className="flex gap-2">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ketik KDTK, LOC ID, atau Nama Toko..."
                className="flex-1 px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30 focus:border-brand-blue"
              />
              <button
                type="submit"
                disabled={searching}
                className="px-4 py-2 rounded-lg bg-brand-blue hover:bg-[#005291] text-white font-bold cursor-pointer transition shrink-0"
              >
                {searching ? '...' : 'Cari'}
              </button>
            </div>
          </div>

          <div>
            <label className="block font-bold text-slate-600 mb-1">Filter Cabang</label>
            <select
              value={isCabangRole ? lockedBranchCode : branchFilter}
              disabled={isCabangRole}
              onChange={(e) => {
                const nextBranch = e.target.value;
                setBranchFilter(nextBranch);
                handleSearch(undefined, query, nextBranch);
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

        {/* Pilih Toko dari Hasil Filter */}
        <div className="pt-2 border-t border-slate-100">
          <label className="block text-xs font-bold text-slate-600 mb-1.5">
            Pilih Toko yang Akan Diedit
          </label>
          <select
            value={selectedKdtk || ''}
            onChange={(e) => {
              if (e.target.value) loadStoreDetail(e.target.value);
            }}
            className="w-full px-3 py-2.5 text-xs font-semibold border border-slate-300 rounded-lg bg-slate-50/70 focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
          >
            <option value="">-- Pilih salah satu toko ({searchResults.length} tersedia) --</option>
            {searchResults.map((st) => (
              <option key={st.kdtk} value={st.kdtk}>
                {st.kdtk} ({st.loc_id}) — {st.store_name} [{st.branch_id} • {st.status}]
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Feedback Alert */}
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
            <AlertCircle className="w-4 h-4 shrink-0 text-brand-red mt-0.5" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {/* ===================================================================== */}
      {/* 3. CONTENT                                                            */}
      {/* ===================================================================== */}
      {!selectedKdtk ? (
        <div className="bg-white rounded-xl border border-dashed border-slate-300 p-12 text-center">
          <Store className="w-10 h-10 text-slate-300 mx-auto mb-3" />
          <h3 className="text-sm font-bold text-slate-700">Belum Ada Toko Dipilih</h3>
          <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
            Gunakan bagian Filter di atas untuk mencari dan memilih KDTK toko yang ingin diperbarui.
          </p>
        </div>
      ) : loadingDetail || !contextData || !locForm || !profForm ? (
        <div className="bg-white rounded-xl border border-slate-200 p-12 text-center text-xs text-slate-500">
          Memuat detail Master Toko {selectedKdtk}...
        </div>
      ) : (
        <form onSubmit={handleSaveAll} className="space-y-5">
          {/* 3A. HEADER TOKO */}
          <div className="bg-linear-to-r from-slate-900 to-slate-800 text-white rounded-xl p-5 shadow-sm border border-slate-700">
            <div className="flex flex-wrap items-start justify-between gap-3 pb-3 border-b border-slate-700/80">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded bg-brand-blue text-white font-mono text-xs font-extrabold">
                    {contextData.kdtk}
                  </span>
                  <span className="text-xs font-mono text-slate-300">LOC: {contextData.loc_id}</span>
                  {contextData.predecessor && (
                    <span className="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[11px] font-semibold">
                      Predecessor: {contextData.predecessor}
                    </span>
                  )}
                </div>
                <h2 className="text-base md:text-lg font-extrabold mt-1.5">{profForm.store_name}</h2>
              </div>

              <div className="flex items-center gap-2">
                <span
                  className={`px-2.5 py-1 rounded-full text-[11px] font-bold ${
                    locForm.status === 'ACTIVE'
                      ? 'bg-sky-500/20 text-sky-300 border border-sky-500/30'
                      : 'bg-red-500/20 text-red-300 border border-red-500/30'
                  }`}
                >
                  {locForm.status}
                </span>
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

            {/* Grid Header Toko: 1 kolom layar S, 2 kolom layar M */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-3 text-xs">
              <div className="flex items-center gap-2 text-slate-300">
                <Building2 className="w-3.5 h-3.5 text-brand-yellow shrink-0" />
                <span>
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

          {/* 3B. LOKASI & STATUS OPERASIONAL (Max 1 grid S, 2 grid M) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <MapPin className="w-4 h-4" /> Lokasi &amp; Status Operasional
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">Cabang (branch_id)</label>
                <select
                  value={isCabangRole ? lockedBranchCode : locForm.branch_id}
                  disabled={isCabangRole}
                  onChange={(e) => setLocForm({ ...locForm, branch_id: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white disabled:bg-slate-100 disabled:text-slate-600 focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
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
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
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
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Kabupaten / Kota</label>
                <input
                  type="text"
                  value={locForm.regency}
                  onChange={(e) => setLocForm({ ...locForm, regency: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Kecamatan</label>
                <input
                  type="text"
                  value={locForm.district}
                  onChange={(e) => setLocForm({ ...locForm, district: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Kelurahan / Desa</label>
                <input
                  type="text"
                  value={locForm.village}
                  onChange={(e) => setLocForm({ ...locForm, village: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>
            </div>
          </div>

          {/* 3C. IDENTITAS & KLASIFIKASI TOKO (Max 1 grid S, 2 grid M) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <Layers className="w-4 h-4" /> Identitas &amp; Klasifikasi Toko
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">Nama Toko (store_name)</label>
                <input
                  type="text"
                  required
                  value={profForm.store_name}
                  onChange={(e) => setProfForm({ ...profForm, store_name: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div className="flex items-end pb-2">
                <label className="inline-flex items-center gap-2.5 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={profForm.is_current}
                    onChange={(e) => setProfForm({ ...profForm, is_current: e.target.checked })}
                    className="w-4 h-4 rounded border-slate-300 text-brand-blue focus:ring-brand-blue"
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
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Store Type</label>
                <input
                  type="text"
                  value={profForm.store_type}
                  onChange={(e) => setProfForm({ ...profForm, store_type: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">DC (Distribution Center)</label>
                <input
                  type="text"
                  value={profForm.dc}
                  onChange={(e) => setProfForm({ ...profForm, dc: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Class</label>
                <input
                  type="text"
                  value={profForm.class}
                  onChange={(e) => setProfForm({ ...profForm, class: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Subclass</label>
                <input
                  type="text"
                  value={profForm.subclass}
                  onChange={(e) => setProfForm({ ...profForm, subclass: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Socioclass</label>
                <input
                  type="text"
                  value={profForm.socioclass}
                  onChange={(e) => setProfForm({ ...profForm, socioclass: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Domain</label>
                <input
                  type="text"
                  value={profForm.domain}
                  onChange={(e) => setProfForm({ ...profForm, domain: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Subdomain</label>
                <input
                  type="text"
                  value={profForm.subdomain}
                  onChange={(e) => setProfForm({ ...profForm, subdomain: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>
            </div>
          </div>

          {/* 3D. TARGET SPDRAB (Max 1 grid S, 2 grid M) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <TrendingUp className="w-4 h-4" /> Target SPDRAB
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Total</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Dry</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab_dry ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab_dry: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Coffee</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab_coffee ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab_coffee: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Non-Coffee</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab_noncoffee ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab_noncoffee: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>
            </div>
          </div>

          {/* 3E. TANGGAL OPERASIONAL & ASET RAK (Max 1 grid S, 2 grid M) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <Calendar className="w-4 h-4" /> Tanggal Operasional &amp; Aset Rak
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">Tanggal Buka (tglbuka)</label>
                <input
                  type="date"
                  value={profForm.tglbuka ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, tglbuka: e.target.value || null })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Tanggal PKM (tglpkm)</label>
                <input
                  type="date"
                  value={profForm.tglpkm ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, tglpkm: e.target.value || null })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Tanggal Tutup (tgltutup)</label>
                <input
                  type="date"
                  value={profForm.tgltutup ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, tgltutup: e.target.value || null })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Jumlah Modis</label>
                <input
                  type="number"
                  value={profForm.modis ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, modis: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Jumlah Cooler</label>
                <input
                  type="number"
                  value={profForm.cooler ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, cooler: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
                />
              </div>
            </div>
          </div>

          {/* 3F. KONTRAK SEWA & INVESTASI + TOMBOL "PUBLISH" & "DELETE" (Max 1 grid S, 2 grid M) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue flex items-center gap-2">
                  <FileSignature className="w-4 h-4" /> Kontrak Sewa &amp; Investasi
                </h3>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Pilih periode kontrak sewa untuk diedit, atau gunakan tombol <strong>Publish</strong> untuk menerbitkan periode sewa baru (SCD Type 2) dan <strong>Delete</strong> untuk menghapus periode.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setShowPublishNewLease((prev) => !prev);
                    setNewLeaseForm(EMPTY_NEW_LEASE);
                  }}
                  className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-2xs transition cursor-pointer"
                >
                  {showPublishNewLease ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
                  {showPublishNewLease ? 'Tutup Form Publish' : 'Periode Baru (Publish)'}
                </button>

                {selectedLeasePeriod && (
                  <button
                    type="button"
                    disabled={deletingLeasePeriod === selectedLeasePeriod}
                    onClick={() => handleDeleteLeasePeriod(selectedLeasePeriod)}
                    className="px-3.5 py-2 rounded-lg bg-brand-red hover:bg-red-700 disabled:opacity-60 text-white text-xs font-bold inline-flex items-center gap-1.5 shadow-2xs transition cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    {deletingLeasePeriod === selectedLeasePeriod ? 'Menghapus...' : 'Delete'}
                  </button>
                )}
              </div>
            </div>

            {/* SUB-FORM PUBLISH PERIODE SEWA BARU (SCD TYPE 2) */}
            {showPublishNewLease && (
              <div className="p-4 rounded-xl bg-emerald-50/70 border border-emerald-200 space-y-4 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-emerald-200 pb-2">
                  <span className="font-extrabold text-emerald-900 uppercase tracking-wider">
                    Publish Periode Kontrak Sewa Baru (Aktifkan sebagai IS_CURRENT = TRUE)
                  </span>
                  <span className="text-[11px] text-emerald-700 font-semibold">* Wajib diisi</span>
                </div>

                {/* Grid 1 kolom layar S, 2 kolom layar M */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block font-bold text-slate-700 mb-1">
                      Periode Sewa <span className="text-red-600">*</span>
                    </label>
                    <input
                      type="date"
                      value={newLeaseForm.periode_sewa}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, periode_sewa: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">
                      Estimasi Opsi <span className="text-red-600">*</span>
                    </label>
                    <input
                      type="date"
                      value={newLeaseForm.estimasi_opsi}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, estimasi_opsi: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">
                      Jatuh Tempo Opsi <span className="text-red-600">*</span>
                    </label>
                    <input
                      type="date"
                      value={newLeaseForm.estimasi_jatuh_tempo_opsi}
                      onChange={(e) =>
                        setNewLeaseForm({ ...newLeaseForm, estimasi_jatuh_tempo_opsi: e.target.value })
                      }
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">
                      Total Investasi (PPh + PPN) <span className="text-red-600">*</span>
                    </label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.total_investasi_pph_ppn}
                      onChange={(e) =>
                        setNewLeaseForm({ ...newLeaseForm, total_investasi_pph_ppn: e.target.value })
                      }
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">
                      EBITDA Investasi <span className="text-red-600">*</span>
                    </label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.ebitda_investasi}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, ebitda_investasi: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Payback (Tahun)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={newLeaseForm.payback}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, payback: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">PPN</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.ppn}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, ppn: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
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
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Nilai Sipil</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.nilai_sipil}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, nilai_sipil: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Jenis Bangunan</label>
                    <select
                      value={newLeaseForm.jenis_bangunan}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, jenis_bangunan: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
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
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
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
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Sewa Murah</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.sewa_murah}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_murah: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Sewa Wajar</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.sewa_wajar}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_wajar: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Sewa Mahal</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.sewa_mahal}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sewa_mahal: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Sipil Murah</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.sipil_murah}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sipil_murah: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Sipil Wajar</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.sipil_wajar}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sipil_wajar: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>

                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Sipil Mahal</label>
                    <input
                      type="number"
                      step="any"
                      value={newLeaseForm.sipil_mahal}
                      onChange={(e) => setNewLeaseForm({ ...newLeaseForm, sipil_mahal: e.target.value })}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap justify-end gap-2 pt-2 border-t border-emerald-200">
                  <button
                    type="button"
                    onClick={() => setShowPublishNewLease(false)}
                    className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-slate-700 font-bold cursor-pointer"
                  >
                    Batal
                  </button>
                  <button
                    type="button"
                    disabled={publishingLease}
                    onClick={handlePublishNewLease}
                    className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white font-bold inline-flex items-center gap-1.5 cursor-pointer"
                  >
                    <Send className="w-3.5 h-3.5" />
                    {publishingLease ? 'Mem-publish...' : 'Publish'}
                  </button>
                </div>
              </div>
            )}

            {/* EDITOR KONTRAK SEWA EKSISTING (Max 1 grid S, 2 grid M) */}
            {leases.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-400 border border-dashed border-slate-200 rounded-lg">
                Belum ada data kontrak sewa untuk toko {selectedKdtk}. Klik <strong>Periode Baru (Publish)</strong> untuk menambahkan kontrak sewa pertama.
              </div>
            ) : (
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs bg-slate-50 p-3.5 rounded-lg border border-slate-200">
                  <div>
                    <label className="block font-bold text-slate-700 mb-1">Pilih Periode Kontrak Sewa</label>
                    <select
                      value={selectedLeasePeriod}
                      onChange={(e) => setSelectedLeasePeriod(e.target.value)}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white font-mono font-bold"
                    >
                      {leases.map((item) => (
                        <option key={item.periode_sewa} value={item.periode_sewa}>
                          {item.periode_sewa} — {item.is_current ? 'AKTIF (IS_CURRENT = TRUE)' : 'HISTORI'}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-end pb-1">
                    {activeLeaseObj && (
                      <div className="flex items-center gap-2">
                        <span
                          className={`px-2.5 py-1 rounded-full text-[11px] font-extrabold ${
                            activeLeaseObj.is_current
                              ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                              : 'bg-slate-200 text-slate-600'
                          }`}
                        >
                          {activeLeaseObj.is_current ? 'STATUS: AKTIF (IS_CURRENT)' : 'STATUS: HISTORI'}
                        </span>
                      </div>
                    )}
                  </div>
                </div>

                {activeLeaseDraft && selectedLeasePeriod && (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Estimasi Opsi</label>
                      <input
                        type="date"
                        value={activeLeaseDraft.estimasi_opsi}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'estimasi_opsi', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Jatuh Tempo Opsi</label>
                      <input
                        type="date"
                        value={activeLeaseDraft.estimasi_jatuh_tempo_opsi}
                        onChange={(e) =>
                          handleLeaseDraftChange(
                            selectedLeasePeriod,
                            'estimasi_jatuh_tempo_opsi',
                            e.target.value
                          )
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Jenis Bangunan</label>
                      <select
                        value={activeLeaseDraft.jenis_bangunan}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'jenis_bangunan', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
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
                      <label className="block font-bold text-slate-600 mb-1">Kepemilikan</label>
                      <select
                        value={activeLeaseDraft.kepemilikan}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'kepemilikan', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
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
                      <label className="block font-bold text-slate-600 mb-1">Total Investasi (PPh + PPN)</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.total_investasi_pph_ppn}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'total_investasi_pph_ppn', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">PPN</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.ppn}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'ppn', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Total Investasi PPh</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.total_investasi_pph}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'total_investasi_pph', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">EBITDA Investasi</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.ebitda_investasi}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'ebitda_investasi', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Payback (Tahun)</label>
                      <input
                        type="number"
                        step="0.01"
                        value={activeLeaseDraft.payback}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'payback', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Nilai Sipil</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.nilai_sipil}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'nilai_sipil', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sewa / Tahun</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sewa_per_tahun}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sewa_per_tahun', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sewa Murah</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sewa_murah}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sewa_murah', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sewa Wajar</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sewa_wajar}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sewa_wajar', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sewa Mahal</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sewa_mahal}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sewa_mahal', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sipil Murah</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sipil_murah}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sipil_murah', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sipil Wajar</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sipil_wajar}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sipil_wajar', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>

                    <div>
                      <label className="block font-bold text-slate-600 mb-1">Sipil Mahal</label>
                      <input
                        type="number"
                        step="any"
                        value={activeLeaseDraft.sipil_mahal}
                        onChange={(e) =>
                          handleLeaseDraftChange(selectedLeasePeriod, 'sipil_mahal', e.target.value)
                        }
                        className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                      />
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* 3G. TOMBOL "SAVE" */}
          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={savingAll}
              className="w-full sm:w-auto px-8 py-3 rounded-xl bg-brand-blue hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-extrabold uppercase tracking-wider inline-flex items-center justify-center gap-2 shadow-sm transition cursor-pointer"
            >
              <Save className="w-4 h-4" />
              {savingAll ? 'Menyimpan...' : 'SAVE'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
