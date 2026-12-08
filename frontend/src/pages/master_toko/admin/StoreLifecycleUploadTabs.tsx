import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FileSpreadsheet,
  Info,
  UploadCloud,
  X,
} from 'lucide-react';
import apiClient from '../../../api/client';

interface FieldDef {
  key: string;
  label: string;
  placeholder?: string;
  required?: boolean;
}

interface FieldGroup {
  title: string;
  description?: string;
  defaultOpen?: boolean;
  fields: FieldDef[];
}

interface GenericStoreCsvUploaderProps {
  title: string;
  subtitle: string;
  endpoint: string;
  bannerText: string;
  submitLabel: string;
  groups: FieldGroup[];
}

interface UploadModalState {
  open: boolean;
  status: 'success' | 'error';
  title: string;
  message: string;
  data?: any;
}

const GenericStoreCsvUploader: React.FC<GenericStoreCsvUploaderProps> = ({
  title,
  subtitle,
  endpoint,
  bannerText,
  submitLabel,
  groups,
}) => {
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [colMap, setColMap] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    groups.forEach((g) =>
      g.fields.forEach((f) => {
        init[f.key] = '';
      })
    );
    return init;
  });
  const [openSections, setOpenSections] = useState<Record<number, boolean>>(() => {
    const init: Record<number, boolean> = {};
    groups.forEach((g, idx) => {
      init[idx] = Boolean(g.defaultOpen);
    });
    return init;
  });

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any | null>(null);
  const [modal, setModal] = useState<UploadModalState>({
    open: false,
    status: 'success',
    title: '',
    message: '',
  });

  useEffect(() => {
    if (!modal.open) return;
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') {
        setModal((prev) => ({ ...prev, open: false }));
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [modal.open]);

  const closeModal = () => setModal((prev) => ({ ...prev, open: false }));

  const handleColChange = (key: string, val: string) => {
    setColMap((prev) => ({ ...prev, [key]: val.toUpperCase().replace(/[^A-Z]/g, '').slice(0, 3) }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setResult(null);

    if (!csvFile) {
      const msg = 'Silakan pilih file CSV terlebih dahulu.';
      setError(msg);
      setModal({
        open: true,
        status: 'error',
        title: 'File CSV Belum Dipilih',
        message: msg,
      });
      return;
    }

    for (const g of groups) {
      for (const f of g.fields) {
        if (f.required && !colMap[f.key]?.trim()) {
          const msg = `Kolom wajib "${f.label}" harus diisi huruf kolom Excel-nya (mis. A, B, C).`;
          setError(msg);
          setModal({
            open: true,
            status: 'error',
            title: 'Pemetaan Kolom Belum Lengkap',
            message: msg,
          });
          return;
        }
      }
    }

    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('csv_file', csvFile);
      Object.entries(colMap).forEach(([k, v]) => {
        if (v.trim()) formData.append(k, v.trim());
      });

      const res = await apiClient.post(endpoint, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 180000,
      });
      setResult(res.data);
      setModal({
        open: true,
        status: 'success',
        title: 'Upload & Pemrosesan CSV Berhasil',
        message: res.data?.detail || 'Data CSV berhasil diproses ke database.',
        data: res.data,
      });
    } catch (err: any) {
      console.error('Upload CSV Error:', err?.response?.status, err?.response?.data || err);
      const data = err?.response?.data;
      let msg = 'Gagal memproses file CSV.';
      if (typeof data === 'string' && data.trim()) {
        msg = data.slice(0, 400);
      } else if (data?.detail) {
        msg = String(data.detail);
      } else if (data && typeof data === 'object') {
        const fieldErrors = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : String(v)}`)
          .join(' | ');
        if (fieldErrors) msg = fieldErrors;
      } else if (err?.message) {
        msg = `${msg} (${err.message})`;
      }
      setError(msg);
      setModal({
        open: true,
        status: 'error',
        title: 'Upload CSV Gagal Diproses',
        message: msg,
      });
    } finally {
      setSubmitting(false);
    }
  };

  const renderSummaryStats = (summary: any) => {
    const skippedTotal =
      (summary.skipped_existing_count ?? 0) +
      (summary.not_found_count ?? 0) +
      (summary.not_found_old_count ?? 0) +
      (summary.skipped_invalid_rows ?? 0);

    return (
      <div className="space-y-3 text-xs">
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-2.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Total Baris CSV
            </div>
            <div className="text-base font-extrabold text-slate-900 mt-0.5">
              {summary.rows_in_csv ?? 0}
            </div>
          </div>

          {'inserted_count' in summary && (
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-2.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-700">
                Toko Baru Ditambahkan
              </div>
              <div className="text-base font-extrabold text-emerald-800 mt-0.5">
                {summary.inserted_count}
              </div>
            </div>
          )}

          {'updated_count' in summary && (
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-2.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-700">
                Diubah ke INACTIVE
              </div>
              <div className="text-base font-extrabold text-emerald-800 mt-0.5">
                {summary.updated_count}
              </div>
            </div>
          )}

          {'mutated_count' in summary && (
            <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-2.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-700">
                Mutasi KDTK Berhasil
              </div>
              <div className="text-base font-extrabold text-emerald-800 mt-0.5">
                {summary.mutated_count}
              </div>
            </div>
          )}

          <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-amber-700">
              Dilewati / Tidak Ditemukan
            </div>
            <div className="text-base font-extrabold text-amber-800 mt-0.5">{skippedTotal}</div>
          </div>
        </div>

        {summary.sample_inserted?.length > 0 && (
          <div className="rounded-lg bg-emerald-50/70 border border-emerald-200 p-2.5 text-[11px] text-emerald-900">
            <div className="font-bold mb-1">Contoh Toko Baru Tersimpan:</div>
            <ul className="space-y-0.5 max-h-28 overflow-y-auto font-mono">
              {summary.sample_inserted.map((item: any) => (
                <li key={item.kdtk}>
                  {item.kdtk} ({item.loc_id}) — {item.store_name}
                </li>
              ))}
            </ul>
          </div>
        )}

        {summary.sample_mutated?.length > 0 && (
          <div className="rounded-lg bg-emerald-50/70 border border-emerald-200 p-2.5 text-[11px] text-emerald-900">
            <div className="font-bold mb-1">Contoh Mutasi KDTK Berhasil:</div>
            <ul className="space-y-0.5 max-h-28 overflow-y-auto font-mono">
              {summary.sample_mutated.map((item: any) => (
                <li key={`${item.kdtk_old}-${item.kdtk_new}`}>
                  {item.kdtk_old} → {item.kdtk_new} ({item.loc_id})
                  {item.store_name ? ` — ${item.store_name}` : ''}
                </li>
              ))}
            </ul>
          </div>
        )}

        {summary.not_found_kdtk?.length > 0 && (
          <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-[11px] text-amber-900">
            <span className="font-bold">KDTK tidak ditemukan ({summary.not_found_count}): </span>
            <span className="font-mono">{summary.not_found_kdtk.join(', ')}</span>
          </div>
        )}

        {summary.not_found_old_kdtk?.length > 0 && (
          <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-[11px] text-amber-900">
            <span className="font-bold">
              KDTK Lama tidak ditemukan ({summary.not_found_old_count}):{' '}
            </span>
            <span className="font-mono">{summary.not_found_old_kdtk.join(', ')}</span>
          </div>
        )}

        {summary.skipped_existing_kdtk?.length > 0 && (
          <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5 text-[11px] text-amber-900">
            <span className="font-bold">
              KDTK sudah ada / dilewati ({summary.skipped_existing_count}):{' '}
            </span>
            <span className="font-mono">{summary.skipped_existing_kdtk.join(', ')}</span>
          </div>
        )}

        {summary.skipped_reasons?.length > 0 && (
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-2.5 text-[11px] text-slate-700">
            <div className="font-bold mb-1">Catatan Baris Dilewati:</div>
            <ul className="list-disc pl-4 space-y-0.5 max-h-24 overflow-y-auto">
              {summary.skipped_reasons.map((reason: string, idx: number) => (
                <li key={idx}>{reason}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="space-y-5">
      {/* Pop-Up Modal Notifikasi Sukses / Gagal */}
      {modal.open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-[1px] p-4"
          onClick={closeModal}
          role="dialog"
          aria-modal="true"
          aria-labelledby="upload-result-modal-title"
        >
          <div
            className="w-full max-w-lg rounded-2xl bg-white border border-slate-200 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header Modal */}
            <div
              className={`px-5 py-4 flex items-start justify-between gap-3 border-b ${
                modal.status === 'success'
                  ? 'bg-emerald-50 border-emerald-200'
                  : 'bg-red-50 border-red-200'
              }`}
            >
              <div className="flex items-start gap-3">
                {modal.status === 'success' ? (
                  <div className="w-9 h-9 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center shrink-0">
                    <CheckCircle2 className="w-5 h-5" />
                  </div>
                ) : (
                  <div className="w-9 h-9 rounded-full bg-red-100 text-red-700 flex items-center justify-center shrink-0">
                    <AlertCircle className="w-5 h-5" />
                  </div>
                )}
                <div>
                  <h3
                    id="upload-result-modal-title"
                    className={`text-sm md:text-base font-extrabold ${
                      modal.status === 'success' ? 'text-emerald-950' : 'text-red-950'
                    }`}
                  >
                    {modal.title}
                  </h3>
                  {csvFile && (
                    <p className="text-[11px] text-slate-600 mt-0.5 truncate max-w-xs sm:max-w-sm">
                      File: <span className="font-mono font-semibold">{csvFile.name}</span>
                    </p>
                  )}
                </div>
              </div>

              <button
                type="button"
                onClick={closeModal}
                aria-label="Tutup notifikasi"
                className="p-1.5 rounded-lg text-slate-500 hover:text-slate-800 hover:bg-black/5 transition cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Isi Modal */}
            <div className="p-5 space-y-4 max-h-[70vh] overflow-y-auto">
              <div
                className={`rounded-xl border p-3.5 text-xs leading-relaxed ${
                  modal.status === 'success'
                    ? 'bg-emerald-50/50 border-emerald-200 text-emerald-950 font-medium'
                    : 'bg-red-50/60 border-red-200 text-red-800 font-medium wrap-break-words'
                }`}
              >
                {modal.message}
              </div>

              {modal.status === 'success' && modal.data && renderSummaryStats(modal.data)}

              {modal.status === 'error' && (
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3 text-[11px] text-slate-600 space-y-1">
                  <div className="font-bold text-slate-800">Langkah Pemeriksaan Cepat:</div>
                  <ul className="list-disc pl-4 space-y-0.5">
                    <li>Pastikan huruf kolom Excel (A, B, C, ...) sesuai dengan header file CSV.</li>
                    <li>Pastikan format tanggal pada file CSV menggunakan YYYY-MM-DD (mis. 2026-11-12).</li>
                    <li>Pastikan seluruh KDTK yang direferensikan sudah terdaftar di Master Toko.</li>
                  </ul>
                </div>
              )}
            </div>

            {/* Footer Modal dengan Tombol Close */}
            <div className="px-5 py-3.5 bg-slate-50 border-t border-slate-200 flex items-center justify-end">
              <button
                type="button"
                onClick={closeModal}
                className={`h-9 px-5 rounded-lg text-xs font-bold text-white shadow-xs transition cursor-pointer ${
                  modal.status === 'success'
                    ? 'bg-emerald-600 hover:bg-emerald-700'
                    : 'bg-slate-800 hover:bg-slate-900'
                }`}
              >
                Tutup
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <h2 className="text-base md:text-lg font-bold text-slate-900">{title}</h2>
        <p className="text-xs md:text-sm text-slate-500 mt-0.5">{subtitle}</p>

        <div className="mt-3 rounded-lg bg-sky-50 border border-sky-200 p-3 flex items-start gap-2.5 text-xs text-sky-900">
          <Info className="w-4 h-4 text-brand-blue shrink-0 mt-0.5" />
          <span>{bannerText}</span>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5 space-y-5">
        {/* File CSV Input */}
        <div>
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 mb-1.5">
            File CSV Sumber <span className="text-red-600">*</span>
          </label>
          <label className="flex items-center justify-between gap-3 rounded-lg border-2 border-dashed border-slate-300 hover:border-brand-blue bg-slate-50 px-4 py-3 cursor-pointer transition">
            <div className="flex items-center gap-2.5 min-w-0">
              <FileSpreadsheet className="w-5 h-5 text-brand-blue shrink-0" />
              <span className="text-xs md:text-sm font-medium text-slate-700 truncate">
                {csvFile ? csvFile.name : 'Pilih file .csv (separator koma atau titik koma)...'}
              </span>
            </div>
            <span className="px-3 py-1 rounded-md bg-white border border-slate-300 text-xs font-semibold text-slate-700 shrink-0">
              Browse
            </span>
            <input
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
            />
          </label>
        </div>

        {/* Field Groups */}
        <div className="space-y-3">
          {groups.map((group, idx) => {
            const isOpen = openSections[idx];
            return (
              <div key={group.title} className="rounded-xl border border-slate-200 overflow-hidden">
                <button
                  type="button"
                  onClick={() => setOpenSections((prev) => ({ ...prev, [idx]: !prev[idx] }))}
                  className="w-full px-4 py-3 bg-slate-50 hover:bg-slate-100 flex items-center justify-between text-left transition cursor-pointer"
                >
                  <div>
                    <div className="text-xs font-bold uppercase tracking-wider text-slate-800">
                      {group.title}
                    </div>
                    {group.description && (
                      <div className="text-[11px] text-slate-500 mt-0.5">{group.description}</div>
                    )}
                  </div>
                  {isOpen ? (
                    <ChevronUp className="w-4 h-4 text-slate-500 shrink-0" />
                  ) : (
                    <ChevronDown className="w-4 h-4 text-slate-500 shrink-0" />
                  )}
                </button>

                {isOpen && (
                  <div className="p-4 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3 bg-white">
                    {group.fields.map((f) => (
                      <div key={f.key}>
                        <label className="block text-[11px] font-semibold text-slate-600 mb-1 truncate" title={f.label}>
                          {f.label} {f.required && <span className="text-red-600">*</span>}
                        </label>
                        <input
                          type="text"
                          value={colMap[f.key] || ''}
                          onChange={(e) => handleColChange(f.key, e.target.value)}
                          placeholder={f.placeholder || 'Opsional'}
                          className="w-full h-9 rounded-lg border border-slate-300 px-2.5 text-xs font-mono font-bold uppercase text-slate-800 placeholder:font-sans placeholder:font-normal placeholder:normal-case focus:border-brand-blue focus:outline-none"
                        />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3.5 flex items-start justify-between gap-2.5 text-xs text-red-700">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={() => setModal({ open: true, status: 'error', title: 'Detail Error Upload CSV', message: error })}
              className="shrink-0 underline font-semibold hover:text-red-900 cursor-pointer"
            >
              Lihat Pop-up
            </button>
          </div>
        )}

        {result && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 space-y-3 text-xs text-emerald-900">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-bold text-sm text-emerald-800">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                <span>{result.detail}</span>
              </div>
              <button
                type="button"
                onClick={() =>
                  setModal({
                    open: true,
                    status: 'success',
                    title: 'Ringkasan Upload CSV',
                    message: result.detail,
                    data: result,
                  })
                }
                className="shrink-0 underline font-semibold text-emerald-800 hover:text-emerald-950 cursor-pointer"
              >
                Lihat Pop-up
              </button>
            </div>
            {renderSummaryStats(result)}
          </div>
        )}

        <div className="flex justify-end pt-2 border-t border-slate-100">
          <button
            type="submit"
            disabled={submitting}
            className="h-10 inline-flex items-center gap-2 rounded-lg bg-brand-blue hover:bg-[#005291] disabled:opacity-50 px-5 text-xs font-bold text-white shadow-xs transition cursor-pointer"
          >
            <UploadCloud className="w-4 h-4" />
            <span>{submitting ? 'Memproses CSV...' : submitLabel}</span>
          </button>
        </div>
      </form>
    </div>
  );
};

export const UploadTokoBaruTab: React.FC = () => (
  <GenericStoreCsvUploader
    title="Upload CSV — Toko Baru (Grand Opening)"
    subtitle="Menambahkan data master lokasi (store_location) dan profil KDTK baru (store_profile) sekaligus."
    endpoint="/master-toko/admin/upload-toko-baru/"
    bannerText="loc_id akan di-generate otomatis secara berurutan oleh backend dari data terakhir di database. Kolom opsional yang tidak dipetakan akan disimpan sebagai NULL."
    submitLabel="Upload & Generate Toko Baru"
    groups={[
      {
        title: '1. Kolom Wajib Identitas Toko',
        defaultOpen: true,
        fields: [
          { key: 'col_kdtk', label: 'KDTK', placeholder: 'Mis: A', required: true },
          { key: 'col_branch_id', label: 'Kode Cabang (branch_id)', placeholder: 'Mis: B', required: true },
          { key: 'col_store_name', label: 'Nama Toko', placeholder: 'Mis: C', required: true },
        ],
      },
      {
        title: '2. Wilayah Administratif & Koordinat (Opsional)',
        defaultOpen: true,
        fields: [
          { key: 'col_province', label: 'Provinsi' },
          { key: 'col_regency', label: 'Kota / Kabupaten' },
          { key: 'col_district', label: 'Kecamatan' },
          { key: 'col_village', label: 'Kelurahan / Desa' },
          { key: 'col_latitude', label: 'Latitude (atau Lat,Lon)' },
          { key: 'col_longitude', label: 'Longitude' },
        ],
      },
      {
        title: '3. Klasifikasi, Tanggal GO & Target SPDRAB (Opsional)',
        defaultOpen: false,
        fields: [
          { key: 'col_branch_name', label: 'Nama Cabang' },
          { key: 'col_dc', label: 'DC' },
          { key: 'col_store_format', label: 'Store Format' },
          { key: 'col_store_type', label: 'Store Type' },
          { key: 'col_class', label: 'Class' },
          { key: 'col_subclass', label: 'Subclass' },
          { key: 'col_domain', label: 'Domain' },
          { key: 'col_subdomain', label: 'Subdomain' },
          { key: 'col_socioclass', label: 'Socioclass' },
          { key: 'col_modis', label: 'Modis' },
          { key: 'col_cooler', label: 'Cooler' },
          { key: 'col_spdrab', label: 'SPDRAB Total' },
          { key: 'col_spdrab_dry', label: 'SPDRAB Dry' },
          { key: 'col_spdrab_coffee', label: 'SPDRAB Coffee' },
          { key: 'col_spdrab_noncoffee', label: 'SPDRAB Non-Coffee' },
          { key: 'col_tglbuka', label: 'Tanggal Buka (GO)' },
          { key: 'col_tglpkm', label: 'Tanggal PKM' },
          { key: 'col_tokobaru', label: 'Tanggal Toko Baru' },
        ],
      },
      {
        title: '4. Dimensi Fisik & Utilitas Bangunan (Opsional)',
        defaultOpen: false,
        fields: [
          { key: 'col_bentuk_bangunan', label: 'Bentuk Bangunan' },
          { key: 'col_area_digunakan', label: 'Area Digunakan' },
          { key: 'col_daya_listrik_watt', label: 'Daya Listrik (Watt)' },
          { key: 'col_jumlah_lantai', label: 'Jumlah Lantai' },
          { key: 'col_lebar_tanah_m', label: 'Lebar Tanah (m)' },
          { key: 'col_panjang_tanah_m', label: 'Panjang Tanah (m)' },
          { key: 'col_luas_tanah_m2', label: 'Luas Tanah (m2)' },
          { key: 'col_lebar_bangunan_m', label: 'Lebar Bangunan (m)' },
          { key: 'col_panjang_bangunan_m', label: 'Panjang Bangunan (m)' },
          { key: 'col_luas_bangunan_m2', label: 'Luas Bangunan (m2)' },
          { key: 'col_lebar_sales_area_m', label: 'Lebar Sales Area (m)' },
          { key: 'col_panjang_sales_area_m', label: 'Panjang Sales Area (m)' },
          { key: 'col_luas_sales_area_m2', label: 'Luas Sales Area (m2)' },
          { key: 'col_luas_gudang_m2', label: 'Luas Gudang (m2)' },
          { key: 'col_luas_parkir_m2', label: 'Luas Parkir (m2)' },
        ],
      },
    ]}
  />
);

export const UploadTokoTutupTab: React.FC = () => (
  <GenericStoreCsvUploader
    title="Upload CSV — Toko Tutup Permanen"
    subtitle="Menonaktifkan lokasi toko secara permanen berdasarkan daftar KDTK."
    endpoint="/master-toko/admin/upload-toko-tutup/"
    bannerText="Sistem akan mencari KDTK di store_profile, mengambil loc_id terkait, dan mengubah kolom status pada store_location menjadi 'INACTIVE'."
    submitLabel="Proses Toko Tutup (Set INACTIVE)"
    groups={[
      {
        title: 'Pemetaan Kolom CSV Toko Tutup',
        defaultOpen: true,
        fields: [
          { key: 'col_kdtk', label: 'KDTK', placeholder: 'Mis: A', required: true },
          { key: 'col_tgltutup', label: 'Tanggal Tutup (Opsional)' },
          { key: 'col_tokotutup', label: 'Bulan/Tgl Toko Tutup (Opsional)' },
        ],
      },
    ]}
  />
);

export const UploadMutasiTokoTab: React.FC = () => (
  <GenericStoreCsvUploader
    title="Upload CSV — Mutasi / Pergantian KDTK"
    subtitle="Memindahkan profil aktif dari KDTK lama (kdtk_old) ke KDTK baru (kdtk_new) pada loc_id yang sama."
    endpoint="/master-toko/admin/upload-mutasi-toko/"
    bannerText="kdtk_old akan diset is_current = False, sedangkan kdtk_new akan diset is_current = True pada loc_id yang sama. Jika ada atribut pada kdtk_new yang kosong/NULL di CSV, otomatis mewarisi nilai milik kdtk_old."
    submitLabel="Proses Mutasi KDTK"
    groups={[
      {
        title: '1. Kolom Wajib Mutasi KDTK',
        defaultOpen: true,
        fields: [
          { key: 'col_kdtk_old', label: 'KDTK Lama (kdtk_old)', placeholder: 'Mis: A', required: true },
          { key: 'col_kdtk_new', label: 'KDTK Baru (kdtk_new)', placeholder: 'Mis: B', required: true },
        ],
      },
      {
        title: '2. Atribut Baru (Opsional — Kosong = Warisi dari KDTK Lama)',
        defaultOpen: false,
        fields: [
          { key: 'col_store_name', label: 'Nama Toko Baru' },
          { key: 'col_branch_name', label: 'Nama Cabang' },
          { key: 'col_dc', label: 'DC' },
          { key: 'col_store_format', label: 'Store Format' },
          { key: 'col_store_type', label: 'Store Type' },
          { key: 'col_class', label: 'Class' },
          { key: 'col_subclass', label: 'Subclass' },
          { key: 'col_domain', label: 'Domain' },
          { key: 'col_subdomain', label: 'Subdomain' },
          { key: 'col_socioclass', label: 'Socioclass' },
          { key: 'col_modis', label: 'Modis' },
          { key: 'col_cooler', label: 'Cooler' },
          { key: 'col_spdrab', label: 'SPDRAB Total' },
          { key: 'col_spdrab_dry', label: 'SPDRAB Dry' },
          { key: 'col_spdrab_coffee', label: 'SPDRAB Coffee' },
          { key: 'col_spdrab_noncoffee', label: 'SPDRAB Non-Coffee' },
          { key: 'col_tglbuka', label: 'Tanggal Buka' },
          { key: 'col_tglpkm', label: 'Tanggal PKM' },
          { key: 'col_mutasiin', label: 'Tanggal Mutasi In' },
          { key: 'col_mutasiout', label: 'Tanggal Mutasi Out (kdtk_old)' },
        ],
      },
      {
        title: '3. Dimensi Fisik Baru (Opsional — Kosong = Warisi dari KDTK Lama)',
        defaultOpen: false,
        fields: [
          { key: 'col_bentuk_bangunan', label: 'Bentuk Bangunan' },
          { key: 'col_area_digunakan', label: 'Area Digunakan' },
          { key: 'col_daya_listrik_watt', label: 'Daya Listrik (Watt)' },
          { key: 'col_jumlah_lantai', label: 'Jumlah Lantai' },
          { key: 'col_lebar_tanah_m', label: 'Lebar Tanah (m)' },
          { key: 'col_panjang_tanah_m', label: 'Panjang Tanah (m)' },
          { key: 'col_luas_tanah_m2', label: 'Luas Tanah (m2)' },
          { key: 'col_lebar_bangunan_m', label: 'Lebar Bangunan (m)' },
          { key: 'col_panjang_bangunan_m', label: 'Panjang Bangunan (m)' },
          { key: 'col_luas_bangunan_m2', label: 'Luas Bangunan (m2)' },
          { key: 'col_lebar_sales_area_m', label: 'Lebar Sales Area (m)' },
          { key: 'col_panjang_sales_area_m', label: 'Panjang Sales Area (m)' },
          { key: 'col_luas_sales_area_m2', label: 'Luas Sales Area (m2)' },
          { key: 'col_luas_gudang_m2', label: 'Luas Gudang (m2)' },
          { key: 'col_luas_parkir_m2', label: 'Luas Parkir (m2)' },
        ],
      },
    ]}
  />
);
