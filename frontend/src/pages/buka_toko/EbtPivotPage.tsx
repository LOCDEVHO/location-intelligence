import React, { useEffect, useState } from 'react';
import {
  Filter,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Table2,
} from 'lucide-react';
import apiClient from '../../api/client';

interface EstGoOption {
  value: string;
  label: string;
}

interface PivotRow {
  no: number;
  label: string;
  row_type: 'budget' | 'actual' | 'variance' | 'ytd' | 'ytd_variance' | 'stage' | 'subtotal_total' | 'subtotal';
  freeze: boolean;
  cab: Record<string, number>;
  locam: Record<string, number>;
  rlm: Record<string, number>;
  total: number;
}

interface EbtPivotResponse {
  meta: {
    role: string;
    selected_est_go: string;
    selected_est_go_label: string;
    visible_column_groups: {
      cab: boolean;
      locam: boolean;
      rlm: boolean;
    };
    visible_filters: {
      sm: boolean;
      rlm: boolean;
      locam: boolean;
      cab: boolean;
    };
    locked_cab: string | null;
  };
  filters: {
    selected: {
      sm: string;
      rlm: string;
      locam: string;
      cab: string;
      est_go: string;
    };
    options: {
      sm: string[];
      rlm: string[];
      locam: string[];
      cab: string[];
      est_go: EstGoOption[];
    };
  };
  columns: {
    cab: string[];
    locam: string[];
    rlm: string[];
  };
  rows: PivotRow[];
}

// Header tinggi total = 26px + 28px = 54px. Freeze hanya baris 1 s/d 5 (tinggi masing-masing 32px)
const FROZEN_TOP_OFFSETS: Record<number, string> = {
  1: 'top-[54px]',
  2: 'top-[86px]',
  3: 'top-[118px]',
  4: 'top-[150px]',
  5: 'top-[182px]',
};

export const EbtPivotPage: React.FC = () => {
  const [data, setData] = useState<EbtPivotResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string>('');

  const [draftSm, setDraftSm] = useState<string>('');
  const [draftRlm, setDraftRlm] = useState<string>('');
  const [draftLocam, setDraftLocam] = useState<string>('');
  const [draftCab, setDraftCab] = useState<string>('');
  const [draftEstGo, setDraftEstGo] = useState<string>('');

  const fetchPivot = async (params?: {
    sm?: string;
    rlm?: string;
    locam?: string;
    cab?: string;
    est_go?: string;
  }) => {
    setLoading(true);
    setError('');
    try {
      const query: Record<string, string> = {};
      if (params?.sm) query.sm = params.sm;
      if (params?.rlm) query.rlm = params.rlm;
      if (params?.locam) query.locam = params.locam;
      if (params?.cab) query.cab = params.cab;
      if (params?.est_go) query.est_go = params.est_go;

      const resp = await apiClient.get<EbtPivotResponse>('/buka-toko/ebt-pivot/', {
        params: query,
      });
      const payload = resp.data;
      setData(payload);
      setDraftSm(payload.filters.selected.sm || '');
      setDraftRlm(payload.filters.selected.rlm || '');
      setDraftLocam(payload.filters.selected.locam || '');
      setDraftCab(payload.filters.selected.cab || '');
      setDraftEstGo(payload.filters.selected.est_go || '');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Gagal memuat data Pivot EBT.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPivot();
  }, []);

  const handleSmChange = (val: string) => {
    setDraftSm(val);
    setDraftRlm('');
    setDraftLocam('');
    setDraftCab('');
    fetchPivot({ sm: val, est_go: draftEstGo });
  };

  const handleRlmChange = (val: string) => {
    setDraftRlm(val);
    setDraftLocam('');
    setDraftCab('');
    fetchPivot({ sm: draftSm, rlm: val, est_go: draftEstGo });
  };

  const handleLocamChange = (val: string) => {
    setDraftLocam(val);
    setDraftCab('');
    fetchPivot({ sm: draftSm, rlm: draftRlm, locam: val, est_go: draftEstGo });
  };

  const handleApplyFilter = (e: React.FormEvent) => {
    e.preventDefault();
    fetchPivot({
      sm: draftSm,
      rlm: draftRlm,
      locam: draftLocam,
      cab: draftCab,
      est_go: draftEstGo,
    });
  };

  const handleResetFilter = () => {
    setDraftSm('');
    setDraftRlm('');
    setDraftLocam('');
    setDraftCab('');
    fetchPivot({ est_go: draftEstGo });
  };

  const formatNum = (val: number | undefined, isVariance = false) => {
    const n = Number(val ?? 0);
    if (isVariance && n > 0) return `+${n.toLocaleString('id-ID')}`;
    return n.toLocaleString('id-ID');
  };

  // Warna solid penuh (tanpa opacity /alpha) agar baris di bawahnya tidak tembus saat scroll
  const getRowStyle = (row: PivotRow) => {
    if (row.row_type === 'variance' || row.row_type === 'ytd_variance') {
      return {
        cellBg: 'bg-sky-50 font-bold text-slate-900',
        stickyBg: 'bg-sky-50 font-bold text-slate-900',
        totalBg: 'bg-sky-100 font-extrabold',
      };
    }
    if (row.row_type === 'budget') {
      return {
        cellBg: 'bg-slate-100 font-semibold text-slate-800',
        stickyBg: 'bg-slate-100 font-semibold text-slate-800',
        totalBg: 'bg-slate-200 font-bold text-slate-900',
      };
    }
    if (row.row_type === 'actual') {
      return {
        cellBg: 'bg-amber-50 font-semibold text-slate-900',
        stickyBg: 'bg-amber-50 font-semibold text-slate-900',
        totalBg: 'bg-amber-100 font-bold text-slate-900',
      };
    }
    if (row.row_type === 'ytd') {
      return {
        cellBg: 'bg-indigo-50 font-semibold text-slate-800',
        stickyBg: 'bg-indigo-50 font-semibold text-slate-800',
        totalBg: 'bg-indigo-100 font-bold text-slate-900',
      };
    }
    if (row.row_type === 'subtotal_total') {
      return {
        cellBg: 'bg-brand-blue text-white font-extrabold',
        stickyBg: 'bg-brand-blue text-white font-extrabold',
        totalBg: 'bg-[#004d87] text-white font-extrabold',
      };
    }
    if (row.row_type === 'subtotal') {
      return {
        cellBg: 'bg-emerald-50 font-bold text-slate-900',
        stickyBg: 'bg-emerald-50 font-bold text-slate-900',
        totalBg: 'bg-emerald-100 font-extrabold text-slate-900',
      };
    }
    return {
      cellBg: 'bg-white text-slate-700',
      stickyBg: 'bg-white text-slate-800',
      totalBg: 'bg-slate-50 font-semibold text-slate-900',
    };
  };

  const getCellTextColor = (row: PivotRow, val: number) => {
    if (row.row_type === 'subtotal_total') return 'text-white';
    if (row.row_type === 'variance' || row.row_type === 'ytd_variance') {
      if (val > 0) return 'text-emerald-700';
      if (val < 0) return 'text-brand-red';
      return 'text-slate-600';
    }
    if (val === 0 && row.row_type === 'stage') return 'text-slate-300';
    return '';
  };

  const cabCols = data?.columns.cab ?? [];
  const locamCols = data?.columns.locam ?? [];
  const rlmCols = data?.columns.rlm ?? [];
  const visibleFilters = data?.meta.visible_filters;

  return (
    <div className="space-y-4">
      {/* Header Banner */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-brand-blue/10 text-brand-blue shrink-0">
            <Table2 className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">
                Estimasi Buka Toko (EBT)
              </h1>
              {data && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-brand-blue/10 text-brand-blue">
                  <ShieldCheck className="w-3 h-3" />
                  Scope: {data.meta.role}
                  {data.meta.locked_cab ? ` (${data.meta.locked_cab})` : ''}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Pivot Budget vs Aktual Buka Toko &amp; Monitoring Pipeline Tahapan — Periode{' '}
              <span className="font-bold text-slate-700">
                {data?.meta.selected_est_go_label || '...'}
              </span>
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() =>
            fetchPivot({
              sm: draftSm,
              rlm: draftRlm,
              locam: draftLocam,
              cab: draftCab,
              est_go: draftEstGo,
            })
          }
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold border border-slate-200 text-slate-700 hover:bg-slate-50 transition cursor-pointer self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Muat Ulang</span>
        </button>
      </div>

      {/* Cascading Filter Bar */}
      <form
        onSubmit={handleApplyFilter}
        className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs"
      >
        <div className="flex items-center gap-2 mb-3 text-xs font-bold text-slate-700 uppercase tracking-wider">
          <Filter className="w-3.5 h-3.5 text-brand-blue" />
          <span>Filter Hierarki &amp; Estimasi GO</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
          {visibleFilters?.sm && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">SM</label>
              <select
                value={draftSm}
                onChange={(e) => handleSmChange(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue"
              >
                <option value="">Semua SM</option>
                {(data?.filters.options.sm ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters?.rlm && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">RLM</label>
              <select
                value={draftRlm}
                onChange={(e) => handleRlmChange(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue"
              >
                <option value="">Semua RLM</option>
                {(data?.filters.options.rlm ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters?.locam && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">LOCAM</label>
              <select
                value={draftLocam}
                onChange={(e) => handleLocamChange(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue"
              >
                <option value="">Semua LOCAM</option>
                {(data?.filters.options.locam ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters?.cab && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">CAB</label>
              <select
                value={draftCab}
                onChange={(e) => setDraftCab(e.target.value)}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue"
              >
                <option value="">Semua Cabang</option>
                {(data?.filters.options.cab ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="block text-[11px] font-bold text-slate-600 mb-1">
              EST GO (Monthly)
            </label>
            <select
              value={draftEstGo}
              onChange={(e) => setDraftEstGo(e.target.value)}
              className="w-full px-3 py-2 text-xs font-semibold rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-brand-blue"
            >
              {(data?.filters.options.est_go ?? []).map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="submit"
              disabled={loading}
              className="flex-1 px-4 py-2 rounded-lg text-xs font-bold bg-brand-blue text-white hover:bg-[#005291] transition cursor-pointer disabled:opacity-50"
            >
              Tampilkan
            </button>
            <button
              type="button"
              onClick={handleResetFilter}
              disabled={loading}
              className="px-3 py-2 rounded-lg text-xs font-semibold border border-slate-300 text-slate-600 hover:bg-slate-50 transition cursor-pointer"
            >
              Reset
            </button>
          </div>
        </div>
      </form>

      {/* Error State */}
      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-xs font-semibold text-red-700">
          {error}
        </div>
      )}

      {/* Pivot Table Container (2D Sticky tanpa rowSpan agar horizontal & vertical scroll 100% sinkron) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {loading && !data ? (
          <div className="py-16 flex flex-col items-center justify-center text-slate-500 gap-2">
            <Loader2 className="w-6 h-6 animate-spin text-brand-blue" />
            <span className="text-xs font-semibold">Menghitung matriks Pivot EBT...</span>
          </div>
        ) : (
          <div className="overflow-auto max-h-[76vh] relative">
            <table className="w-max min-w-full border-separate border-spacing-0 text-xs">
              <thead>
                {/* Header Baris 1 (Top: 0px, Tinggi: 26px) */}
                <tr className="h-[26px] text-white text-[10px] font-extrabold tracking-wider uppercase">
                  <th
                    className="sticky top-0 left-0 z-50 w-[210px] min-w-[210px] max-w-[210px] sm:w-[240px] sm:min-w-[240px] sm:max-w-[240px] px-3 py-1 text-left align-bottom bg-brand-blue text-white shadow-[inset_-1px_0_0_#0369a1,2px_0_4px_rgba(0,0,0,0.08)]"
                  >
                    Keterangan
                  </th>

                  {cabCols.length > 0 && (
                    <th
                      colSpan={cabCols.length}
                      className="sticky top-0 z-30 px-2 py-1 text-center bg-[#005291] shadow-[inset_-1px_0_0_#0369a1,inset_0_-1px_0_#0369a1]"
                    >
                      CABANG ({cabCols.length})
                    </th>
                  )}

                  {locamCols.length > 0 && (
                    <th
                      colSpan={locamCols.length}
                      className="sticky top-0 z-30 px-2 py-1 text-center bg-slate-800 shadow-[inset_-1px_0_0_#334155,inset_0_-1px_0_#334155]"
                    >
                      LOCAM ({locamCols.length})
                    </th>
                  )}

                  {rlmCols.length > 0 && (
                    <th
                      colSpan={rlmCols.length}
                      className="sticky top-0 z-30 px-2 py-1 text-center bg-indigo-900 shadow-[inset_-1px_0_0_#3730a3,inset_0_-1px_0_#3730a3]"
                    >
                      RLM ({rlmCols.length})
                    </th>
                  )}

                  <th className="sticky top-0 z-30 min-w-[84px] px-3 py-1 text-right align-bottom bg-brand-red text-white">
                    TOTAL
                  </th>
                </tr>

                {/* Header Baris 2 (Top: 26px, Tinggi: 28px -> Total Header = 54px) */}
                <tr className="h-[28px] text-[11px] font-bold">
                  <th
                    aria-hidden="true"
                    className="sticky top-[26px] left-0 z-50 w-[210px] min-w-[210px] max-w-[210px] sm:w-[240px] sm:min-w-[240px] sm:max-w-[240px] px-3 py-1 text-left bg-brand-blue text-sky-100 text-[10px] font-medium shadow-[inset_-1px_0_0_#0369a1,inset_0_-2px_0_#0369a1,2px_0_4px_rgba(0,0,0,0.08)]"
                  >
                    Metrik / Tahapan
                  </th>

                  {cabCols.map((c) => (
                    <th
                      key={`hdr-cab-${c}`}
                      className="sticky top-[26px] z-30 min-w-[68px] px-2 py-1 text-right bg-sky-100 text-slate-900 shadow-[inset_-1px_0_0_#cbd5e1,inset_0_-2px_0_#94a3b8]"
                    >
                      {c}
                    </th>
                  ))}

                  {locamCols.map((l) => (
                    <th
                      key={`hdr-locam-${l}`}
                      className="sticky top-[26px] z-30 min-w-[68px] px-2 py-1 text-right bg-slate-200 text-slate-900 shadow-[inset_-1px_0_0_#cbd5e1,inset_0_-2px_0_#94a3b8]"
                    >
                      {l}
                    </th>
                  ))}

                  {rlmCols.map((r) => (
                    <th
                      key={`hdr-rlm-${r}`}
                      className="sticky top-[26px] z-30 min-w-[68px] px-2 py-1 text-right bg-indigo-100 text-indigo-950 shadow-[inset_-1px_0_0_#c7d2fe,inset_0_-2px_0_#94a3b8]"
                    >
                      {r}
                    </th>
                  ))}

                  <th
                    aria-hidden="true"
                    className="sticky top-[26px] z-30 min-w-[84px] px-3 py-1 text-right bg-brand-red text-red-100 text-[10px] font-medium shadow-[inset_0_-2px_0_#991b1b]"
                  >
                    ALL
                  </th>
                </tr>
              </thead>

              <tbody>
                {(data?.rows ?? []).map((row) => {
                  const style = getRowStyle(row);
                  const isVariance = row.row_type === 'variance' || row.row_type === 'ytd_variance';
                  // Freeze hanya baris 1 sampai 5
                  const isFrozenRow = row.no >= 1 && row.no <= 5;
                  const freezeTopClass = isFrozenRow ? FROZEN_TOP_OFFSETS[row.no] || '' : '';

                  // Z-index bertingkat agar intersection (Keterangan + Row 1-5) berada di atas data scroll
                  const leftCellZ = isFrozenRow ? 'z-40' : 'z-10';
                  const dataCellZ = isFrozenRow ? 'z-20' : 'z-0';
                  const stickyTopCell = isFrozenRow ? `sticky ${freezeTopClass}` : '';

                  // Garis horizontal menggunakan inset box-shadow (tidak transparan saat scroll)
                  const bottomDivider =
                    row.no === 5
                      ? 'shadow-[inset_0_-2px_0_#0066B3]'
                      : row.no === 12 || row.no === 38
                        ? 'shadow-[inset_0_-2px_0_#94a3b8]'
                        : 'shadow-[inset_0_-1px_0_#e2e8f0]';

                  const rightColDivider =
                    row.no === 5
                      ? 'shadow-[inset_-1px_0_0_#cbd5e1,inset_0_-2px_0_#0066B3]'
                      : row.no === 12 || row.no === 38
                        ? 'shadow-[inset_-1px_0_0_#cbd5e1,inset_0_-2px_0_#94a3b8]'
                        : 'shadow-[inset_-1px_0_0_#e2e8f0,inset_0_-1px_0_#e2e8f0]';

                  const leftStickyShadow =
                    row.no === 5
                      ? 'shadow-[inset_-1px_0_0_#cbd5e1,inset_0_-2px_0_#0066B3,2px_0_4px_rgba(0,0,0,0.05)]'
                      : row.no === 12 || row.no === 38
                        ? 'shadow-[inset_-1px_0_0_#cbd5e1,inset_0_-2px_0_#94a3b8,2px_0_4px_rgba(0,0,0,0.05)]'
                        : 'shadow-[inset_-1px_0_0_#e2e8f0,inset_0_-1px_0_#e2e8f0,2px_0_4px_rgba(0,0,0,0.04)]';

                  return (
                    <tr key={`pivot-row-${row.no}`} className="h-[32px]">
                      {/* Sticky Left Column: Keterangan */}
                      <td
                        className={`sticky left-0 ${stickyTopCell} ${leftCellZ} w-[210px] min-w-[210px] max-w-[210px] sm:w-[240px] sm:min-w-[240px] sm:max-w-[240px] px-3 py-1.5 whitespace-nowrap ${style.stickyBg} ${leftStickyShadow}`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="truncate">
                            <span className="inline-block w-6 text-[10px] opacity-60 font-mono">
                              {row.no}.
                            </span>
                            {row.label}
                          </span>
                        </div>
                      </td>

                      {/* [CAB] Columns */}
                      {cabCols.map((c) => {
                        const val = row.cab[c] ?? 0;
                        return (
                          <td
                            key={`cell-${row.no}-cab-${c}`}
                            className={`${stickyTopCell} ${dataCellZ} px-2 py-1.5 text-right font-mono tabular-nums ${style.cellBg} ${rightColDivider} ${getCellTextColor(
                              row,
                              val
                            )}`}
                          >
                            {formatNum(val, isVariance)}
                          </td>
                        );
                      })}

                      {/* [LOCAM] Columns */}
                      {locamCols.map((l) => {
                        const val = row.locam[l] ?? 0;
                        return (
                          <td
                            key={`cell-${row.no}-locam-${l}`}
                            className={`${stickyTopCell} ${dataCellZ} px-2 py-1.5 text-right font-mono tabular-nums ${style.cellBg} ${rightColDivider} ${getCellTextColor(
                              row,
                              val
                            )}`}
                          >
                            {formatNum(val, isVariance)}
                          </td>
                        );
                      })}

                      {/* [RLM] Columns */}
                      {rlmCols.map((r) => {
                        const val = row.rlm[r] ?? 0;
                        return (
                          <td
                            key={`cell-${row.no}-rlm-${r}`}
                            className={`${stickyTopCell} ${dataCellZ} px-2 py-1.5 text-right font-mono tabular-nums ${style.cellBg} ${rightColDivider} ${getCellTextColor(
                              row,
                              val
                            )}`}
                          >
                            {formatNum(val, isVariance)}
                          </td>
                        );
                      })}

                      {/* TOTAL Column */}
                      <td
                        className={`${stickyTopCell} ${dataCellZ} px-3 py-1.5 text-right font-mono tabular-nums ${style.totalBg} ${bottomDivider} ${getCellTextColor(
                          row,
                          row.total
                        )}`}
                      >
                        {formatNum(row.total, isVariance)}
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
  );
};
