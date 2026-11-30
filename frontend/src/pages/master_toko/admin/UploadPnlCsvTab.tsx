import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, FileSpreadsheet, Info, Upload } from 'lucide-react';
import apiClient from '../../../api/client';
import type { CsvUploadStats } from '../../../types/adminMasterToko';

export const UploadPnlCsvTab: React.FC = () => {
  const [latestPeriode, setLatestPeriode] = useState<string | null>(null);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [periode, setPeriode] = useState<string>('');

  const [colKdtk, setColKdtk] = useState<string>('E');
  const [colPnl, setColPnl] = useState<string>('');
  const [colEbit, setColEbit] = useState<string>('');
  const [colEbitda, setColEbitda] = useState<string>('');

  const [submitting, setSubmitting] = useState<boolean>(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [lastStats, setLastStats] = useState<CsvUploadStats | null>(null);

  const fetchLatestInfo = async () => {
    try {
      const { data } = await apiClient.get<{ latest_periode_display: string | null }>(
        '/admin/master-toko/upload-pnl/'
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
      setFeedback({ type: 'error', message: 'Silakan pilih file .csv P&L terlebih dahulu.' });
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
      formData.append('col_pnl', colPnl);
      formData.append('col_ebit', colEbit);
      formData.append('col_ebitda', colEbitda);

      const { data } = await apiClient.post<{ detail: string; stats: CsvUploadStats }>(
        '/admin/master-toko/upload-pnl/',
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
        'Gagal memproses file CSV P&L. Pastikan mapping kolom dan format file sesuai.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl space-y-5">
      <div className="p-4 rounded-xl bg-sky-50 border border-sky-200 flex items-start gap-3 text-xs text-sky-900">
        <Info className="w-4 h-4 text-[#0066B3] shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-bold">Bulk Upsert fact_pnl (Penuh maupun Parsial via COALESCE)</p>
          <p className="text-sky-800">
            Kolom <strong>KDTK</strong> wajib diisi, sedangkan <strong>Net P&amp;L (pnl)</strong>,{' '}
            <strong>EBIT</strong>, dan <strong>EBITDA</strong> bersifat opsional (minimal 1 kolom metrik dipilih). Upload susulan hanya untuk EBIT/EBITDA tidak akan menimpa Net P&amp;L yang sudah ada.
            {latestPeriode && (
              <>
                {' '}
                Periode P&amp;L terakhir tersimpan: <strong className="font-mono">{latestPeriode}</strong>.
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
            <AlertCircle className="w-4 h-4 shrink-0 text-[#E31E24] mt-0.5" />
          )}
          <div className="space-y-1">
            <p>{feedback.message}</p>
            {lastStats && (
              <p className="text-[11px] text-emerald-700">
                Periode: <strong>{lastStats.periode}</strong> • Baris diproses:{' '}
                <strong>{lastStats.processed_rows.toLocaleString('id-ID')}</strong> • Duplikat dibersihkan:{' '}
                <strong>{lastStats.duplicates_removed.toLocaleString('id-ID')}</strong>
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
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
            />
          </div>

          <div>
            <label className="block font-bold uppercase tracking-wider text-slate-600 mb-1.5">
              File CSV P&amp;L (.csv) *
            </label>
            <input
              type="file"
              accept=".csv,text/csv"
              required
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
              className="w-full px-3 py-1.5 text-xs border border-slate-300 rounded-lg file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-bold file:bg-[#0066B3]/10 file:text-[#0066B3] hover:file:bg-[#0066B3]/20"
            />
          </div>
        </div>

        <div className="border-t border-slate-100 pt-4">
          <h4 className="text-xs font-extrabold uppercase tracking-wider text-slate-800 mb-3 flex items-center gap-2">
            <FileSpreadsheet className="w-4 h-4 text-[#0066B3]" /> Mapping Kolom CSV P&amp;L (Huruf Kolom Excel atau Index 0-Based)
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
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom Net P&amp;L (pnl)</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colPnl}
                onChange={(e) => setColPnl(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom EBIT</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colEbit}
                onChange={(e) => setColEbit(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
              />
            </div>

            <div>
              <label className="block font-bold text-slate-600 mb-1">Kolom EBITDA</label>
              <input
                type="text"
                placeholder="Opsional"
                value={colEbitda}
                onChange={(e) => setColEbitda(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg uppercase font-mono focus:outline-none focus:ring-2 focus:ring-[#0066B3]/30"
              />
            </div>
          </div>
        </div>

        <div className="pt-3 border-t border-slate-100 flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="px-6 py-2.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider inline-flex items-center gap-2 shadow-xs transition cursor-pointer"
          >
            <Upload className="w-4 h-4" />
            {submitting ? 'Mengunggah & Memproses...' : 'Upload & Upsert CSV P&L'}
          </button>
        </div>
      </form>
    </div>
  );
};
