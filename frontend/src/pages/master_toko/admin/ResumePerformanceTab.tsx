import { MultiSelectDropdown } from '../../../components/common/MultiSelectDropdown';
import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Edit3, PlusCircle, RefreshCw, RotateCcw, Trash2, X } from 'lucide-react';
import apiClient from '../../../api/client';
import type { ResumePerformanceItem } from '../../../types/adminMasterToko';

export const ResumePerformanceTab: React.FC = () => {
  const [items, setItems] = useState<ResumePerformanceItem[]>([]);

  // State Controller Filter Superadmin (dipindahkan dari /dashboard/resume)
  const [ctrlData, setCtrlData] = useState<any>(null);
  const [ctrlBulanGo, setCtrlBulanGo] = useState<string[]>([]);
  const [ctrlPeriodeSpd, setCtrlPeriodeSpd] = useState<string>('');
  const [ctrlPeriodePnl, setCtrlPeriodePnl] = useState<string>('');
  const [ctrlSaving, setCtrlSaving] = useState<boolean>(false);
  const [ctrlMsg, setCtrlMsg] = useState<string | null>(null);
  const [ctrlPopup, setCtrlPopup] = useState<{ open: boolean; type: 'success' | 'error'; message: string } | null>(null);

  const [ctrlError, setCtrlError] = useState<string | null>(null);

  const loadControllerOptions = async () => {
    setCtrlError(null);
    try {
      const res = await apiClient.get('/dashboard/resume/');
      const ns = res.data?.new_store || res.data || {};
      setCtrlData(ns);
      const af = ns?.active_filters || res.data?.active_filters || {};
      setCtrlBulanGo(Array.isArray(af.bulan_go) ? af.bulan_go : []);
      const spdOpts = ns?.merged_spd_options?.length ? ns.merged_spd_options : (ns?.spd_periode_options || []);
      const firstSpd = spdOpts.length > 0 ? (typeof spdOpts[0] === 'string' ? spdOpts[0] : spdOpts[0].value) : '';
      const pnlOpts = ns?.pnl_periode_options || [];
      const firstPnl = pnlOpts.length > 0 ? (typeof pnlOpts[0] === 'string' ? pnlOpts[0] : pnlOpts[0].value) : '';
      setCtrlPeriodeSpd(af.periode_spd || firstSpd);
      setCtrlPeriodePnl(af.periode_pnl || firstPnl);
    } catch (err: any) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || err?.message || 'Gagal memuat opsi controller';
      setCtrlError(status ? `HTTP ${status}: ${detail}` : String(detail));
      setCtrlData((prev: any) => prev || {
        bulan_go_options: [],
        spd_periode_options: [],
        pnl_periode_options: [],
      });
    }
  };

  useEffect(() => {
    loadControllerOptions();
  }, []);

  const handleSaveController = async (clearFilters = false) => {
    setCtrlSaving(true);
    setCtrlMsg(null);
    try {
      let res;
      if (clearFilters) {
        res = await apiClient.get('/dashboard/resume/?reset_filters=1');
      } else {
        const params = new URLSearchParams();
        ctrlBulanGo.forEach((b) => params.append('bulan_go', b));
        if (ctrlPeriodeSpd) params.set('periode_spd', ctrlPeriodeSpd);
        if (ctrlPeriodePnl) params.set('periode_pnl', ctrlPeriodePnl);
        const q = params.toString();
        res = await apiClient.get(q ? `/dashboard/resume/?${q}` : '/dashboard/resume/');
      }
      const ns = res.data?.new_store || res.data || {};
      const af = ns?.active_filters || res.data?.active_filters || (
        clearFilters
          ? { bulan_go: [], periode_spd: null, periode_pnl: null }
          : {
              bulan_go: ctrlBulanGo,
              periode_spd: ctrlPeriodeSpd || null,
              periode_pnl: ctrlPeriodePnl || null,
            }
      );
      setCtrlData({
        ...ns,
        active_filters: af,
      });
      setCtrlBulanGo(Array.isArray(af.bulan_go) ? af.bulan_go : []);
      setCtrlPeriodeSpd(af.periode_spd || '');
      setCtrlPeriodePnl(af.periode_pnl || '');

      const msg = clearFilters
        ? 'Controller direset ke default.'
        : 'Controller berhasil diterapkan ke seluruh role.';
      setCtrlMsg(msg);
      setCtrlPopup({ open: true, type: 'success', message: msg });
    } catch {
      const errMsg = 'Gagal menyimpan Controller Filter.';
      setCtrlMsg(errMsg);
      setCtrlPopup({ open: true, type: 'error', message: errMsg });
    } finally {
      setCtrlSaving(false);
    }
  };

  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);

  const [periode, setPeriode] = useState<string>('');
  const [perf, setPerf] = useState<string>('');
  const [editingPeriode, setEditingPeriode] = useState<string | null>(null);

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const fetchItems = async () => {
    setLoading(true);
    try {
      const { data } = await apiClient.get<{ count: number; results: ResumePerformanceItem[] }>(
        '/admin/master-toko/resume/'
      );
      setItems(data.results || []);
    } catch {
      setFeedback({ type: 'error', message: 'Gagal memuat daftar Resume Performance.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchItems();
  }, []);

  const resetForm = () => {
    setPeriode('');
    setPerf('');
    setEditingPeriode(null);
  };

  const handleEditClick = (item: ResumePerformanceItem) => {
    setFeedback(null);
    setEditingPeriode(item.periode_display);
    setPeriode(item.periode_display);
    setPerf(String(item.perf));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    setSubmitting(true);
    try {
      const { data } = await apiClient.post('/admin/master-toko/resume/', {
        periode,
        perf: parseFloat(perf),
      });
      setFeedback({ type: 'success', message: data.detail || 'Data berhasil disimpan.' });
      resetForm();
      await fetchItems();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Gagal menyimpan data Resume Performance. Periksa kembali format periode & persentase.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (item: ResumePerformanceItem) => {
    if (!window.confirm(`Hapus data Resume Performance periode ${item.periode_display}?`)) {
      return;
    }
    setFeedback(null);
    try {
      const { data } = await apiClient.delete(`/admin/master-toko/resume/${item.id}/`);
      setFeedback({ type: 'success', message: data.detail || 'Data berhasil dihapus.' });
      if (editingPeriode === item.periode_display) {
        resetForm();
      }
      await fetchItems();
    } catch {
      setFeedback({ type: 'error', message: 'Gagal menghapus data periode.' });
    }
  };

  return (
    <div className="space-y-5">
      {ctrlPopup?.open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-[1px] p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white border border-slate-200 shadow-xl p-5 text-center space-y-4">
            <div
              className={`mx-auto w-12 h-12 rounded-full flex items-center justify-center ${
                ctrlPopup.type === 'success' ? 'bg-emerald-50 text-emerald-600' : 'bg-red-50 text-brand-red'
              }`}
            >
              {ctrlPopup.type === 'success' ? (
                <CheckCircle2 className="w-6 h-6" />
              ) : (
                <AlertCircle className="w-6 h-6" />
              )}
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                {ctrlPopup.type === 'success' ? 'Berhasil' : 'Gagal'}
              </h3>
              <p className="text-xs text-slate-600 mt-1">{ctrlPopup.message}</p>
            </div>
            <button
              type="button"
              onClick={() => setCtrlPopup(null)}
              className="w-full h-9 rounded-lg bg-brand-blue hover:bg-[#005291] text-white text-xs font-semibold cursor-pointer"
            >
              OK
            </button>
          </div>
        </div>
      )}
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

      <div className="w-full space-y-6">
        {/* Form Tambah / Update */}
              

            {/* 2. Controller Filter Superadmin */}
      <div className="w-full bg-white rounded-xl border border-blue-200 shadow-sm p-5">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 pb-3 mb-4 border-b border-slate-100">
          <div>
            <h2 className="text-sm font-bold text-slate-900">
              Controller Filter Superadmin
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Pengaturan Bulan GO, Periode SPD, dan Periode PNL di sini akan diterapkan otomatis pada Dashboard Resume seluruh role.
            </p>
          </div>
          {ctrlMsg && (
            <span className="text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-full">
              {ctrlMsg}
            </span>
          )}
        </div>

        {ctrlError && (
          <div className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Opsi controller belum dimuat dari server ({ctrlError}).
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          <div className="flex flex-col">
            <MultiSelectDropdown
              label="Bulan GO"
              options={(ctrlData?.bulan_go_options || []).map((b: string) => ({ value: b, label: b }))}
              selectedValues={ctrlBulanGo}
              onChange={setCtrlBulanGo}
              placeholder="6 Bulan"
              allLabel="6 Bulan"
              isAllSelected={ctrlBulanGo.length === 0}
              onSelectAll={() => setCtrlBulanGo([])}
            />
          </div>

          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Periode SPD
            </label>
            <select
              value={ctrlPeriodeSpd}
              onChange={(e) => setCtrlPeriodeSpd(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
            >
              {(ctrlData?.merged_spd_options?.length ? ctrlData.merged_spd_options : (ctrlData?.spd_periode_options || [])).map((opt: any) => {
                const val = typeof opt === 'string' ? opt : opt.value;
                const label = typeof opt === 'string' ? opt : opt.label;
                return (
                  <option key={val} value={val}>{label}</option>
                );
              })}
            </select>
          </div>

          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Periode PNL
            </label>
            <select
              value={ctrlPeriodePnl}
              onChange={(e) => setCtrlPeriodePnl(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
            >
              {(ctrlData?.pnl_periode_options || []).map((opt: any) => {
                const val = typeof opt === 'string' ? opt : opt.value;
                const label = typeof opt === 'string' ? opt : opt.label;
                return (
                  <option key={val} value={val}>{label}</option>
                );
              })}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap justify-end items-center gap-2 mt-4">
          <button
            type="button"
            onClick={() => loadControllerOptions()}
            disabled={ctrlSaving}
            title="Refresh Opsi"
            aria-label="Refresh Opsi"
            className="h-9 w-9 inline-flex items-center justify-center rounded-lg border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100 cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => handleSaveController(true)}
            disabled={ctrlSaving}
            title="Reset Default"
            aria-label="Reset Default"
            className="h-9 w-9 inline-flex items-center justify-center rounded-lg border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 cursor-pointer disabled:opacity-50"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => handleSaveController(false)}
            disabled={ctrlSaving}
            className="h-9 px-5 rounded-lg bg-brand-blue text-xs font-semibold text-white hover:bg-[#005291] cursor-pointer disabled:opacity-50"
          >
            {ctrlSaving ? 'Publishing...' : 'Publish'}
          </button>
        </div>

        {/* Filter Aktif (3 row) */}
        <div className="mt-4 pt-3 border-t border-slate-100 space-y-1.5 text-xs">
          <div className="font-bold text-slate-700 mb-1">Filter Aktif:</div>
          <div className="flex items-start gap-2">
            <span className="w-28 shrink-0 text-slate-500 font-medium">Bulan GO</span>
            <span className="text-slate-800 font-semibold">
              {ctrlData?.active_filters?.bulan_go?.length
                ? ctrlData.active_filters.bulan_go.join(', ')
                : '6 Bulan'}
            </span>
          </div>
          <div className="flex items-start gap-2">
            <span className="w-28 shrink-0 text-slate-500 font-medium">Periode SPD</span>
            <span className="text-slate-800 font-semibold">
              {ctrlData?.active_filters?.periode_spd || 'Default (Terbaru)'}
            </span>
          </div>
          <div className="flex items-start gap-2">
            <span className="w-28 shrink-0 text-slate-500 font-medium">Periode PNL</span>
            <span className="text-slate-800 font-semibold">
              {ctrlData?.active_filters?.periode_pnl || 'Default (Terbaru)'}
            </span>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs h-fit">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-blue">
              {editingPeriode ? `Edit Periode ${editingPeriode}` : 'Input / Update Periode'}
            </h3>
            {editingPeriode && (
              <button
                type="button"
                onClick={resetForm}
                className="text-xs text-slate-500 hover:text-slate-700 inline-flex items-center gap-1 cursor-pointer"
              >
                <X className="w-3.5 h-3.5" /> Batal
              </button>
            )}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                Periode Bulan
              </label>
              <input
                type="month"
                required
                value={periode}
                onChange={(e) => setPeriode(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30 focus:border-brand-blue"
              />
              <p className="text-[11px] text-slate-400 mt-1">
                Otomatis disimpan sebagai tanggal 1 (YYYY-MM-01) pada SQLite.
              </p>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1.5">
                Performance (%)
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="999.99"
                required
                placeholder="Contoh: 48.50"
                value={perf}
                onChange={(e) => setPerf(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-blue/30 focus:border-brand-blue"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-lg bg-brand-blue hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider inline-flex items-center justify-center gap-2 transition cursor-pointer shadow-xs"
            >
              <PlusCircle className="w-4 h-4" />
              {submitting ? 'Menyimpan...' : editingPeriode ? 'Simpan Perubahan' : 'Simpan / Upsert Periode'}
            </button>
          </form>
        </div>

        {/* Tabel Riwayat Tersimpan */}
        <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
            <div>
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-slate-800">
                Riwayat Resume Performance ({items.length} Periode)
              </h3>
              <p className="text-[11px] text-slate-500">
                Sumber data grafik &amp; tabel pivot pada Dashboard — Resume
              </p>
            </div>
            <button
              type="button"
              onClick={fetchItems}
              className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-brand-blue transition cursor-pointer"
              title="Muat ulang data"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>

          <div className="overflow-x-auto max-h-120 overflow-y-auto">
            <table className="w-full text-left border-collapse">
              <thead className="sticky top-0 bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="py-3 px-4">Periode</th>
                  <th className="py-3 px-4">Performance</th>
                  <th className="py-3 px-4">Diperbarui Oleh</th>
                  <th className="py-3 px-4 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {loading ? (
                  <tr>
                    <td colSpan={4} className="py-8 text-center text-slate-400">
                      Memuat data periode...
                    </td>
                  </tr>
                ) : items.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="py-8 text-center text-slate-400">
                      Belum ada data Resume Performance tersimpan.
                    </td>
                  </tr>
                ) : (
                  items.map((item) => (
                    <tr
                      key={item.id}
                      className={`hover:bg-sky-50/40 transition ${
                        editingPeriode === item.periode_display ? 'bg-sky-50/70' : ''
                      }`}
                    >
                      <td className="py-2.5 px-4 font-mono font-bold text-slate-800">
                        {item.periode_display}
                      </td>
                      <td className="py-2.5 px-4 font-bold text-brand-blue">{item.perf}%</td>
                      <td className="py-2.5 px-4 text-slate-500">
                        {item.updated_by_name
                          ? `${item.updated_by_name} (${item.updated_by_id})`
                          : item.updated_by_id || '-'}
                      </td>
                      <td className="py-2.5 px-4 text-right space-x-1.5">
                        <button
                          type="button"
                          onClick={() => handleEditClick(item)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold transition cursor-pointer"
                        >
                          <Edit3 className="w-3 h-3" /> Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(item)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-red-50 hover:bg-red-100 text-brand-red font-semibold transition cursor-pointer"
                        >
                          <Trash2 className="w-3 h-3" /> Hapus
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
