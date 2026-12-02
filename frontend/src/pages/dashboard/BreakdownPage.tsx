import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Check, Filter, Layers, Store, X } from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

interface BreakdownRow {
  label: string;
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

interface BreakdownSectionData {
  row_count: number;
  rows: BreakdownRow[];
  total: BreakdownRow | null;
}

interface BreakdownResponse {
  active_periode_spd: string | null;
  active_bulan_go: string[];
  is_all_bulan_go: boolean;
  periode_options: string[];
  bulan_go_options: string[];
  by_store_type: BreakdownSectionData;
  by_domain: BreakdownSectionData;
}

const UNDER_BUCKET_STYLES = {
  A: { backgroundColor: '#E1E100', color: '#000000' },
  B: { backgroundColor: '#FFDD9C', color: '#000000' },
  C: { backgroundColor: '#F9B637', color: '#000000' },
  D: { backgroundColor: '#FB6C00', color: '#000000' },
  E: { backgroundColor: '#E73F1E', color: '#FFFFFF' },
  F: { backgroundColor: '#000000', color: '#FFFFFF' },
} as const;

const formatMonthLabel = (isoDate: string) => {
  if (!isoDate) return '-';
  const d = new Date(`${isoDate}T00:00:00`);
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

interface BreakdownTableCardProps {
  title: string;
  dimensionHeader: string;
  icon: React.ReactNode;
  section?: BreakdownSectionData;
}

const BreakdownTableCard: React.FC<BreakdownTableCardProps> = ({
  title,
  dimensionHeader,
  icon,
  section,
}) => {
  const rows = section?.rows || [];
  const total = section?.total;

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
        <div className="flex items-center gap-2">
          {icon}
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
            {title}
          </h2>
        </div>
        <span className="text-xs font-semibold text-slate-500">
          {section?.row_count ?? 0} Kategori
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse whitespace-nowrap">
          <thead>
            <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
              <th
                rowSpan={2}
                className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left font-bold border-r border-slate-200 min-w-[160px]"
              >
                {dimensionHeader}
              </th>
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
                PROPORSIONAL UNDER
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
              <th style={UNDER_BUCKET_STYLES.A} className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200">
                A(1-10%)
              </th>
              <th style={UNDER_BUCKET_STYLES.B} className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200">
                B(11-20%)
              </th>
              <th style={UNDER_BUCKET_STYLES.C} className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200">
                C(21-30%)
              </th>
              <th style={UNDER_BUCKET_STYLES.D} className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200">
                D(31-40%)
              </th>
              <th style={UNDER_BUCKET_STYLES.E} className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200">
                E(41-50%)
              </th>
              <th style={UNDER_BUCKET_STYLES.F} className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200">
                F(&gt;50%)
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {rows.length === 0 ? (
              <tr>
                <td colSpan={11} className="px-4 py-6 text-center text-slate-400">
                  Tidak ada data toko pada kombinasi filter yang dipilih.
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr
                  key={row.label}
                  className={`hover:bg-blue-50/40 transition-colors ${
                    row.total === 0 ? 'bg-slate-50/60 text-slate-400' : ''
                  }`}
                >
                  <td className="sticky left-0 z-10 bg-white px-3.5 py-2 font-bold text-slate-800 border-r border-slate-200">
                    {row.label}
                  </td>
                  <td className="px-3 py-2 text-right font-semibold text-emerald-700 border-r border-slate-200">
                    {row.over}
                  </td>
                  <td className="px-3 py-2 text-right font-semibold text-red-600 border-r border-slate-200">
                    {row.under}
                  </td>
                  <td className="px-3 py-2 text-right font-bold text-slate-900 border-r border-slate-200">
                    {row.total}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.A} className="px-2.5 py-2 text-center font-semibold border-r border-slate-200">
                    {row.u_0_10}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.B} className="px-2.5 py-2 text-center font-semibold border-r border-slate-200">
                    {row.u_10_20}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.C} className="px-2.5 py-2 text-center font-semibold border-r border-slate-200">
                    {row.u_20_30}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.D} className="px-2.5 py-2 text-center font-semibold border-r border-slate-200">
                    {row.u_30_40}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.E} className="px-2.5 py-2 text-center font-semibold border-r border-slate-200">
                    {row.u_40_50}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.F} className="px-2.5 py-2 text-center font-semibold border-r border-slate-200">
                    {row.u_gt_50}
                  </td>
                  <td className="px-3 py-2 text-right font-bold text-slate-900 bg-slate-50/50">
                    {row.pct_over}
                  </td>
                </tr>
              ))
            )}
          </tbody>
          {total && rows.length > 0 && (
            <tfoot>
              <tr className="bg-slate-100 font-bold text-slate-900 border-t-2 border-slate-300">
                <td className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left border-r border-slate-200">
                  TOTAL
                </td>
                <td className="px-3 py-2 text-right text-emerald-700 border-r border-slate-200">
                  {total.over}
                </td>
                <td className="px-3 py-2 text-right text-red-700 border-r border-slate-200">
                  {total.under}
                </td>
                <td className="px-3 py-2 text-right border-r border-slate-200">
                  {total.total}
                </td>
                <td style={UNDER_BUCKET_STYLES.A} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                  {total.u_0_10}
                </td>
                <td style={UNDER_BUCKET_STYLES.B} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                  {total.u_10_20}
                </td>
                <td style={UNDER_BUCKET_STYLES.C} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                  {total.u_20_30}
                </td>
                <td style={UNDER_BUCKET_STYLES.D} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                  {total.u_30_40}
                </td>
                <td style={UNDER_BUCKET_STYLES.E} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                  {total.u_40_50}
                </td>
                <td style={UNDER_BUCKET_STYLES.F} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                  {total.u_gt_50}
                </td>
                <td className="px-3 py-2 text-right bg-emerald-50/70 text-emerald-900">
                  {total.pct_over}
                </td>
              </tr>
            </tfoot>
          )}
        </table>
      </div>
    </div>
  );
};

export const BreakdownPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const [data, setData] = useState<BreakdownResponse | null>(null);

  const [draftPeriode, setDraftPeriode] = useState<string>('');
  const [draftBulanGo, setDraftBulanGo] = useState<string[]>([]);
  const [draftAllBulanGo, setDraftAllBulanGo] = useState<boolean>(false);

  const [appliedBulanGo, setAppliedBulanGo] = useState<string[]>([]);
  const [appliedAllBulanGo, setAppliedAllBulanGo] = useState<boolean>(false);

  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const dropdownRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setDropdownOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  const fetchBreakdown = useCallback(
    async (periodeParam?: string, bulanGoParam?: string[], isAllBulanGo?: boolean) => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        if (periodeParam) {
          params.append('periode_spd', periodeParam);
        }
        if (isAllBulanGo) {
          params.append('bulan_go', 'ALL');
        } else if (bulanGoParam && bulanGoParam.length > 0) {
          bulanGoParam.forEach((b) => params.append('bulan_go', b));
        }

        const qs = params.toString();
        const res = await apiClient.get<BreakdownResponse>(
          `/dashboard/breakdown/${qs ? `?${qs}` : ''}`
        );
        setData(res.data);

        const resolvedPeriode = periodeParam || res.data.active_periode_spd || '';
        const resolvedBulanGo = isAllBulanGo ? [] : res.data.active_bulan_go || [];

        setDraftPeriode(resolvedPeriode);
        setDraftBulanGo(resolvedBulanGo);
        setDraftAllBulanGo(Boolean(isAllBulanGo));
        setAppliedBulanGo(resolvedBulanGo);
        setAppliedAllBulanGo(Boolean(isAllBulanGo));
      } catch (err: any) {
        if (err?.response?.status === 401) {
          setError('Sesi login tidak valid atau kedaluwarsa (401 Unauthorized). Silakan login ulang.');
        } else {
          setError(err?.response?.data?.detail || 'Gagal memuat data Dashboard Breakdown.');
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!authLoading && user) {
      fetchBreakdown();
    }
  }, [authLoading, user, fetchBreakdown]);

  const toggleDraftBulanGo = (bulan: string) => {
    setDraftAllBulanGo(false);
    setDraftBulanGo((prev) =>
      prev.includes(bulan) ? prev.filter((b) => b !== bulan) : [...prev, bulan].sort()
    );
  };

  const selectAllDraftBulanGo = () => {
    setDraftAllBulanGo(true);
    setDraftBulanGo([]);
    setDropdownOpen(false);
  };

  const handleApplyFilter = () => {
    setDropdownOpen(false);
    fetchBreakdown(draftPeriode, draftBulanGo, draftAllBulanGo);
  };

  const bulanGoButtonLabel = draftAllBulanGo
    ? 'Semua Bulan GO (ALL)'
    : draftBulanGo.length === 0
    ? 'Pilih Bulan GO'
    : draftBulanGo.length === 1
    ? formatMonthLabel(draftBulanGo[0])
    : `${draftBulanGo.length} Bulan Dipilih`;

  return (
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading || authLoading}
        title="Memuat Dashboard Breakdown"
        subtitle="Mengelompokkan performa berdasarkan Tipe Toko dan Domain..."
      />

      {/* Header & Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="text-lg md:text-xl font-bold text-slate-900">
              Dashboard — Breakdown
            </h1>
            <p className="text-xs md:text-sm text-slate-500 mt-0.5">
              Breakdown Pencapaian SPD vs SPDRAB New Store Reguler berdasarkan Tipe Toko &amp; Domain
            </p>
          </div>

          <div className="flex flex-wrap items-end gap-3">
            <div ref={dropdownRef} className="relative flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Bulan GO
              </label>
              <button
                type="button"
                onClick={() => setDropdownOpen((o) => !o)}
                className="h-9 min-w-[215px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
              >
                <span className="flex items-center gap-1.5 truncate">
                  <Filter className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                  {bulanGoButtonLabel}
                </span>
                {!draftAllBulanGo && draftBulanGo.length > 0 && (
                  <span
                    onClick={(e) => {
                      e.stopPropagation();
                      setDraftBulanGo([]);
                      setDraftAllBulanGo(true);
                    }}
                    className="text-slate-400 hover:text-red-600 p-0.5"
                    title="Reset ke Semua Bulan GO"
                  >
                    <X className="w-3.5 h-3.5" />
                  </span>
                )}
              </button>

              {dropdownOpen && (
                <div className="absolute left-0 lg:right-0 lg:left-auto top-full mt-1.5 z-30 w-64 max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                  <button
                    type="button"
                    onClick={selectAllDraftBulanGo}
                    className={`w-full flex items-center justify-between px-3 py-1.5 text-xs font-semibold rounded-lg mb-1 cursor-pointer ${
                      draftAllBulanGo
                        ? 'bg-blue-50 text-[#0066B3]'
                        : 'text-[#0066B3] hover:bg-blue-50'
                    }`}
                  >
                    <span>Tampilkan Semua (ALL)</span>
                    {draftAllBulanGo && <Check className="w-3.5 h-3.5 text-[#0066B3]" />}
                  </button>
                  <div className="border-t border-slate-100 my-1" />
                  {(data?.bulan_go_options || []).map((b) => {
                    const checked = !draftAllBulanGo && draftBulanGo.includes(b);
                    return (
                      <button
                        key={b}
                        type="button"
                        onClick={() => toggleDraftBulanGo(b)}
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

            <div className="flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Periode SPD
              </label>
              <select
                value={draftPeriode}
                onChange={(e) => setDraftPeriode(e.target.value)}
                className="h-9 min-w-[140px] rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none cursor-pointer"
              >
                {(data?.periode_options || []).map((p) => (
                  <option key={p} value={p}>
                    {formatMonthLabel(p)}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={handleApplyFilter}
              className="h-9 inline-flex items-center gap-1.5 rounded-lg bg-[#0066B3] px-4 text-xs font-semibold text-white hover:bg-[#005291] shadow-xs transition-colors cursor-pointer"
            >
              <Filter className="w-3.5 h-3.5" />
              Filter
            </button>
          </div>
        </div>

        {/* Filter Aktif Chips */}
        <div className="flex flex-wrap items-center gap-1.5 mt-3 pt-3 border-t border-slate-100">
          <span className="text-xs text-slate-500 mr-1">Filter Aktif:</span>
          {data?.active_periode_spd && (
            <span className="inline-flex items-center rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              Periode SPD: {formatMonthLabel(data.active_periode_spd)}
            </span>
          )}
          {appliedAllBulanGo ? (
            <span className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800">
              Bulan GO: Semua Bulan (ALL)
            </span>
          ) : (
            appliedBulanGo.map((b) => (
              <span
                key={b}
                className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800"
              >
                {formatMonthLabel(b)}
              </span>
            ))
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Section 1: Breakdown berdasarkan Tipe Toko */}
      <BreakdownTableCard
        title="Breakdown Berdasarkan Tipe Toko"
        dimensionHeader="TIPE TOKO"
        icon={<Store className="w-4 h-4 text-[#0066B3]" />}
        section={data?.by_store_type}
      />

      {/* Section 2: Breakdown berdasarkan Domain */}
      <BreakdownTableCard
        title="Breakdown Berdasarkan Domain"
        dimensionHeader="DOMAIN"
        icon={<Layers className="w-4 h-4 text-[#0066B3]" />}
        section={data?.by_domain}
      />
    </div>
  );
};

export default BreakdownPage;
