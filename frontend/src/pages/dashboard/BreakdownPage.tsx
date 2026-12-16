import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Check,
  Filter,
  Layers,
  Package,
  Store,
  Wallet,
  X,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

interface BreakdownRow {
  label?: string;
  SM?: string;
  RLM?: string;
  LOCAM?: string;
  CABANG?: string;
  level?: 'SM' | 'RLM' | 'LOCAM' | 'CABANG';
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
  total_investasi?: number | null;
  avg_investasi?: number | null;
  total_ebitda_investasi?: number | null;
  avg_payback?: number | null;
  total_nilai_sipil?: number | null;
  total_sewa_per_tahun?: number | null;
}

interface BreakdownSectionData {
  row_count?: number;
  level?: 'SM' | 'RLM' | 'LOCAM' | 'CABANG';
  hierarchy_cols?: Array<'SM' | 'RLM' | 'LOCAM' | 'CABANG'>;
  rows: BreakdownRow[];
  total: BreakdownRow | null;
}

interface HierarchyRowItem {
  SM: string;
  RLM: string;
  LOCAM: string;
  CABANG: string;
}

interface BreakdownResponse {
  active_periode_spd: string | null;
  active_bulan_go: string[];
  is_all_bulan_go?: boolean;
  periode_options: string[];
  bulan_go_options: string[];
  levels?: string[];
  hierarchy_rows?: HierarchyRowItem[];
  hierarchy_options?: {
    sm?: string[];
    rlm?: string[];
    locam?: string[];
    cabang?: string[];
  };
  visible_filters?: {
    sm?: boolean;
    rlm?: boolean;
    locam?: boolean;
    cabang?: boolean;
  };
  by_store_type?: BreakdownSectionData;
  by_domain?: BreakdownSectionData;
  by_investasi?: BreakdownSectionData | { tables?: BreakdownSectionData[]; rows?: BreakdownRow[]; total?: BreakdownRow | null };
  by_investment?: BreakdownSectionData | { tables?: BreakdownSectionData[]; rows?: BreakdownRow[]; total?: BreakdownRow | null };
  by_modis?: BreakdownSectionData;
}

type TabKey = 'store_type' | 'domain' | 'investasi' | 'modis';

interface DrilldownClickOptions {
  status?: 'OVER' | 'UNDER';
  underBucket?: 'A' | 'B' | 'C' | 'D' | 'E' | 'F';
}

const UNDER_BUCKET_STYLES = {
  A: { backgroundColor: '#E1E100', color: '#000000' },
  B: { backgroundColor: '#FFDD9C', color: '#000000' },
  C: { backgroundColor: '#F9B637', color: '#000000' },
  D: { backgroundColor: '#FB6C00', color: '#000000' },
  E: { backgroundColor: '#E73F1E', color: '#FFFFFF' },
  F: { backgroundColor: '#000000', color: '#FFFFFF' },
} as const;

const BUCKET_COLUMNS: Array<{
  key: 'u_0_10' | 'u_10_20' | 'u_20_30' | 'u_30_40' | 'u_40_50' | 'u_gt_50';
  bucket: 'A' | 'B' | 'C' | 'D' | 'E' | 'F';
  header: string;
}> = [
  { key: 'u_0_10', bucket: 'A', header: 'A(1-10%)' },
  { key: 'u_10_20', bucket: 'B', header: 'B(11-20%)' },
  { key: 'u_20_30', bucket: 'C', header: 'C(21-30%)' },
  { key: 'u_30_40', bucket: 'D', header: 'D(31-40%)' },
  { key: 'u_40_50', bucket: 'E', header: 'E(41-50%)' },
  { key: 'u_gt_50', bucket: 'F', header: 'F(>50%)' },
];

const formatMonthLabel = (isoDate: string) => {
  if (!isoDate) return '-';
  const d = new Date(`${isoDate}T00:00:00`);
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

const formatNumberId = (val: number | null | undefined) => {
  if (val === null || val === undefined) return '-';
  return new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(val);
};

const parseNumericCell = (val: number | string | undefined): number => {
  if (typeof val === 'number') return val;
  if (!val || val === '-') return 0;
  const parsed = Number(val);
  return Number.isNaN(parsed) ? 0 : parsed;
};

export const BreakdownPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [data, setData] = useState<BreakdownResponse | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>('store_type');

  // Draft filter states
  const [draftPeriode, setDraftPeriode] = useState<string>('');
  const [draftBulanGo, setDraftBulanGo] = useState<string[]>([]);
  const [draftAllBulanGo, setDraftAllBulanGo] = useState<boolean>(false);
  const [draftSm, setDraftSm] = useState<string>('');
  const [draftRlm, setDraftRlm] = useState<string>('');
  const [draftLocam, setDraftLocam] = useState<string>('');
  const [draftCabang, setDraftCabang] = useState<string>('');

  // Applied filter states
  const [appliedBulanGo, setAppliedBulanGo] = useState<string[]>([]);
  const [appliedAllBulanGo, setAppliedAllBulanGo] = useState<boolean>(false);
  const [appliedSm, setAppliedSm] = useState<string>('');
  const [appliedRlm, setAppliedRlm] = useState<string>('');
  const [appliedLocam, setAppliedLocam] = useState<string>('');
  const [appliedCabang, setAppliedCabang] = useState<string>('');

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
    async (opts?: {
      periode?: string;
      bulanGo?: string[];
      isAllBulanGo?: boolean;
      sm?: string;
      rlm?: string;
      locam?: string;
      cabang?: string;
    }) => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        if (opts?.periode) params.append('periode_spd', opts.periode);

        if (opts?.isAllBulanGo) {
          params.append('bulan_go', 'ALL');
        } else if (opts?.bulanGo && opts.bulanGo.length > 0) {
          opts.bulanGo.forEach((b) => params.append('bulan_go', b));
        }

        if (opts?.sm) params.append('sm', opts.sm);
        if (opts?.rlm) params.append('rlm', opts.rlm);
        if (opts?.locam) params.append('locam', opts.locam);
        if (opts?.cabang) params.append('cabang', opts.cabang);

        const qs = params.toString();
        const res = await apiClient.get<BreakdownResponse>(
          `/dashboard/breakdown/${qs ? `?${qs}` : ''}`
        );
        setData(res.data);

        const resolvedPeriode = opts?.periode || res.data.active_periode_spd || '';
        const resolvedAll =
          typeof opts?.isAllBulanGo === 'boolean'
            ? opts.isAllBulanGo
            : Boolean(res.data.is_all_bulan_go);
        const resolvedBulanGo = resolvedAll ? [] : res.data.active_bulan_go || [];

        const nextSm = opts?.sm ?? '';
        const nextRlm = opts?.rlm ?? '';
        const nextLocam = opts?.locam ?? '';
        const nextCabang = opts?.cabang ?? '';

        setDraftPeriode(resolvedPeriode);
        setDraftBulanGo(resolvedBulanGo);
        setDraftAllBulanGo(resolvedAll);
        setDraftSm(nextSm);
        setDraftRlm(nextRlm);
        setDraftLocam(nextLocam);
        setDraftCabang(nextCabang);

        setAppliedBulanGo(resolvedBulanGo);
        setAppliedAllBulanGo(resolvedAll);
        setAppliedSm(nextSm);
        setAppliedRlm(nextRlm);
        setAppliedLocam(nextLocam);
        setAppliedCabang(nextCabang);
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

  const roleUpper = (user?.role || '').toUpperCase();
  const isTopAdmin = Boolean(user?.is_superadmin) || ['SUPERADMIN', 'ADMIN', 'HO'].includes(roleUpper);

  const visibleFilters = useMemo(() => {
    if (data?.visible_filters) {
      return {
        sm: Boolean(data.visible_filters.sm),
        rlm: Boolean(data.visible_filters.rlm),
        locam: Boolean(data.visible_filters.locam),
        cabang: Boolean(data.visible_filters.cabang),
      };
    }
    return {
      sm: isTopAdmin,
      rlm: isTopAdmin || roleUpper === 'SM',
      locam: isTopAdmin || roleUpper === 'SM' || roleUpper === 'RLM',
      cabang: roleUpper !== 'CABANG',
    };
  }, [data?.visible_filters, isTopAdmin, roleUpper]);

  const hierarchyOptions = useMemo(() => {
    const rows = data?.hierarchy_rows || [];
    if (rows.length > 0) {
      const smOpts = Array.from(new Set(rows.map((r) => r.SM).filter((v) => v && v !== '-'))).sort();
      const filteredBySm = draftSm ? rows.filter((r) => r.SM === draftSm) : rows;
      const rlmOpts = Array.from(new Set(filteredBySm.map((r) => r.RLM).filter((v) => v && v !== '-'))).sort();
      const filteredByRlm = draftRlm ? filteredBySm.filter((r) => r.RLM === draftRlm) : filteredBySm;
      const locamOpts = Array.from(new Set(filteredByRlm.map((r) => r.LOCAM).filter((v) => v && v !== '-'))).sort();
      const filteredByLocam = draftLocam ? filteredByRlm.filter((r) => r.LOCAM === draftLocam) : filteredByRlm;
      const cabOpts = Array.from(new Set(filteredByLocam.map((r) => r.CABANG).filter((v) => v && v !== '-'))).sort();
      return { sm: smOpts, rlm: rlmOpts, locam: locamOpts, cabang: cabOpts };
    }
    return {
      sm: data?.hierarchy_options?.sm || [],
      rlm: data?.hierarchy_options?.rlm || [],
      locam: data?.hierarchy_options?.locam || [],
      cabang: data?.hierarchy_options?.cabang || [],
    };
  }, [data?.hierarchy_rows, data?.hierarchy_options, draftSm, draftRlm, draftLocam]);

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
    fetchBreakdown({
      periode: draftPeriode,
      bulanGo: draftBulanGo,
      isAllBulanGo: draftAllBulanGo,
      sm: draftSm,
      rlm: draftRlm,
      locam: draftLocam,
      cabang: draftCabang,
    });
  };

  const navigateToDrilldown = (
    tab: TabKey,
    row: BreakdownRow | null,
    isTotalRow: boolean,
    opts?: DrilldownClickOptions
  ) => {
    const params = new URLSearchParams();
    params.set('source', 'breakdown');
    params.set('return_to', '/dashboard/breakdown');

    if (data?.active_periode_spd) {
      params.set('periode_spd', data.active_periode_spd);
    }

    if (appliedAllBulanGo) {
      params.append('bulan_go', 'ALL');
    } else if (appliedBulanGo.length > 0) {
      appliedBulanGo.forEach((b) => params.append('bulan_go', b));
    }

    let targetSm = appliedSm;
    let targetRlm = appliedRlm;
    let targetLocam = appliedLocam;
    let targetCabang = appliedCabang;

    if (!isTotalRow && row) {
      if (tab === 'store_type' && row.label) {
        params.set('store_type', row.label);
      } else if (tab === 'domain' && row.label) {
        params.set('domain', row.label);
      } else if (tab === 'modis' && row.label) {
        params.set('modis', row.label.toUpperCase());
      } else if (tab === 'investasi') {
        if (row.SM && row.SM !== '-') targetSm = row.SM;
        if (row.RLM && row.RLM !== '-') targetRlm = row.RLM;
        if (row.LOCAM && row.LOCAM !== '-') targetLocam = row.LOCAM;
        if (row.CABANG && row.CABANG !== '-') targetCabang = row.CABANG;

        if (!row.SM && !row.RLM && !row.LOCAM && !row.CABANG && row.label && row.level) {
          if (row.level === 'SM') targetSm = row.label;
          if (row.level === 'RLM') targetRlm = row.label;
          if (row.level === 'LOCAM') targetLocam = row.label;
          if (row.level === 'CABANG') targetCabang = row.label;
        }
      }
    }

    if (targetSm) params.append('sm', targetSm);
    if (targetRlm) params.append('rlm', targetRlm);
    if (targetLocam) params.append('locam', targetLocam);
    if (targetCabang) params.append('cabang', targetCabang);

    if (opts?.status) {
      params.set('status', opts.status);
    }
    if (opts?.underBucket) {
      params.set('status', 'UNDER');
      params.set('under_bucket', opts.underBucket);
    }

    navigate(`/dashboard/drilldown?${params.toString()}`);
  };

  const renderBreakdownTable = (
    tab: TabKey,
    tableTitle: string,
    dimensionHeader: string,
    section?: BreakdownSectionData,
    options?: { hideTotalRow?: boolean }
  ) => {
    const rows = section?.rows || [];
    const total = options?.hideTotalRow ? null : section?.total || null;
    const hierarchyCols =
      tab === 'investasi' && section?.hierarchy_cols && section.hierarchy_cols.length > 0
        ? section.hierarchy_cols
        : null;
    const hasInvestasiMetrics =
      tab === 'investasi' &&
      rows.some(
        (r) =>
          (r.total_investasi !== undefined && r.total_investasi !== null) ||
          (r.avg_investasi !== undefined && r.avg_investasi !== null)
      );

    const leadingColCount = (hierarchyCols ? hierarchyCols.length : 1) + (hasInvestasiMetrics ? 6 : 0);
    const totalColSpan = leadingColCount + 10;

    const renderClickableCountCell = (
      val: number | string | undefined,
      row: BreakdownRow,
      isTotalRow: boolean,
      opts: DrilldownClickOptions,
      baseClassName: string,
      inlineStyle?: React.CSSProperties
    ) => {
      const numericVal = parseNumericCell(val);
      const isClickable = numericVal > 0;
      return (
        <td
          style={inlineStyle}
          onClick={
            isClickable
              ? (e) => {
                  e.stopPropagation();
                  navigateToDrilldown(tab, row, isTotalRow, opts);
                }
              : undefined
          }
          className={`${baseClassName} ${
            isClickable ? 'hover:brightness-95 cursor-pointer' : ''
          }`}
        >
          {val ?? '-'}
        </td>
      );
    };

    return (
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
            {tableTitle}
          </h2>
          <span className="text-xs font-semibold text-slate-500">
            {section?.row_count ?? rows.length} {tab === 'investasi' ? 'Entitas' : 'Kategori'}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse whitespace-nowrap">
            <thead>
              <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                {hierarchyCols ? (
                  hierarchyCols.map((col, idx) => (
                    <th
                      key={col}
                      rowSpan={2}
                      className={`px-3 py-2 text-left font-bold border-r border-slate-200 ${
                        idx === 0 ? 'sticky left-0 z-10 bg-slate-100' : ''
                      }`}
                    >
                      {col}
                    </th>
                  ))
                ) : (
                  <th
                    rowSpan={2}
                    className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left font-bold border-r border-slate-200 min-w-41.25"
                  >
                    {dimensionHeader}
                  </th>
                )}

                {hasInvestasiMetrics && (
                  <>
                    <th
                      rowSpan={2}
                      className="px-3 py-2 text-right font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                    >
                      TOTAL INVESTASI
                    </th>
                    <th
                      rowSpan={2}
                      className="px-3 py-2 text-right font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                    >
                      RATA-RATA INVESTASI
                    </th>
                    <th
                      rowSpan={2}
                      className="px-3 py-2 text-right font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                    >
                      TOTAL EBITDA INV
                    </th>
                    <th
                      rowSpan={2}
                      className="px-3 py-2 text-right font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                    >
                      AVG PAYBACK (THN)
                    </th>
                    <th
                      rowSpan={2}
                      className="px-3 py-2 text-right font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                    >
                      TOTAL NILAI SIPIL
                    </th>
                    <th
                      rowSpan={2}
                      className="px-3 py-2 text-right font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                    >
                      TOTAL SEWA / THN
                    </th>
                  </>
                )}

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
                {BUCKET_COLUMNS.map((b) => (
                  <th
                    key={b.bucket}
                    style={UNDER_BUCKET_STYLES[b.bucket]}
                    className="px-2.5 py-1.5 text-center font-bold border-r border-slate-200"
                  >
                    {b.header}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200">
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={totalColSpan} className="px-4 py-8 text-center text-slate-400">
                    Tidak ada data toko pada kombinasi filter yang dipilih.
                  </td>
                </tr>
              ) : (
                rows.map((row, rIdx) => {
                  const clickable = (row.total || 0) > 0;
                  const rowKey = hierarchyCols
                    ? hierarchyCols.map((c) => row[c] || '-').join('|') + `-${rIdx}`
                    : `${row.label || 'ROW'}-${rIdx}`;

                  return (
                    <tr
                      key={rowKey}
                      onClick={
                        clickable
                          ? () => navigateToDrilldown(tab, row, false)
                          : undefined
                      }
                      className={`transition-colors ${
                        !clickable
                          ? 'bg-slate-50/60 text-slate-400 cursor-default'
                          : 'hover:bg-blue-50/70 cursor-pointer'
                      }`}
                    >
                      {hierarchyCols ? (
                        hierarchyCols.map((col, cIdx) => (
                          <td
                            key={col}
                            className={`px-3 py-2 font-semibold border-r border-slate-200 ${
                              !clickable ? 'text-slate-500' : 'text-slate-800'
                            } ${cIdx === 0 ? 'sticky left-0 z-10 bg-white' : ''}`}
                          >
                            {row[col] || '-'}
                          </td>
                        ))
                      ) : (
                        <td
                          className={`sticky left-0 z-10 bg-white px-3.5 py-2 font-bold border-r border-slate-200 ${
                            !clickable ? 'text-slate-500' : 'text-slate-800'
                          }`}
                        >
                          {row.label || '-'}
                        </td>
                      )}

                      {hasInvestasiMetrics && (
                        <>
                          <td className="px-3 py-2 text-right font-mono font-semibold text-slate-800 border-r border-slate-200">
                            {formatNumberId(row.total_investasi)}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-700 border-r border-slate-200">
                            {formatNumberId(row.avg_investasi)}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-700 border-r border-slate-200">
                            {formatNumberId(row.total_ebitda_investasi)}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-700 border-r border-slate-200">
                            {row.avg_payback !== null && row.avg_payback !== undefined
                              ? row.avg_payback.toFixed(2)
                              : '-'}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-700 border-r border-slate-200">
                            {formatNumberId(row.total_nilai_sipil)}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-700 border-r border-slate-200">
                            {formatNumberId(row.total_sewa_per_tahun)}
                          </td>
                        </>
                      )}

                      {renderClickableCountCell(
                        row.over,
                        row,
                        false,
                        { status: 'OVER' },
                        'px-3 py-2 text-right font-semibold text-emerald-700 border-r border-slate-200'
                      )}
                      {renderClickableCountCell(
                        row.under,
                        row,
                        false,
                        { status: 'UNDER' },
                        'px-3 py-2 text-right font-semibold text-red-600 border-r border-slate-200'
                      )}
                      {renderClickableCountCell(
                        row.total,
                        row,
                        false,
                        {},
                        'px-3 py-2 text-right font-bold text-slate-900 border-r border-slate-200'
                      )}

                      {BUCKET_COLUMNS.map((b) =>
                        renderClickableCountCell(
                          row[b.key],
                          row,
                          false,
                          { underBucket: b.bucket },
                          'px-2.5 py-2 text-center font-semibold border-r border-slate-200',
                          UNDER_BUCKET_STYLES[b.bucket]
                        )
                      )}

                      <td className="px-3 py-2 text-right font-bold text-slate-900 bg-slate-50/50">
                        {row.pct_over}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>

            {total && rows.length > 0 && (
              <tfoot>
                <tr
                  onClick={
                    (total.total || 0) > 0
                      ? () => navigateToDrilldown(tab, total, true)
                      : undefined
                  }
                  className={`bg-slate-100 font-bold text-slate-900 border-t-2 border-slate-300 ${
                    (total.total || 0) > 0 ? 'hover:bg-blue-50/70 cursor-pointer' : ''
                  }`}
                >
                  <td
                    colSpan={hierarchyCols ? hierarchyCols.length : 1}
                    className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left border-r border-slate-200"
                  >
                    {total.label || 'TOTAL'}
                  </td>

                  {hasInvestasiMetrics && (
                    <>
                      <td className="px-3 py-2 text-right font-mono text-slate-900 border-r border-slate-200">
                        {formatNumberId(total.total_investasi)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {formatNumberId(total.avg_investasi)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {formatNumberId(total.total_ebitda_investasi)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {total.avg_payback !== null && total.avg_payback !== undefined
                          ? total.avg_payback.toFixed(2)
                          : '-'}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {formatNumberId(total.total_nilai_sipil)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {formatNumberId(total.total_sewa_per_tahun)}
                      </td>
                    </>
                  )}

                  {renderClickableCountCell(
                    total.over,
                    total,
                    true,
                    { status: 'OVER' },
                    'px-3 py-2 text-right text-emerald-700 border-r border-slate-200'
                  )}
                  {renderClickableCountCell(
                    total.under,
                    total,
                    true,
                    { status: 'UNDER' },
                    'px-3 py-2 text-right text-red-700 border-r border-slate-200'
                  )}
                  {renderClickableCountCell(
                    total.total,
                    total,
                    true,
                    {},
                    'px-3 py-2 text-right border-r border-slate-200'
                  )}

                  {BUCKET_COLUMNS.map((b) =>
                    renderClickableCountCell(
                      total[b.key],
                      total,
                      true,
                      { underBucket: b.bucket },
                      'px-2.5 py-2 text-center font-bold border-r border-slate-200',
                      UNDER_BUCKET_STYLES[b.bucket]
                    )
                  )}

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

  const investasiPayload = data?.by_investasi || data?.by_investment;
  const investasiTables: BreakdownSectionData[] = Array.isArray(
    (investasiPayload as { tables?: BreakdownSectionData[] })?.tables
  )
    ? ((investasiPayload as { tables: BreakdownSectionData[] }).tables || [])
    : investasiPayload && 'rows' in investasiPayload
    ? [investasiPayload as BreakdownSectionData]
    : [];

  const tabs: Array<{
    key: TabKey;
    label: string;
    icon: React.ReactNode;
  }> = [
    {
      key: 'store_type',
      label: '1. Tipe Toko',
      icon: <Store className="w-4 h-4 shrink-0" />,
    },
    {
      key: 'domain',
      label: '2. Domain',
      icon: <Layers className="w-4 h-4 shrink-0" />,
    },
    {
      key: 'investasi',
      label: '3. Investasi',
      icon: <Wallet className="w-4 h-4 shrink-0" />,
    },
    {
      key: 'modis',
      label: '4. Modis',
      icon: <Package className="w-4 h-4 shrink-0" />,
    },
  ];

  const bulanGoButtonLabel = draftAllBulanGo
    ? 'Semua Bulan GO (ALL)'
    : draftBulanGo.length === 0
    ? 'Pilih Bulan GO'
    : draftBulanGo.length === 1
    ? formatMonthLabel(draftBulanGo[0])
    : `${draftBulanGo.length} Bulan Dipilih`;

  return (
    <div className="space-y-4">
      <LoadingModal
        isOpen={loading || authLoading}
        title="Memuat Dashboard Breakdown"
        subtitle="Mengelompokkan performa berdasarkan Tipe Toko, Domain, Investasi, dan Modis..."
      />

      {/* CARD 1: Header Card Terpisah */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <h1 className="text-lg md:text-xl font-bold text-slate-900">
          Dashboard — Breakdown
        </h1>
        <p className="text-xs md:text-sm text-slate-500 mt-1">
          Breakdown pencapaian SPD terhadap SPDRAB New Store Reguler berdasarkan Tipe Toko, Domain, Investasi, dan Modis.
        </p>
      </div>

      {/* CARD 2: Filter & Filter Aktif dalam 1 Container */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <div className="flex flex-wrap items-end gap-3">
          {/* Bulan GO */}
          <div ref={dropdownRef} className="relative flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Bulan GO
            </label>
            <button
              type="button"
              onClick={() => setDropdownOpen((o) => !o)}
              className="h-9 min-w-52.5 flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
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
              <div className="absolute left-0 top-full mt-1.5 z-30 w-64 max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                <button
                  type="button"
                  onClick={selectAllDraftBulanGo}
                  className={`w-full flex items-center justify-between px-3 py-1.5 text-xs font-semibold rounded-lg mb-1 cursor-pointer ${
                    draftAllBulanGo
                      ? 'bg-blue-50 text-brand-blue'
                      : 'text-brand-blue hover:bg-blue-50'
                  }`}
                >
                  <span>Tampilkan Semua (ALL)</span>
                  {draftAllBulanGo && <Check className="w-3.5 h-3.5 text-brand-blue" />}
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
                      {checked && <Check className="w-3.5 h-3.5 text-brand-blue" />}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Periode SPD */}
          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Periode SPD
            </label>
            <select
              value={draftPeriode}
              onChange={(e) => setDraftPeriode(e.target.value)}
              className="h-9 min-w-36.25 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
            >
              {(data?.periode_options || []).map((p) => (
                <option key={p} value={p}>
                  {formatMonthLabel(p)}
                </option>
              ))}
            </select>
          </div>

          {/* Filter RBAC Cascading: SM > RLM > LOCAM > CAB */}
          {visibleFilters.sm && (
            <div className="flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                SM
              </label>
              <select
                value={draftSm}
                onChange={(e) => {
                  setDraftSm(e.target.value);
                  setDraftRlm('');
                  setDraftLocam('');
                  setDraftCabang('');
                }}
                className="h-9 min-w-33.75 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
              >
                <option value="">Semua SM</option>
                {hierarchyOptions.sm.map((val) => (
                  <option key={val} value={val}>
                    {val}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters.rlm && (
            <div className="flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                RLM
              </label>
              <select
                value={draftRlm}
                onChange={(e) => {
                  setDraftRlm(e.target.value);
                  setDraftLocam('');
                  setDraftCabang('');
                }}
                className="h-9 min-w-33.75 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
              >
                <option value="">Semua RLM</option>
                {hierarchyOptions.rlm.map((val) => (
                  <option key={val} value={val}>
                    {val}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters.locam && (
            <div className="flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                LOCAM
              </label>
              <select
                value={draftLocam}
                onChange={(e) => {
                  setDraftLocam(e.target.value);
                  setDraftCabang('');
                }}
                className="h-9 min-w-33.75 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
              >
                <option value="">Semua LOCAM</option>
                {hierarchyOptions.locam.map((val) => (
                  <option key={val} value={val}>
                    {val}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters.cabang && (
            <div className="flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                CAB
              </label>
              <select
                value={draftCabang}
                onChange={(e) => setDraftCabang(e.target.value)}
                className="h-9 min-w-33.75 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
              >
                <option value="">Semua CAB</option>
                {hierarchyOptions.cabang.map((val) => (
                  <option key={val} value={val}>
                    {val}
                  </option>
                ))}
              </select>
            </div>
          )}

          <button
            type="button"
            onClick={handleApplyFilter}
            className="h-9 inline-flex items-center gap-1.5 rounded-lg bg-brand-blue px-4 text-xs font-semibold text-white hover:bg-[#005291] shadow-xs transition-colors cursor-pointer"
          >
            <Filter className="w-3.5 h-3.5" />
            Filter
          </button>
        </div>

        {/* Filter Aktif Chips di dalam Card Container yang sama */}
        <div className="flex flex-wrap items-center gap-1.5 mt-3.5 pt-3 border-t border-slate-100">
          <span className="text-xs font-semibold text-slate-500 mr-1">Filter Aktif:</span>
          {data?.active_periode_spd && (
            <span className="inline-flex items-center rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              Periode SPD: {formatMonthLabel(data.active_periode_spd)}
            </span>
          )}
          {appliedAllBulanGo ? (
            <span className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800">
              Bulan GO: Semua Bulan (ALL)
            </span>
          ) : appliedBulanGo.length > 0 ? (
            appliedBulanGo.map((b) => (
              <span
                key={b}
                className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800"
              >
                {formatMonthLabel(b)}
              </span>
            ))
          ) : (
            <span className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800">
              Bulan GO: Semua Bulan (ALL)
            </span>
          )}
          {appliedSm && (
            <span className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
              SM: {appliedSm}
            </span>
          )}
          {appliedRlm && (
            <span className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
              RLM: {appliedRlm}
            </span>
          )}
          {appliedLocam && (
            <span className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
              LOCAM: {appliedLocam}
            </span>
          )}
          {appliedCabang && (
            <span className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800">
              CAB: {appliedCabang}
            </span>
          )}
        </div>
      </div>

      {/* CARD 3: Tab Section Tersendiri & Responsive (Tanpa Subtitle) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-3">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-2.5">
          {tabs.map((tab) => {
            const isSelected = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                onClick={() => setActiveTab(tab.key)}
                className={`w-full flex items-center justify-center lg:justify-start gap-2.5 rounded-lg border px-3.5 py-2.5 text-left transition-all cursor-pointer ${
                  isSelected
                    ? 'bg-brand-blue border-brand-blue text-white shadow-xs'
                    : 'bg-slate-50/70 border-slate-200 text-slate-700 hover:bg-blue-50/60 hover:border-blue-200'
                }`}
              >
                <div
                  className={`p-1.5 rounded-md shrink-0 ${
                    isSelected
                      ? 'bg-white/15 text-white'
                      : 'bg-white border border-slate-200 text-brand-blue'
                  }`}
                >
                  {tab.icon}
                </div>
                <span className="text-xs md:text-sm font-bold truncate">
                  {tab.label}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Konten Tab Aktif */}
      {activeTab === 'store_type' &&
        renderBreakdownTable(
          'store_type',
          'Breakdown Berdasarkan Tipe Toko',
          'TIPE TOKO',
          data?.by_store_type
        )}

      {activeTab === 'domain' &&
        renderBreakdownTable(
          'domain',
          'Breakdown Berdasarkan Domain',
          'DOMAIN',
          data?.by_domain
        )}

      {activeTab === 'investasi' && (
        <div className="space-y-4">
          {investasiTables.length > 0 ? (
            investasiTables.map((tbl, idx) => (
              <React.Fragment key={tbl.level || idx}>
                {renderBreakdownTable(
                  'investasi',
                  tbl.level
                    ? `Breakdown Investasi by ${tbl.level === 'CABANG' ? 'Cabang' : tbl.level}`
                    : 'Breakdown Berdasarkan Investasi',
                  tbl.level || 'ENTITAS',
                  tbl
                )}
              </React.Fragment>
            ))
          ) : (
            renderBreakdownTable(
              'investasi',
              'Breakdown Berdasarkan Investasi',
              'ENTITAS',
              undefined
            )
          )}
        </div>
      )}

      {activeTab === 'modis' &&
        renderBreakdownTable(
          'modis',
          'Breakdown Berdasarkan Modis',
          'MODIS',
          data?.by_modis,
          { hideTotalRow: true }
        )}
    </div>
  );
};

export default BreakdownPage;
