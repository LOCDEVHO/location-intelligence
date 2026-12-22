import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ImagePlus, Save } from 'lucide-react';
import apiClient from '../../api/client';

interface StoreDetail {
  id: number;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string | null;
  spdrab: number | null;
  spd: number | null;
  pnl: number | null;
  evaluasi: string;
  nama_kompetitor: string;
  jarak_kompetitor_m: number | null;
  est_spd_kompetitor: number | null;
  foto_toko_path: string;
  foto_kompetitor_path: string;
}

const fmtNum = (val: number | null | undefined) => {
  if (val === null || val === undefined) return '-';
  return Math.round(val).toLocaleString('id-ID');
};

export const WarRoomStoreUploadPage: React.FC = () => {
  const { storeId } = useParams();
  const navigate = useNavigate();

  const [store, setStore] = useState<StoreDetail | null>(null);
  const [evaluasi, setEvaluasi] = useState('');
  const [namaKompetitor, setNamaKompetitor] = useState('');
  const [jarakM, setJarakM] = useState('');
  const [estSpd, setEstSpd] = useState('');
  const [fotoToko, setFotoToko] = useState<File | null>(null);
  const [fotoKompetitor, setFotoKompetitor] = useState<File | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const loadStore = async () => {
      try {
        const { data } = await apiClient.get('/war-room/active-stores/');
        const found = (data.stores || []).find((s: StoreDetail) => String(s.id) === String(storeId));
        if (found) {
          setStore(found);
          setEvaluasi(found.evaluasi || '');
          setNamaKompetitor(found.nama_kompetitor || '');
          setJarakM(found.jarak_kompetitor_m != null ? String(found.jarak_kompetitor_m) : '');
          setEstSpd(found.est_spd_kompetitor != null ? String(found.est_spd_kompetitor) : '');
        }
      } finally {
        setLoading(false);
      }
    };
    loadStore();
  }, [storeId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storeId) return;
    setSaving(true);
    setErrorMsg(null);
    try {
      const formData = new FormData();
      formData.append('evaluasi', evaluasi);
      formData.append('nama_kompetitor', namaKompetitor);
      if (jarakM) formData.append('jarak_kompetitor_m', jarakM);
      if (estSpd) formData.append('est_spd_kompetitor', estSpd);
      if (fotoToko) formData.append('foto_toko', fotoToko);
      if (fotoKompetitor) formData.append('foto_kompetitor', fotoKompetitor);

      await apiClient.post(`/war-room/stores/${storeId}/submit/`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      navigate('/reports/war-room/stores');
    } catch {
      setErrorMsg('Gagal menyimpan data War Room toko. Periksa kembali isian Anda.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-xs text-slate-500">Memuat detail toko...</div>;
  }

  if (!store) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-6 text-center space-y-3">
        <p className="text-sm font-bold text-slate-800">Toko tidak ditemukan pada sesi aktif.</p>
        <button
          type="button"
          onClick={() => navigate('/reports/war-room/stores')}
          className="px-4 py-2 rounded-lg bg-brand-blue text-white text-xs font-bold cursor-pointer"
        >
          Kembali ke War Room Store List
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-extrabold text-slate-900">Upload Data War Room Store</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Unggah foto toko, foto kompetitor (opsional), serta penjelasan dan action plan cabang.
          </p>
        </div>
        <button
          type="button"
          onClick={() => navigate('/reports/war-room/stores')}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-bold text-slate-700 hover:bg-slate-50 cursor-pointer"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Kembali
        </button>
      </div>

      {/* Store Preview */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs">
        <h2 className="text-xs font-bold uppercase text-slate-500 mb-3">Store Preview</h2>
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
            <div className="text-[10px] font-bold text-slate-500">KDTK / NAMA TOKO</div>
            <div className="font-bold text-slate-900 mt-0.5">{store.kdtk} — {store.nama_toko}</div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
            <div className="text-[10px] font-bold text-slate-500">CABANG / TGL GO</div>
            <div className="font-bold text-slate-900 mt-0.5">{store.cabang} • {store.tgl_go || '-'}</div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
            <div className="text-[10px] font-bold text-slate-500">SPDRAB</div>
            <div className="font-bold text-slate-900 mt-0.5">Rp {fmtNum(store.spdrab)}</div>
          </div>
          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
            <div className="text-[10px] font-bold text-slate-500">SPD PERIODE</div>
            <div className="font-bold text-slate-900 mt-0.5">Rp {fmtNum(store.spd)}</div>
          </div>
          <div className="bg-red-50 rounded-lg p-3 border border-red-200">
            <div className="text-[10px] font-bold text-red-700">PNL PERIODE</div>
            <div className={`font-bold mt-0.5 ${(store.pnl ?? 0) < 0 ? 'text-red-700' : 'text-emerald-700'}`}>
              Rp {fmtNum(store.pnl)}
            </div>
          </div>
        </div>
      </div>

      {/* Form Input */}
      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-4">
        {errorMsg && (
          <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700 font-semibold">
            {errorMsg}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="border-2 border-dashed border-brand-blue/50 bg-blue-50/40 rounded-xl p-4 space-y-2">
            <label className="flex items-center gap-2 text-xs font-bold text-brand-blue">
              <ImagePlus className="w-4 h-4" />
              Foto Toko (Tampak Depan)
            </label>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => setFotoToko(e.target.files?.[0] || null)}
              className="block w-full text-xs text-slate-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-brand-blue file:text-white hover:file:bg-blue-700 cursor-pointer"
            />
            {store.foto_toko_path && (
              <p className="text-[11px] text-slate-500">Tersimpan: {store.foto_toko_path}</p>
            )}
          </div>

          <div className="border-2 border-dashed border-slate-300 bg-slate-50 rounded-xl p-4 space-y-2">
            <label className="flex items-center gap-2 text-xs font-bold text-slate-700">
              <ImagePlus className="w-4 h-4" />
              Foto Kompetitor (Opsional)
            </label>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => setFotoKompetitor(e.target.files?.[0] || null)}
              className="block w-full text-xs text-slate-600 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-bold file:bg-slate-700 file:text-white hover:file:bg-slate-800 cursor-pointer"
            />
            {store.foto_kompetitor_path && (
              <p className="text-[11px] text-slate-500">Tersimpan: {store.foto_kompetitor_path}</p>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Nama Kompetitor</label>
            <input
              type="text"
              value={namaKompetitor}
              onChange={(e) => setNamaKompetitor(e.target.value)}
              placeholder="Contoh: Alfamart / Grosir Sembako"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden"
            />
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Jarak Kompetitor (m)</label>
            <input
              type="number"
              value={jarakM}
              onChange={(e) => setJarakM(e.target.value)}
              placeholder="Contoh: 120"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden"
            />
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">Est. SPD Kompetitor</label>
            <input
              type="number"
              value={estSpd}
              onChange={(e) => setEstSpd(e.target.value)}
              placeholder="Contoh: 15000000"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden"
            />
          </div>
        </div>

        <div>
          <label className="block text-[11px] font-bold text-slate-500 uppercase mb-1">
            Penjelasan & Action Plan
          </label>
          <textarea
            rows={4}
            value={evaluasi}
            onChange={(e) => setEvaluasi(e.target.value)}
            placeholder="Tuliskan analisa penyebab performa toko dan rencana action plan cabang..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-brand-blue text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            <Save className="w-4 h-4" />
            {saving ? 'Menyimpan...' : 'Upload & Simpan (Set DONE)'}
          </button>
        </div>
      </form>
    </div>
  );
};
