import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, FileSpreadsheet, Info, Upload } from 'lucide-react';
import apiClient from '../../../api/client';
import type { CsvUploadStats } from '../../../types/adminMasterToko';

export const UploadSpdCsvTab: React.FC = () => {
  const [latestPeriode, setLatestPeriode] = useState<string | null>(null);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [periode, setPeriode] = useState<string>('');

  const [colKdtk, setColKdtk] = useState<string>('E');
  const [colSpd, setColSpd] = useState<string>('T');
  const [colStd, setColStd] = useState<string>('V');
  const [colApc, setColApc] = useState<string>('S');
  const [colSpdDry, setColSpdDry] = useState<string>('');
  const [colSpdCoffee, setColSpdCoffee] = useState<string>('');
  const [colSpdNoncoffee, setColSpdNoncoffee] = useState<string>('');
  const [colGm, setColGm] = useState<string>('');

  const [submitting, setSubmitting] = useState<boolean>(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [lastStats, setLastStats] = useState<CsvUploadStats | null>(null);

  const fetchLatestInfo = async () => {
    try {
      const { data } = await apiClient.get<{ latest_periode_display: string | null }>(
        '/admin/master-toko/upload-spd/'
      );
      setLatestPeriode(data.latest_periode_display);
    } catch {
      // Abaikan jika gagal mengambil info periode terakhir
    }
  };

  useEffect(() => {
    fetchLatestInfo();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvFile) {
      setFeedback({ type: 'error', message: 'Silakan pilih file .csv terlebih dahulu.' });
      return;
    }

    setFeedback(null);
    setLastStats(null);
    setSubmitting(true);

    try {
      const formData = new FormData();
      formData.append('csv_file', csvFile);
      formData.append('periode', periode);
      formData.append('col_kdtk', colKdtk);
      formData.append('col_spd', colSpd);
      formData.append('col_spd_dry', colSpdDry);
      formData.append('col_spd_coffee', colSpdCoffee);
      formData.append('col_spd_noncoffee', colSpdNoncoffee);
      formData.append('col_std', colStd);
      formData.append('col_apc', colApc);
      formData.append('col_gm', colGm);

      const { data } = await apiClient.post<{ detail: string; stats: CsvUploadStats }>(
        '/admin/master-toko/upload-spd/',
        formData,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
        }
      );

      setFeedback({ type: 'success', message: data.detail });
      setLastStats(data.stats);
      await fetchLatestInfo();
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: { detail?: string; non_field_errors?: string[] } } })
        ?.response?.data;
      const msg =
        errData?.detail ||
        errData?.non_field_errors?.[0] ||
        'Gagal memproses file CSV SPD. Pastikan mapping kolom dan format file sesuai.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl space-y-5">
      <div className="p-4 rounded-xl bg-sky-50 border border-sky-200 flex items-start gap-3 text-xs text-sky-900">
        <Info className="w-4 h-4 text-brand-blue shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-bold">Mendukung Upload Penuh maupun Parsial (COALESCE Upsert)</p>
          <p className="text-sky-800">
            Kolom <strong>KDTK</strong> wajib diisi, sedangkan seluruh kolom metrik bersifat{' '}
            <strong>opsional</strong> (minimal 1 metrik dipilih). Kosongkan huruf kolom metrik yang tidak ada di CSV — nilai lama di database tidak akan tertimpa menjadi NULL.
            {latestPeriode && (
              <>
                {' '}
                Periode terakhir tersimpan: <strong className="font-mono">{latestPeriode}</strong>.
              </>
            )}
          </p>
        </div>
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
            <AlertCircle className="w-4 h-4 shrink-0 text-brand-red mt-0.5" />
          )}
          <div className="space-y-1">
            <p>{feedback.message}</p>
            {lastStats && (
              <p className="text-[11px] text-emerald-700">
                Periode: <strong>{lastStats.periode}</strong> • Baris diproses:{' '}
                <strong>{lastStats.processed_rows.toLocaleString('en-US')}</strong> • Duplikat dibersihkan:{' '}
                <strong>{lastStats.duplicates_removed.toLocaleString('en-US')}</strong>
              </p>
            )}
          </div>
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs space-y-5"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block font-bold uppercase tracking-wider text-slate-600 mb-1.5">
              Periode Bulan (YYYY-MM) *
            </label>
            <input
              type="month"
              required
              value={periode}
              onChange={(e) => setPeriode(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
            />
          </div>

          <div>
            <label className="block font-bold uppercase tracking-wider text-slate-600 mb-1.5">
              File CSV SPD (.csv) *
            </label>
            <input
              type="file"
              accept=".csv,text/csv"
              required
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
              className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-bold file:bg-brand-blue/10 file:text-brand-blue hover:file:bg-brand-blue/20"
            />
          </div>
        </div>

        <div className="border-t border-slate-100 pt-4">
          <h4 className="text-xs font-extrabold uppercase tracking-wider text-slate-800 mb-3 flex items-center gap-2">
            <FileSpreadsheet className="w-4 h-4 text-brand-blue" /> Mapping Kolom CSV (Huruf Kolom Excel atau Index 0-Based)
          </h4>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div>
              <label className="block font-bold text-slate-700 mb-1">Kolom KDTK *</label>
              <input
                type="text"
                required
                placeholder="Contoh: E"
                value={colKdtk}
                onChange={(e) => setColKdtk(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom SPD Total</label>
              <input
                type="text"
                placeholder="Opsional (mis. T)"
                value={colSpd}
                onChange={(e) => setColSpd(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom STD</label>
              <input
                type="text"
                placeholder="Opsional (mis. V)"
                value={colStd}
                onChange={(e) => setColStd(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom APC</label>
              <input
                type="text"
                placeholder="Opsional (mis. S)"
                value={colApc}
                onChange={(e) => setColApc(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom SPD Dry</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colSpdDry}
                onChange={(e) => setColSpdDry(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom SPD Coffee</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colSpdCoffee}
                onChange={(e) => setColSpdCoffee(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom SPD Non-Coffee</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colSpdNoncoffee}
                onChange={(e) => setColSpdNoncoffee(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom GM</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colGm}
                onChange={(e) => setColGm(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-brand-blue/30"
              />
            </div>
          </div>
        </div>

        <div className="pt-3 border-t border-slate-100 flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="px-6 py-2.5 rounded-lg bg-brand-blue hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider inline-flex items-center gap-2 shadow-xs transition cursor-pointer"
          >
            <Upload className="w-4 h-4" />
            {submitting ? 'Mengunggah & Memproses...' : 'Upload & Upsert CSV SPD'}
          </button>
        </div>
      </form>
    </div>
  );
};
