import { fmtAccounting as fmtNum } from '../../utils/formatters';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ImagePlus, Upload } from 'lucide-react';
import apiClient from '../../api/client';

interface StoreDetail {
  id: number;
  publish_date?: string;
  region?: string;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string | null;
  spdrab: number | null;
  spd: number | null;
  pnl: number | null;
  status?: string;
  evaluasi: string;
  foto_toko_path: string;
  foto_kompetitor_path: string;
  foto_toko_url?: string | null;
  foto_kompetitor_url?: string | null;
}


export const WarRoomStoreUploadPage: React.FC = () => {
  const { storeId } = useParams();
  const navigate = useNavigate();

  const [store, setStore] = useState<StoreDetail | null>(null);
  const [evaluasi, setEvaluasi] = useState('');

  const [fotoToko, setFotoToko] = useState<File | null>(null);
  const [fotoTokoPreview, setFotoTokoPreview] = useState<string | null>(null);

  const [fotoKompetitor, setFotoKompetitor] = useState<File | null>(null);
  const [fotoKompetitorPreview, setFotoKompetitorPreview] = useState<string | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const loadStore = async () => {
      try {
        const { data } = await apiClient.get<StoreDetail>(`/war-room/stores/${storeId}/`);
        setStore(data);
        setEvaluasi(data.evaluasi || '');
        if (data.foto_toko_url) setFotoTokoPreview(data.foto_toko_url);
        if (data.foto_kompetitor_url) setFotoKompetitorPreview(data.foto_kompetitor_url);
      } catch {
        setStore(null);
      } finally {
        setLoading(false);
      }
    };
    if (storeId) loadStore();
  }, [storeId]);

  const handleFileChange = (
    file: File | null,
    setFile: React.Dispatch<React.SetStateAction<File | null>>,
    setPreview: React.Dispatch<React.SetStateAction<string | null>>
  ) => {
    setFile(file);
    if (file) {
      setPreview(URL.createObjectURL(file));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storeId) return;
    if (!fotoToko && !store?.foto_toko_path) {
      setErrorMsg('Foto Toko wajib diunggah sebelum menyimpan.');
      return;
    }

    setSaving(true);
    setErrorMsg(null);
    try {
      const formData = new FormData();
      formData.append('evaluasi', evaluasi);
      if (fotoToko) formData.append('foto_toko', fotoToko);
      if (fotoKompetitor) formData.append('foto_kompetitor', fotoKompetitor);

      await apiClient.post(`/war-room/stores/${storeId}/submit/`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      navigate('/reports/war-room/stores');
    } catch (err: any) {
      setErrorMsg(
        err?.response?.data?.detail ||
          'Gagal menyimpan data War Room toko. Periksa kembali isian Anda.'
      );
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-xs text-slate-500">
        Memuat detail toko...
      </div>
    );
  }

  if (!store) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-6 text-center space-y-3">
        <p className="text-sm font-bold text-slate-800">Toko tidak ditemukan.</p>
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
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-extrabold text-slate-900">Upload Data War Room Store</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Unggah Foto Toko, Foto Kompetitor (opsional), serta penjelasan dan action plan cabang.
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

      {errorMsg && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-semibold text-red-700">
          {errorMsg}
        </div>
      )}

      {/* Store Preview */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs">
        <h2 className="text-sm font-bold text-slate-800 mb-3">Store Preview</h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-[10px] font-bold text-slate-500 uppercase">Cabang</p>
            <p className="font-bold text-slate-900 mt-0.5">{store.cabang}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-[10px] font-bold text-slate-500 uppercase">KDTK</p>
            <p className="font-bold text-brand-blue mt-0.5">{store.kdtk}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 col-span-2">
            <p className="text-[10px] font-bold text-slate-500 uppercase">Nama Toko</p>
            <p className="font-bold text-slate-900 mt-0.5">{store.nama_toko}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-[10px] font-bold text-slate-500 uppercase">TGL GO</p>
            <p className="font-semibold text-slate-700 mt-0.5">{store.tgl_go || '-'}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-[10px] font-bold text-slate-500 uppercase">SPDRAB</p>
            <p className="font-bold tabular-nums text-slate-900 mt-0.5">{fmtNum(store.spdrab)}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-[10px] font-bold text-slate-500 uppercase">SPD</p>
            <p className="font-bold tabular-nums text-slate-900 mt-0.5">{fmtNum(store.spd)}</p>
          </div>
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-[10px] font-bold text-slate-500 uppercase">PNL</p>
            <p
              className={`font-bold tabular-nums mt-0.5 ${
                (store.pnl ?? 0) < 0 ? 'text-red-600' : 'text-emerald-700'
              }`}
            >
              {fmtNum(store.pnl)}
            </p>
          </div>
        </div>
      </div>

      {/* Form Input Toko */}
      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-4"
      >
        <h2 className="text-sm font-bold text-slate-800">Input Data Toko</h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Foto Kompetitor (Kiri - Opsional) */}
          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 hover:border-brand-blue p-4 cursor-pointer transition min-h-[200px] bg-slate-50/50">
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) =>
                handleFileChange(
                  e.target.files?.[0] || null,
                  setFotoKompetitor,
                  setFotoKompetitorPreview
                )
              }
            />
            {fotoKompetitorPreview ? (
              <img
                src={fotoKompetitorPreview}
                alt="Preview Foto Kompetitor"
                className="max-h-48 rounded-lg object-contain"
              />
            ) : (
              <div className="text-center space-y-1.5 text-slate-500">
                <ImagePlus className="w-7 h-7 mx-auto text-slate-400" />
                <p className="text-xs font-bold text-slate-700">Upload Foto Kompetitor (Opsional)</p>
                <p className="text-[11px]">Biarkan kosong jika tidak ada kompetitor</p>
              </div>
            )}
          </label>

          {/* Foto Toko (Kanan - Wajib) */}
          <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 hover:border-brand-blue p-4 cursor-pointer transition min-h-[200px] bg-slate-50/50">
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(e) =>
                handleFileChange(e.target.files?.[0] || null, setFotoToko, setFotoTokoPreview)
              }
            />
            {fotoTokoPreview ? (
              <img
                src={fotoTokoPreview}
                alt="Preview Foto Toko"
                className="max-h-48 rounded-lg object-contain"
              />
            ) : (
              <div className="text-center space-y-1.5 text-slate-500">
                <ImagePlus className="w-7 h-7 mx-auto text-brand-blue" />
                <p className="text-xs font-bold text-slate-700">
                  Upload Foto Toko <span className="text-red-500">*</span>
                </p>
                <p className="text-[11px]">Format JPG/PNG, otomatis dikompres sistem</p>
              </div>
            )}
          </label>
        </div>

        {/* Penjelasan & Action Plan */}
        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1.5">
            Penjelasan &amp; Action Plan
          </label>
          <textarea
            rows={5}
            value={evaluasi}
            onChange={(e) => setEvaluasi(e.target.value)}
            placeholder="Tuliskan penjelasan kondisi toko dan action plan perbaikan..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-5 py-2 rounded-lg bg-brand-blue text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            <Upload className="w-3.5 h-3.5" />
            {saving ? 'Mengunggah...' : 'Upload'}
          </button>
        </div>
      </form>
    </div>
  );
};
