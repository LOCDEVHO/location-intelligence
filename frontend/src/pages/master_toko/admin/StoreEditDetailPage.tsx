import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  Building2,
  Calendar,
  CheckCircle2,
  Landmark,
  Layers,
  Plus,
  Trash2,
  Loader2,
  MapPin,
  Send,
  TrendingUp,
} from 'lucide-react';
import apiClient from '../../../api/client';
import { useAuth } from '../../../context/AuthContext';
import type {
  AdminStoreContext,
  AdminStoreDetailResponse,
  AdminStoreLocationForm,
  AdminStoreProfileForm,
  BranchOption,
} from '../../../types/adminMasterToko';
import type { StoreEditRequestItem } from '../../../types/storeEditWorkflow';

export const StoreEditDetailPage: React.FC = () => {
  const { kdtk } = useParams<{ kdtk: string }>();
  const location = useLocation();
  const navigate = useNavigate();
  const { user } = useAuth();

  const isCabangRole = user?.role === 'CABANG';
  const lockedBranchCode = isCabangRole
    ? (user?.kode_cabang || user?.username || '').trim().toUpperCase()
    : '';

  const stateRequestId = (location.state as { requestId?: number } | null)?.requestId ?? null;

  const [requestId, setRequestId] = useState<number | null>(stateRequestId);
  const [loading, setLoading] = useState<boolean>(true);
  const [sending, setSending] = useState<boolean>(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const [contextData, setContextData] = useState<AdminStoreContext | null>(null);
  const [locForm, setLocForm] = useState<AdminStoreLocationForm | null>(null);
  const [profForm, setProfForm] = useState<AdminStoreProfileForm | null>(null);
  const [branches, setBranches] = useState<BranchOption[]>([]);
  const [leases, setLeases] = useState<Array<Record<string, any>>>([]);

  useEffect(() => {
    const loadData = async () => {
      if (!kdtk) return;
      setLoading(true);
      setFeedback(null);

      try {
        // 1. Cari tiket aktif ALLOWED untuk KDTK ini bila requestId belum ada di state
        let resolvedReqId = stateRequestId;
        if (!resolvedReqId) {
          const { data: reqResp } = await apiClient.get<{
            results: StoreEditRequestItem[];
          }>('/admin/master-toko/store-edit-requests/', {
            params: { kdtk, status: 'ALLOWED', limit: 5 },
          });
          const allowedReq = reqResp.results?.[0];
          if (allowedReq) {
            resolvedReqId = allowedReq.id;
          }
        }
        setRequestId(resolvedReqId);

        if (!resolvedReqId) {
          setFeedback({
            type: 'error',
            message: `Tidak ditemukan tiket edit berstatus ALLOWED untuk toko ${kdtk}. Pastikan request Anda sudah di-approve terlebih dahulu.`,
          });
          setLoading(false);
          return;
        }

        // 2. Muat detail toko saat ini
        const { data } = await apiClient.get<AdminStoreDetailResponse>(
          `/admin/master-toko/stores/${encodeURIComponent(kdtk)}/`
        );
        setContextData(data.context);
        setLocForm(data.location);
        setProfForm(data.profile);
        setBranches(data.branches || []);
        setLeases(((data as unknown as { leases?: Array<Record<string, any>> }).leases) || []);
      } catch (err: unknown) {
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
          `Gagal memuat detail toko ${kdtk}.`;
        setFeedback({ type: 'error', message: msg });
      } finally {
        setLoading(false);
      }
    };

    void loadData();
  }, [kdtk, stateRequestId]);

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

  const handleSendDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!requestId || !locForm || !profForm) return;

    const confirmed = window.confirm(
      `Kirim draft perubahan toko ${kdtk} untuk review final LOCAM / Superadmin? Setelah dikirim, form akan terkunci sampai proses review selesai.`
    );
    if (!confirmed) return;

    setSending(true);
    setFeedback(null);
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
        leases,
      };

      await apiClient.post(
        `/admin/master-toko/store-edit-requests/${requestId}/submit-draft/`,
        payload
      );

      navigate('/master-toko/admin/store', { replace: true });
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Gagal mengirim draft perubahan. Pastikan setidaknya ada satu field yang diubah.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setSending(false);
    }
  };

  const handleAddLeaseRow = () => {
    setLeases((prev) => [
      {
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
        sewa_per_tahun: '',
        kepemilikan: 'Landlord',
        is_current: true,
        _isNew: true,
      },
      ...prev.map((row) => ({ ...row, is_current: false })),
    ]);
  };

  const handleLeaseChange = (index: number, field: string, value: string | boolean) => {
    setLeases((prev) =>
      prev.map((row, i) => (i === index ? { ...row, [field]: value } : row))
    );
  };

  const handleRemoveNewLeaseRow = (index: number) => {
    setLeases((prev) => {
      const next = prev.filter((_, i) => i !== index);
      if (next.length > 0 && !next.some((r) => r.is_current)) {
        next[0] = { ...next[0], is_current: true };
      }
      return next;
    });
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-16 text-center text-xs text-slate-500 flex flex-col items-center gap-2">
        <Loader2 className="w-6 h-6 animate-spin text-[#0066B3]" />
        <span>Memuat detail edit toko {kdtk}...</span>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Top Back Bar */}
      <div className="flex items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => navigate('/master-toko/admin/store')}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 cursor-pointer transition"
        >
          <ArrowLeft className="w-4 h-4" /> Kembali ke Request Edit Store
        </button>

        {requestId && (
          <span className="px-3 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 text-[11px] font-bold">
            Draft Mode — Request #{requestId} (ALLOWED)
          </span>
        )}
      </div>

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

      {contextData && locForm && profForm && requestId && (
        <form onSubmit={handleSendDraft} className="space-y-5">
          {/* Header Identitas Toko */}
          <div className="bg-gradient-to-r from-slate-900 to-slate-800 text-white rounded-xl p-5 shadow-sm border border-slate-700">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded bg-[#0066B3] text-white font-mono text-xs font-extrabold">
                    {contextData.kdtk}
                  </span>
                  <span className="text-xs font-mono text-slate-300">LOC: {contextData.loc_id}</span>
                </div>
                <h1 className="text-base md:text-lg font-extrabold mt-1.5">{profForm.store_name}</h1>
                <p className="text-xs text-slate-300 mt-1 flex items-center gap-1.5">
                  <Building2 className="w-3.5 h-3.5 text-[#FFCC00]" />
                  {contextData.region} • SM: {contextData.sm} • RLM: {contextData.rlm} • LOCAM:{' '}
                  {contextData.locam} • Cabang: {contextData.branch_id}
                </p>
              </div>
            </div>
          </div>

          {/* 1. Lokasi & Status Operasional */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h2 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <MapPin className="w-4 h-4" /> Lokasi &amp; Status Operasional
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">Cabang (branch_id)</label>
                <select
                  value={isCabangRole ? lockedBranchCode : locForm.branch_id}
                  disabled={isCabangRole}
                  onChange={(e) => setLocForm({ ...locForm, branch_id: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white disabled:bg-slate-100 disabled:text-slate-600"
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
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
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
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Kabupaten / Kota</label>
                <input
                  type="text"
                  value={locForm.regency}
                  onChange={(e) => setLocForm({ ...locForm, regency: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Kecamatan</label>
                <input
                  type="text"
                  value={locForm.district}
                  onChange={(e) => setLocForm({ ...locForm, district: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Kelurahan / Desa</label>
                <input
                  type="text"
                  value={locForm.village}
                  onChange={(e) => setLocForm({ ...locForm, village: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
            </div>
          </div>

          {/* 2. Identitas & Klasifikasi Toko */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h2 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <Layers className="w-4 h-4" /> Identitas &amp; Klasifikasi Toko
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">Nama Toko (store_name)</label>
                <input
                  type="text"
                  required
                  value={profForm.store_name}
                  onChange={(e) => setProfForm({ ...profForm, store_name: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div className="flex items-end pb-2">
                <label className="inline-flex items-center gap-2.5 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={profForm.is_current}
                    onChange={(e) => setProfForm({ ...profForm, is_current: e.target.checked })}
                    className="w-4 h-4 rounded border-slate-300 text-[#0066B3]"
                  />
                  <span className="font-bold text-slate-700">Profil Aktif (is_current)</span>
                </label>
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Store Format</label>
                <input
                  type="text"
                  value={profForm.store_format}
                  onChange={(e) => setProfForm({ ...profForm, store_format: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Store Type</label>
                <input
                  type="text"
                  value={profForm.store_type}
                  onChange={(e) => setProfForm({ ...profForm, store_type: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">DC</label>
                <input
                  type="text"
                  value={profForm.dc}
                  onChange={(e) => setProfForm({ ...profForm, dc: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Class</label>
                <input
                  type="text"
                  value={profForm.class}
                  onChange={(e) => setProfForm({ ...profForm, class: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Subclass</label>
                <input
                  type="text"
                  value={profForm.subclass}
                  onChange={(e) => setProfForm({ ...profForm, subclass: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Socioclass</label>
                <input
                  type="text"
                  value={profForm.socioclass}
                  onChange={(e) => setProfForm({ ...profForm, socioclass: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Domain</label>
                <input
                  type="text"
                  value={profForm.domain}
                  onChange={(e) => setProfForm({ ...profForm, domain: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Subdomain</label>
                <input
                  type="text"
                  value={profForm.subdomain}
                  onChange={(e) => setProfForm({ ...profForm, subdomain: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
            </div>
          </div>

          {/* 3. Target SPDRAB */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h2 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <TrendingUp className="w-4 h-4" /> Target SPDRAB
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Total</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Dry</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab_dry ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab_dry: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Coffee</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab_coffee ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab_coffee: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">SPDRAB Non-Coffee</label>
                <input
                  type="number"
                  step="any"
                  value={profForm.spdrab_noncoffee ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, spdrab_noncoffee: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
            </div>
          </div>

          {/* 4. Tanggal Operasional & Aset Rak */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <h2 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] flex items-center gap-2 border-b border-slate-100 pb-2.5">
              <Calendar className="w-4 h-4" /> Tanggal Operasional &amp; Aset Rak
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block font-bold text-slate-600 mb-1">Tanggal Buka (tglbuka)</label>
                <input
                  type="date"
                  value={profForm.tglbuka ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, tglbuka: e.target.value || null })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Tanggal PKM (tglpkm)</label>
                <input
                  type="date"
                  value={profForm.tglpkm ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, tglpkm: e.target.value || null })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Tanggal Tutup (tgltutup)</label>
                <input
                  type="date"
                  value={profForm.tgltutup ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, tgltutup: e.target.value || null })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Jumlah Modis</label>
                <input
                  type="number"
                  value={profForm.modis ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, modis: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-600 mb-1">Jumlah Cooler</label>
                <input
                  type="number"
                  value={profForm.cooler ?? ''}
                  onChange={(e) => setProfForm({ ...profForm, cooler: e.target.value })}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
            </div>
          </div>

          {/* 5. Kontrak Sewa & Investasi (fact_lease — Mode Draft) */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
              <div>
                <h2 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue flex items-center gap-2">
                  <Landmark className="w-4 h-4" /> Kontrak Sewa &amp; Investasi (fact_lease)
                </h2>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Edit nilai baris eksisting atau klik <strong>Add</strong> untuk menambah periode sewa baru di memori draft. Semua perubahan terkirim sekaligus saat klik <strong>Send</strong>.
                </p>
              </div>
              <button
                type="button"
                onClick={handleAddLeaseRow}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-brand-blue hover:bg-[#005291] text-white text-xs font-bold cursor-pointer transition"
              >
                <Plus className="w-3.5 h-3.5" /> Add Periode Sewa
              </button>
            </div>

            {leases.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-400 border border-dashed border-slate-200 rounded-lg">
                Belum ada data kontrak sewa &amp; investasi untuk toko ini. Klik <strong>Add Periode Sewa</strong> untuk menambahkan.
              </div>
            ) : (
              <div className="overflow-x-auto border border-slate-200 rounded-lg">
                <table className="w-full text-left border-collapse text-xs">
                  <thead className="bg-slate-900 text-white text-[10px] font-extrabold uppercase tracking-wider">
                    <tr>
                      <th className="py-2.5 px-3 whitespace-nowrap">Periode Sewa</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Est. Opsi</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Periode Akhir Sewa</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Total Inv (PPh+PPN)</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">PPN</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Total Inv (PPh)</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">EBITDA Investasi</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Payback (bln)</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Nilai Sipil</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Sewa / Tahun</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Jenis Bangunan</th>
                      <th className="py-2.5 px-3 whitespace-nowrap">Kepemilikan</th>
                      <th className="py-2.5 px-3 text-center whitespace-nowrap">Aktif</th>
                      <th className="py-2.5 px-2 text-center whitespace-nowrap">Aksi</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {leases.map((row, idx) => (
                      <tr key={row._isNew ? `new-${idx}` : `${row.periode_sewa}-${idx}`} className={row.is_current ? 'bg-sky-50/40' : 'bg-white'}>
                        <td className="p-2 min-w-[130px]">
                          <input
                            type="date"
                            value={row.periode_sewa ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'periode_sewa', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[130px]">
                          <input
                            type="date"
                            value={row.estimasi_opsi ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'estimasi_opsi', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[130px]">
                          <input
                            type="date"
                            value={row.estimasi_jatuh_tempo_opsi ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'estimasi_jatuh_tempo_opsi', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[130px]">
                          <input
                            type="number"
                            step="any"
                            value={row.total_investasi_pph_ppn ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'total_investasi_pph_ppn', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[110px]">
                          <input
                            type="number"
                            step="any"
                            value={row.ppn ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'ppn', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[130px]">
                          <input
                            type="number"
                            step="any"
                            value={row.total_investasi_pph ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'total_investasi_pph', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[120px]">
                          <input
                            type="number"
                            step="any"
                            value={row.ebitda_investasi ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'ebitda_investasi', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[95px]">
                          <input
                            type="number"
                            step="any"
                            value={row.payback ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'payback', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[120px]">
                          <input
                            type="number"
                            step="any"
                            value={row.nilai_sipil ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'nilai_sipil', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[120px]">
                          <input
                            type="number"
                            step="any"
                            value={row.sewa_per_tahun ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'sewa_per_tahun', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[120px]">
                          <input
                            type="text"
                            value={row.jenis_bangunan ?? ''}
                            onChange={(e) => handleLeaseChange(idx, 'jenis_bangunan', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded text-xs"
                          />
                        </td>
                        <td className="p-2 min-w-[115px]">
                          <select
                            value={row.kepemilikan ?? 'Landlord'}
                            onChange={(e) => handleLeaseChange(idx, 'kepemilikan', e.target.value)}
                            className="w-full px-2 py-1 border border-slate-300 rounded bg-white text-xs"
                          >
                            <option value="Landlord">Landlord</option>
                            <option value="Indomaret">Indomaret</option>
                          </select>
                        </td>
                        <td className="p-2 text-center">
                          <span
                            className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              row.is_current
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : 'bg-slate-100 text-slate-500'
                            }`}
                          >
                            {row.is_current ? 'TRUE' : 'FALSE'}
                          </span>
                        </td>
                        <td className="p-2 text-center">
                          {row._isNew ? (
                            <button
                              type="button"
                              onClick={() => handleRemoveNewLeaseRow(idx)}
                              title="Hapus baris baru"
                              className="p-1 rounded hover:bg-red-50 text-red-600 cursor-pointer"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          ) : (
                            <span className="text-[10px] text-slate-400">—</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Action Bar Bawah: 1 Tombol Utama "Send" */}
          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={sending}
              className="w-full sm:w-auto px-8 py-3 rounded-xl bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-extrabold uppercase tracking-wider inline-flex items-center justify-center gap-2 shadow-sm transition cursor-pointer"
            >
              {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              {sending ? 'Mengirim Draft...' : 'Send'}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
