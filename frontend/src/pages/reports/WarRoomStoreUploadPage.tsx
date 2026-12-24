import { fmtAccounting as fmtNum } from '../../utils/formatters';
import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ImagePlus, Upload } from 'lucide-react';
import apiClient from '../../api/client';

const COMPETITOR_OPTIONS = ['Stand Alone', 'HH100', 'HC400', 'HC800'] as const;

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
  gps_bulan?: number | null;
  nama_kompetitor?: string | null;
  jarak_kompetitor_m?: number | null;
  est_spd_kompetitor?: number | null;
  foto_toko_path: string;
  foto_kompetitor_path: string;
  foto_toko_url?: string | null;
  foto_kompetitor_url?: string | null;
}

export const WarRoomStoreUploadPage: React.FC = () => {
  const { storeId } = useParams();
  const navigate = useNavigate();

  const [store, setStore] = useState<StoreDetail | null>(null);

  // Input Data Store
  const [evaluasi, setEvaluasi] = useState('');
  const [namaKompetitor, setNamaKompetitor] = useState('');
  const [gpsBulan, setGpsBulan] = useState('');
  const [fotoToko, setFotoToko] = useState<File | null>(null);
  const [fotoTokoPreview, setFotoTokoPreview] = useState<string | null>(null);

  // Input Data Competitor
  const [competitorType, setCompetitorType] = useState<string>('Stand Alone');
  const [jarakKompetitorM, setJarakKompetitorM] = useState<string>('');
  const [estSpdKompetitor, setEstSpdKompetitor] = useState<string>('');
  const [fotoKompetitor, setFotoKompetitor] = useState<File | null>(null);
  const [fotoKompetitorPreview, setFotoKompetitorPreview] = useState<string | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const isStandAlone = competitorType === 'Stand Alone';

  useEffect(() => {
    const loadStore = async () => {
      try {
        const { data } = await apiClient.get<StoreDetail>(`/war-room/stores/${storeId}/`);
        setStore(data);
        setEvaluasi(data.evaluasi || '');
        setNamaKompetitor(data.nama_kompetitor || '');
        setGpsBulan(data.gps_bulan != null ? String(data.gps_bulan) : '');

        const existingComp = data.nama_kompetitor?.trim();
        if (existingComp && COMPETITOR_OPTIONS.includes(existingComp as any)) {
          setCompetitorType(existingComp);
        } else {
          setCompetitorType('Stand Alone');
        }

        setJarakKompetitorM(
          data.jarak_kompetitor_m !== null && data.jarak_kompetitor_m !== undefined
            ? String(data.jarak_kompetitor_m)
            : ''
        );
        setEstSpdKompetitor(
          data.est_spd_kompetitor !== null && data.est_spd_kompetitor !== undefined
            ? String(data.est_spd_kompetitor)
            : ''
        );

        if (data.foto_toko_url) {
          setFotoTokoPreview(data.foto_toko_url);
        }
        if (data.foto_kompetitor_url) {
          setFotoKompetitorPreview(data.foto_kompetitor_url);
        }
      } catch {
        setStore(null);
      } finally {
        setLoading(false);
      }
    };

    if (storeId) {
      loadStore();
    }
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

  const handleCompetitorTypeChange = (value: string) => {
    setCompetitorType(value);
    if (value === 'Stand Alone') {
      setFotoKompetitor(null);
      setFotoKompetitorPreview(null);
      setJarakKompetitorM('');
      setEstSpdKompetitor('');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!storeId) return;

    if (!fotoToko && !store?.foto_toko_path) {
      setErrorMsg('Foto Store wajib diunggah sebelum menyimpan.');
      return;
    }

    setSaving(true);
    setErrorMsg(null);
    try {
      const formData = new FormData();
      formData.append('evaluasi', evaluasi);
      if (gpsBulan.trim() !== '') formData.append('gps_bulan', gpsBulan.trim());
      if (fotoToko) {
        formData.append('foto_toko', fotoToko);
      }

      formData.append('nama_kompetitor', isStandAlone ? 'STAND ALONE' : namaKompetitor.trim());
      if (!isStandAlone) {
        if (fotoKompetitor) {
          formData.append('foto_kompetitor', fotoKompetitor);
        }
        if (jarakKompetitorM.trim() !== '') {
          formData.append('jarak_kompetitor_m', jarakKompetitorM.trim());
        }
        if (estSpdKompetitor.trim() !== '') {
          formData.append('est_spd_kompetitor', estSpdKompetitor.trim());
        }
      }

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
      {/* 1. Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-extrabold text-slate-900">Upload Data War Room Store</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Lengkapi foto store, action plan cabang, serta informasi kompetitor di sekitar lokasi.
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

      {/* 2. Store Preview */}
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

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* 3. Input Data Store */}
        <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-4">
          <h2 className="text-sm font-bold text-slate-800">Input Data Store</h2>

          <div>
            <p className="text-xs font-bold text-slate-700 mb-1.5">
              Upload Foto Store <span className="text-red-500">*</span>
            </p>
            <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 hover:border-brand-blue p-4 cursor-pointer transition min-h-[190px] bg-slate-50/50">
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
                  alt="Preview Foto Store"
                  className="max-h-48 rounded-lg object-contain"
                />
              ) : (
                <div className="text-center space-y-1.5 text-slate-500">
                  <ImagePlus className="w-7 h-7 mx-auto text-brand-blue" />
                  <p className="text-xs font-bold text-slate-700">Pilih Foto Store</p>
                  <p className="text-[11px]">Format JPG/PNG, otomatis dikompres sistem</p>
                </div>
              )}
            </label>
          </div>

                    <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              GPS (Bulan)
            </label>
            <input
              type="number"
              min={0}
              step={1}
              value={gpsBulan}
              onChange={(e) => setGpsBulan(e.target.value)}
              placeholder="Contoh: 12"
              className="w-full max-w-xs rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>

<div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">
              Action Plan
            </label>
            <textarea
              rows={5}
              value={evaluasi}
              onChange={(e) => setEvaluasi(e.target.value)}
              placeholder="Tuliskan penjelasan kondisi toko dan action plan perbaikan..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden"
            />
          </div>
        </div>

        {/* 4. Input Data Competitor */}
        <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-4">
          <h2 className="text-sm font-bold text-slate-800">Input Data Competitor</h2>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">
              Kategori / Kode Kompetitor
            </label>
            <select
              value={competitorType}
              onChange={(e) => handleCompetitorTypeChange(e.target.value)}
              className="w-full sm:w-72 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 focus:border-brand-blue focus:outline-hidden"
            >
              {COMPETITOR_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <div>
            <p className="text-xs font-bold text-slate-700 mb-1.5">
              Upload Foto Kompetitor
            </p>
            <label
              className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-4 transition min-h-[190px] ${
                isStandAlone
                  ? 'border-slate-200 bg-slate-100 cursor-not-allowed opacity-60'
                  : 'border-slate-300 hover:border-brand-blue bg-slate-50/50 cursor-pointer'
              }`}
            >
              <input
                type="file"
                accept="image/*"
                disabled={isStandAlone}
                className="hidden"
                onChange={(e) =>
                  handleFileChange(
                    e.target.files?.[0] || null,
                    setFotoKompetitor,
                    setFotoKompetitorPreview
                  )
                }
              />
              {fotoKompetitorPreview && !isStandAlone ? (
                <img
                  src={fotoKompetitorPreview}
                  alt="Preview Foto Kompetitor"
                  className="max-h-48 rounded-lg object-contain"
                />
              ) : (
                <div className="text-center space-y-1.5 text-slate-500">
                  <ImagePlus className="w-7 h-7 mx-auto text-slate-400" />
                  <p className="text-xs font-bold text-slate-700">
                    {isStandAlone ? 'Nonaktif (Stand Alone)' : 'Pilih Foto Kompetitor'}
                  </p>
                  <p className="text-[11px]">
                    {isStandAlone
                      ? 'Tidak perlu unggah foto jika kategori Stand Alone'
                      : 'Format JPG/PNG, otomatis dikompres sistem'}
                  </p>
                </div>
              )}
            </label>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">
              Nama Kompetitor
            </label>
            <input
              type="text"
              value={isStandAlone ? '' : namaKompetitor}
              onChange={(e) => setNamaKompetitor(e.target.value)}
              disabled={isStandAlone}
              placeholder={isStandAlone ? 'Nonaktif (Stand Alone)' : 'Contoh: Alfamidi / Indomaret'}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:bg-slate-100 disabled:text-slate-400 disabled:cursor-not-allowed"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                Jarak dalam M
              </label>
              <input
                type="number"
                min={0}
                step="1"
                disabled={isStandAlone}
                value={jarakKompetitorM}
                onChange={(e) => setJarakKompetitorM(e.target.value)}
                placeholder={isStandAlone ? '-' : 'Contoh: 150'}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden disabled:bg-slate-100 disabled:text-slate-400 disabled:cursor-not-allowed"
              />
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">
                Estimasi SPD
              </label>
              <input
                type="number"
                min={0}
                step="any"
                disabled={isStandAlone}
                value={estSpdKompetitor}
                onChange={(e) => setEstSpdKompetitor(e.target.value)}
                placeholder={isStandAlone ? '-' : 'Contoh: 12000000'}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-brand-blue focus:outline-hidden disabled:bg-slate-100 disabled:text-slate-400 disabled:cursor-not-allowed"
              />
            </div>
          </div>
        </div>

        {/* 5. Button Upload */}
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-brand-blue text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
          >
            <Upload className="w-3.5 h-3.5" />
            {saving ? 'Mengunggah...' : 'Upload'}
          </button>
        </div>
      </form>
    </div>
  );
};