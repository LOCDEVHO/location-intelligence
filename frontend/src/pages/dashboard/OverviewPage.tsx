import React, { useCallback, useEffect, useState } from 'react';
import { Check, Filter, RefreshCw, X } from 'lucide-react';
import apiClient from '../../api/client';
import { LoadingModal } from '../../components/layout/LoadingModal';

interface OverviewRow {
  SM?: string;
  RLM?: string;
  LOCAM?: string;
  CABANG?: string;
  over: number;
  under: number;
  total: number;
  u_0_10: number | string;
  u_10_20: number | string;
  u_20_30: number | string;
  u_30_40: number | string;
  u_40_50: number | string;
  u_gt_50: number | string;
  pct_over: string;
}

interface OverviewLevelTable {
  level: 'SM' | 'RLM' | 'LOCAM' | 'CABANG';
  hierarchy_cols: Array<'SM' | 'RLM' | 'LOCAM' | 'CABANG'>;
  row_count: number;
  rows: OverviewRow[];
  total: OverviewRow;
}

interface OverviewResponse {
  active_periode_spd: string | null;
  active_bulan_go: string[];
  levels: string[];
  tables: OverviewLevelTable[];
  periode_options: string[];
  bulan_go_options: string[];
}

const formatMonthLabel = (isoDate: string) => {
  if (!isoDate) return '-';
  const d = new Date(`${isoDate}T00:00:00`);
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

export const OverviewPage: React.FC = () => {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [selectedPeriode, setSelectedPeriode] = useState<string>('');
  const [selectedBulanGo, setSelectedBulanGo] = useState<string[]>([]);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOverview = useCallback(
    async (periodeParam?: string, bulanGoParam?: string[]) => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        if (periodeParam) params.append('periode_spd', periodeParam);
        if (bulanGoParam && bulanGoParam.length > 0) {
          bulanGoParam.forEach((b) => params.append('bulan_go', b));
        }
        const queryString = params.toString();
        const url = `/dashboard/overview/${queryString ? `?${queryString}` : ''}`;
        const res = await apiClient.get<OverviewResponse>(url);
        setData(res.data);
        if (!periodeParam && res.data.active_periode_spd) {
          setSelectedPeriode(res.data.active_periode_spd);
        }
      } catch (err: any) {
        setError(err?.response?.data?.detail || 'Gagal memuat data Dashboard Overview.');
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    fetchOverview();
  }, [fetchOverview]);

  const handlePeriodeChange = (newPeriode: string) => {
    setSelectedPeriode(newPeriode);
    fetchOverview(newPeriode, selectedBulanGo);
  };

  const toggleBulanGo = (bulan: string) => {
    const next = selectedBulanGo.includes(bulan)
      ? selectedBulanGo.filter((b) => b !== bulan)
      : [...selectedBulanGo, bulan].sort();
    setSelectedBulanGo(next);
    fetchOverview(selectedPeriode, next);
  };

  const clearBulanGo = () => {
    setSelectedBulanGo([]);
    fetchOverview(selectedPeriode, []);
  };

  return (
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading}
        title="Memuat Dashboard Overview"
        subtitle="Menghitung ringkasan performa toko per level hierarki..."
      />

      {/* Header & Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="text-lg md:text-xl font-bold text-slate-900">
              Dashboard — Overview
            </h1>
            <p className="text-xs md:text-sm text-slate-500 mt-0.5">
              Pencapaian SPD vs SPDRAB Toko Reguler (Non-Predecessor) per Level Hierarki
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Single-Select Periode SPD */}
            <div className="flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Periode SPD
              </label>
              <select
                value={selectedPeriode}
                onChange={(e) => handlePeriodeChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
              >
                {(data?.periode_options || []).map((p) => (
                  <option key={p} value={p}>
                    {formatMonthLabel(p)}
                  </option>
                ))}
              </select>
            </div>

            {/* Multi-Select Bulan GO */}
            <div className="relative flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Bulan GO (Multi-Select)
              </label>
              <button
                type="button"
                onClick={() => setDropdownOpen((o) => !o)}
                className="h-9 min-w-[210px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
              >
                <span className="flex items-center gap-1.5 truncate">
                  <Filter className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                  {selectedBulanGo.length === 0
                    ? 'Semua Bulan GO (ALL)'
                    : `${selectedBulanGo.length} Bulan Dipilih`}
                </span>
                {selectedBulanGo.length > 0 && (
                  <span
                    onClick={(e) => {
                      e.stopPropagation();
                      clearBulanGo();
                    }}
                    className="text-slate-400 hover:text-red-600 p-0.5"
                    title="Reset Bulan GO"
                  >
                    <X className="w-3.5 h-3.5" />
                  </span>
                )}
              </button>

              {dropdownOpen && (
                <div className="absolute right-0 top-full mt-1.5 z-30 w-64 max-h-64 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      clearBulanGo();
                      setDropdownOpen(false);
                    }}
                    className="w-full text-left px-3 py-1.5 text-xs font-semibold text-[#0066B3] hover:bg-blue-50 rounded-lg mb-1 cursor-pointer"
                  >
                    Tampilkan Semua (ALL)
                  </button>
                  {(data?.bulan_go_options || []).map((b) => {
                    const checked = selectedBulanGo.includes(b);
                    return (
                      <button
                        key={b}
                        type="button"
                        onClick={() => toggleBulanGo(b)}
                        className="w-full flex items-center justify-between px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 rounded-lg cursor-pointer"
                      >
                        <span>{formatMonthLabel(b)}</span>
                        {checked && <Check className="w-3.5 h-3.5 text-[#0066B3]" />}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="flex flex-col justify-end">
              <span className="text-[11px] opacity-0 mb-1 select-none">Act</span>
              <button
                type="button"
                onClick={() => fetchOverview(selectedPeriode, selectedBulanGo)}
                className="h-9 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-100 cursor-pointer"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Refresh
              </button>
            </div>
          </div>
        </div>

        {/* Active Bulan GO Chips */}
        {selectedBulanGo.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 mt-3 pt-3 border-t border-slate-100">
            <span className="text-xs text-slate-500 mr-1">Filter Bulan GO:</span>
            {selectedBulanGo.map((b) => (
              <span
                key={b}
                className="inline-flex items-center gap-1 rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800"
              >
                {formatMonthLabel(b)}
                <button
                  type="button"
                  onClick={() => toggleBulanGo(b)}
                  className="hover:text-red-600 cursor-pointer"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Cascading Level Tables */}
      {(data?.tables || []).map((tbl) => (
        <div
          key={tbl.level}
          className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden"
        >
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
              Performance by {tbl.level}
            </h2>
            <span className="text-xs font-semibold text-slate-500">
              {tbl.row_count} Entitas
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse whitespace-nowrap">
              <thead>
                <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                  {tbl.hierarchy_cols.map((col, idx) => (
                    <th
                      key={col}
                      rowSpan={2}
                      className={`px-3 py-2 text-left font-bold border-r border-slate-200 ${
                        idx === 0 ? 'sticky left-0 z-10 bg-slate-100' : ''
                      }`}
                    >
                      {col}
                    </th>
                  ))}
                  <th
                    colSpan={3}
                    className="px-3 py-1.5 text-center font-bold border-r border-slate-200 bg-blue-50/70 text-blue-900"
                  >
                    JUMLAH TOKO
                  </th>
                  <th
                    colSpan={6}
                    className="px-3 py-1.5 text-center font-bold border-r border-slate-200 bg-amber-50/70 text-amber-900"
                  >
                    PROPORSIONAL UNDER (GAP TERHADAP SPDRAB)
                  </th>
                  <th
                    rowSpan={2}
                    className="px-3 py-2 text-right font-bold bg-emerald-50/70 text-emerald-900"
                  >
                    % OVER
                  </th>
                </tr>
                <tr className="bg-slate-50 text-slate-600 border-b border-slate-300">
                  <th className="px-3 py-1.5 text-right font-semibold border-r border-slate-200 text-emerald-700">
                    OVER
                  </th>
                  <th className="px-3 py-1.5 text-right font-semibold border-r border-slate-200 text-red-700">
                    UNDER
                  </th>
                  <th className="px-3 py-1.5 text-right font-bold border-r border-slate-200 text-slate-900">
                    TOTAL
                  </th>
                  <th className="px-2.5 py-1.5 text-center font-semibold border-r border-slate-200">
                    0-10%
                  </th>
                  <th className="px-2.5 py-1.5 text-center font-semibold border-r border-slate-200">
                    10-20%
                  </th>
                  <th className="px-2.5 py-1.5 text-center font-semibold border-r border-slate-200">
                    20-30%
                  </th>
                  <th className="px-2.5 py-1.5 text-center font-semibold border-r border-slate-200">
                    30-40%
                  </th>
                  <th className="px-2.5 py-1.5 text-center font-semibold border-r border-slate-200">
                    40-50%
                  </th>
                  <th className="px-2.5 py-1.5 text-center font-semibold border-r border-slate-200">
                    &gt;50%
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {tbl.rows.map((row, rIdx) => (
                  <tr
                    key={`${tbl.level}-${rIdx}`}
                    className="hover:bg-blue-50/40 transition-colors"
                  >
                    {tbl.hierarchy_cols.map((col, cIdx) => (
                      <td
                        key={col}
                        className={`px-3 py-2 font-semibold text-slate-800 border-r border-slate-200 ${
                          cIdx === 0 ? 'sticky left-0 z-10 bg-white' : ''
                        }`}
                      >
                        {row[col]}
                      </td>
                    ))}
                    <td className="px-3 py-2 text-right font-semibold text-emerald-700 border-r border-slate-200">
                      {row.over}
                    </td>
                    <td className="px-3 py-2 text-right font-semibold text-red-600 border-r border-slate-200">
                      {row.under}
                    </td>
                    <td className="px-3 py-2 text-right font-bold text-slate-900 border-r border-slate-200">
                      {row.total}
                    </td>
                    <td className="px-2.5 py-2 text-center text-slate-700 border-r border-slate-200">
                      {row.u_0_10}
                    </td>
                    <td className="px-2.5 py-2 text-center text-slate-700 border-r border-slate-200">
                      {row.u_10_20}
                    </td>
                    <td className="px-2.5 py-2 text-center text-slate-700 border-r border-slate-200">
                      {row.u_20_30}
                    </td>
                    <td className="px-2.5 py-2 text-center text-slate-700 border-r border-slate-200">
                      {row.u_30_40}
                    </td>
                    <td className="px-2.5 py-2 text-center text-slate-700 border-r border-slate-200">
                      {row.u_40_50}
                    </td>
                    <td className="px-2.5 py-2 text-center text-slate-700 border-r border-slate-200">
                      {row.u_gt_50}
                    </td>
                    <td className="px-3 py-2 text-right font-bold text-slate-900 bg-slate-50/50">
                      {row.pct_over}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="bg-slate-100 font-bold text-slate-900 border-t-2 border-slate-300">
                  <td
                    colSpan={tbl.hierarchy_cols.length}
                    className="sticky left-0 z-10 bg-slate-100 px-3 py-2 text-left border-r border-slate-200"
                  >
                    TOTAL {tbl.level}
                  </td>
                  <td className="px-3 py-2 text-right text-emerald-700 border-r border-slate-200">
                    {tbl.total.over}
                  </td>
                  <td className="px-3 py-2 text-right text-red-700 border-r border-slate-200">
                    {tbl.total.under}
                  </td>
                  <td className="px-3 py-2 text-right border-r border-slate-200">
                    {tbl.total.total}
                  </td>
                  <td className="px-2.5 py-2 text-center border-r border-slate-200">
                    {tbl.total.u_0_10}
                  </td>
                  <td className="px-2.5 py-2 text-center border-r border-slate-200">
                    {tbl.total.u_10_20}
                  </td>
                  <td className="px-2.5 py-2 text-center border-r border-slate-200">
                    {tbl.total.u_20_30}
                  </td>
                  <td className="px-2.5 py-2 text-center border-r border-slate-200">
                    {tbl.total.u_30_40}
                  </td>
                  <td className="px-2.5 py-2 text-center border-r border-slate-200">
                    {tbl.total.u_40_50}
                  </td>
                  <td className="px-2.5 py-2 text-center border-r border-slate-200">
                    {tbl.total.u_gt_50}
                  </td>
                  <td className="px-3 py-2 text-right bg-emerald-50/70 text-emerald-900">
                    {tbl.total.pct_over}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      ))}
    </div>
  );
};

export default OverviewPage;
