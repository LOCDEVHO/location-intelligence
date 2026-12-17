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
  // Metrik baru Tab Investasi
  pnl_over?: number | null;
  pnl_over_sum?: number | null;
  pnl_under?: number | null;
  pnl_under_sum?: number | null;
  total_pnl?: number | null;
  avg_payback?: number | null;
  avg_spdrab?: number | null;
  avg_spd_act?: number | null;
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
  merged_spd_options?: Array<{ value: string; label: string; source?: string }>;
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

const formatNumberEn = (val: number | null | undefined, maxDecimals = 0) => {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return '-';
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: maxDecimals,
    maximumFractionDigits: maxDecimals,
  }).format(Number(val));
};

const formatAccounting = (val: number | null | undefined) => {
  if (val === null || val === undefined || Number.isNaN(Number(val))) {
    return { text: '-', isNegative: false };
  }
  const num = Number(val);
  const absFormatted = new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 0,
  }).format(Math.abs(Math.round(num)));
  if (num < 0) {
    return { text: `(${absFormatted})`, isNegative: true };
  }
  return { text: absFormatted, isNegative: false };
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
  const [draftInvestasiRange, setDraftInvestasiRange] = useState<string>('OVERALL');
  const [appliedInvestasiRange, setAppliedInvestasiRange] = useState<string>('OVERALL');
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
      investasiRange?: string;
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
        if (opts?.investasiRange && opts.investasiRange !== 'OVERALL') {
          params.append('investasi_range', opts.investasiRange);
        }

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
        const nextInvRange = opts?.investasiRange ?? 'OVERALL';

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
        setDraftInvestasiRange(nextInvRange);
        setAppliedInvestasiRange(nextInvRange);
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

  // Visibilitas & opsi filter hierarki RBAC (SM > RLM > LOCAM > CAB)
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
      investasiRange: draftInvestasiRange,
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
    if (tab === 'investasi' && appliedInvestasiRange && appliedInvestasiRange !== 'OVERALL') {
      params.set('investasi_range', appliedInvestasiRange);
    }

    if (opts?.status) {
      params.set('status', opts.status);
    }
    if (opts?.underBucket) {
      params.set('status', 'UNDER');
      params.set('under_bucket', opts.underBucket);
    }

    navigate(`/dashboard/drilldown?${params.toString()}`);
  };

  const renderClickableCountCell = (
    tab: TabKey,
    val: number | string | undefined,
    row: BreakdownRow,
    isTotalRow: boolean,
    opts: DrilldownClickOptions,
    baseClassName: string,
    inlineStyle?: React.CSSProperties,
    cellKey?: string
  ) => {
    const numericVal = parseNumericCell(val);
    const isClickable = numericVal > 0;
    return (
      <td
        key={cellKey}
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
          isClickable
            ? 'hover:brightness-95 cursor-pointer'
            : ''
        }`}
      >
        {val ?? '-'}
      </td>
    );
  };

  const renderPnlCell = (val: number | null | undefined, extraClass = '') => {
    const { text, isNegative } = formatAccounting(val);
    return (
      <td
        className={`px-3 py-2 text-right font-mono border-r border-slate-200 ${
          isNegative ? 'text-red-600 font-semibold' : 'text-slate-800'
        } ${extraClass}`}
      >
        {text}
      </td>
    );
  };

  // Tabel Khusus Tab 3: Investasi
  const renderInvestasiTable = (
    tableTitle: string,
    section?: BreakdownSectionData
  ) => {
    const rows = section?.rows || [];
    const total = section?.total || null;
    const roleHeader = section?.level || 'ROLE';
    const hierarchyCols =
      section?.hierarchy_cols && section.hierarchy_cols.length > 0
        ? section.hierarchy_cols
        : null;
    const leadingColCount = hierarchyCols ? hierarchyCols.length : 1;
    // leadingColCount + 4 (Jumlah Toko) + 6 (Proporsional Under) + 1 (%Over) + 3 (Payback, SPD RAB, SPD ACT)
    const totalColSpan = leadingColCount + 16;

    return (
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
            {tableTitle}
          </h2>
          <span className="text-xs font-semibold text-slate-500">
            {section?.row_count ?? rows.length} Entitas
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
                    className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left font-bold border-r border-slate-200 min-w-35"
                  >
                    {roleHeader}
                  </th>
                )}

                <th
                  colSpan={6}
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
                  className="px-3 py-2 text-center align-middle font-bold border-r border-slate-200 bg-emerald-50/70 text-emerald-900"
                >
                  % OVER
                </th>
                <th
                  rowSpan={2}
                  className="px-3 py-2 text-center align-middle font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                >
                  PAYBACK
                </th>
                <th
                  rowSpan={2}
                  className="px-3 py-2 text-center align-middle font-bold border-r border-slate-200 bg-indigo-50/70 text-indigo-900"
                >
                  SPD RAB
                </th>
                <th
                  rowSpan={2}
                  className="px-3 py-2 text-right font-bold bg-indigo-50/70 text-indigo-900"
                >
                  SPD ACT
                </th>
              </tr>
              <tr className="bg-slate-50 text-slate-600 border-b border-slate-300">
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 text-emerald-700">
                  SPD OVER
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 text-emerald-800">
                  (Σ) PNL OVER
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 text-red-700">
                  SPD UNDER
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 text-red-800">
                  (Σ) PNL UNDER
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 whitespace-nowrap">
                  Total Toko
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 whitespace-nowrap">
                  Total PNL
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
                  const pnlOverVal = row.pnl_over ?? row.pnl_over_sum ?? null;
                  const pnlUnderVal = row.pnl_under ?? row.pnl_under_sum ?? null;

                  return (
                    <tr
                      key={rowKey}
                      onClick={
                        clickable
                          ? () => navigateToDrilldown('investasi', row, false)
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

                      {renderClickableCountCell(
                        'investasi',
                        row.over,
                        row,
                        false,
                        { status: 'OVER' },
                        'px-3 py-2 text-right font-semibold text-emerald-700 border-r border-slate-200'
                      )}
                      {renderPnlCell(pnlOverVal)}

                      {renderClickableCountCell(
                        'investasi',
                        row.under,
                        row,
                        false,
                        { status: 'UNDER' },
                        'px-3 py-2 text-right font-semibold text-red-600 border-r border-slate-200'
                      )}
                      {renderPnlCell(pnlUnderVal)}
                      {renderClickableCountCell(
                        'investasi',
                        row.total,
                        row,
                        false,
                        {},
                        'px-3 py-2 text-center font-semibold text-slate-900 border-r border-slate-200'
                      )}
                      {renderPnlCell(
                        row.total_pnl ?? ((pnlOverVal ?? 0) + (pnlUnderVal ?? 0)),
                        'font-semibold'
                      )}

                      {BUCKET_COLUMNS.map((b) =>
                        renderClickableCountCell(
                          'investasi',
                          row[b.key],
                          row,
                          false,
                          { underBucket: b.bucket },
                          'px-2.5 py-2 text-center font-semibold text-slate-900 border-r border-slate-200')
                      )}

                      <td className="px-3 py-2 text-right font-bold text-slate-900 border-r border-slate-200 bg-slate-50/50">
                        {row.pct_over}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {row.avg_payback !== null && row.avg_payback !== undefined
                          ? formatNumberEn(row.avg_payback, 2)
                          : '-'}
                      </td>
                      <td className="px-3 py-2 text-right font-mono text-slate-800 border-r border-slate-200">
                        {formatNumberEn(row.avg_spdrab, 0)}
                      </td>
                      <td className="px-3 py-2 text-right font-mono font-semibold text-slate-900">
                        {formatNumberEn(row.avg_spd_act, 0)}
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
                      ? () => navigateToDrilldown('investasi', total, true)
                      : undefined
                  }
                  className={`bg-slate-100 font-bold text-slate-900 border-t-2 border-slate-300 ${
                    (total.total || 0) > 0 ? 'hover:bg-blue-50/70 cursor-pointer' : ''
                  }`}
                >
                  <td
                    colSpan={leadingColCount}
                    className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left border-r border-slate-200"
                  >
                    {total.label || 'TOTAL'}
                  </td>

                  {renderClickableCountCell(
                    'investasi',
                    total.over,
                    total,
                    true,
                    { status: 'OVER' },
                    'px-3 py-2 text-right text-emerald-700 border-r border-slate-200'
                  )}
                  {renderPnlCell(total.pnl_over ?? total.pnl_over_sum ?? null, 'font-bold')}

                  {renderClickableCountCell(
                    'investasi',
                    total.under,
                    total,
                    true,
                    { status: 'UNDER' },
                    'px-3 py-2 text-right text-red-700 border-r border-slate-200'
                  )}
                  {renderPnlCell(total.pnl_under ?? total.pnl_under_sum ?? null, 'font-bold')}
                  {renderClickableCountCell(
                    'investasi',
                    total.total,
                    total,
                    true,
                    {},
                    'px-3 py-2 text-center font-bold text-slate-900 border-r border-slate-200'
                  )}
                  {renderPnlCell(
                    total.total_pnl ?? ((total.pnl_over ?? total.pnl_over_sum ?? 0) + (total.pnl_under ?? total.pnl_under_sum ?? 0)),
                    'font-bold'
                  )}

                  {BUCKET_COLUMNS.map((b) =>
                    renderClickableCountCell(
                      'investasi',
                      total[b.key],
                      total,
                      true,
                      { underBucket: b.bucket },
                      'px-2.5 py-2 text-center font-bold text-slate-900 border-r border-slate-200')
                  )}

                  <td className="px-3 py-2 text-right border-r border-slate-200 bg-emerald-50/70 text-emerald-900">
                    {total.pct_over}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-slate-900 border-r border-slate-200">
                    {total.avg_payback !== null && total.avg_payback !== undefined
                      ? formatNumberEn(total.avg_payback, 2)
                      : '-'}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-slate-900 border-r border-slate-200">
                    {formatNumberEn(total.avg_spdrab, 0)}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-slate-900">
                    {formatNumberEn(total.avg_spd_act, 0)}
                  </td>
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      </div>
    );
  };

  // Tabel Standar untuk Tab 1 (Tipe Toko), 2 (Domain), 4 (Modis)
  const renderBreakdownTable = (
    tab: TabKey,
    tableTitle: string,
    dimensionHeader: string,
    section?: BreakdownSectionData,
    options?: { hideTotalRow?: boolean }
  ) => {
    const rows = section?.rows || [];
    const total = options?.hideTotalRow ? null : section?.total || null;
    const totalColSpan = 11;

    return (
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
            {tableTitle}
          </h2>
          <span className="text-xs font-semibold text-slate-500">
            {section?.row_count ?? rows.length} Kategori
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse whitespace-nowrap">
            <thead>
              <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                <th
                  rowSpan={2}
                  className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left font-bold border-r border-slate-200 min-w-41.25"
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
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 text-emerald-700">
                  OVER
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-semibold border-r border-slate-200 text-red-700">
                  UNDER
                </th>
                <th className="px-3 py-1.5 text-center align-middle font-bold border-r border-slate-200 text-slate-900">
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
                  return (
                    <tr
                      key={`${row.label || 'ROW'}-${rIdx}`}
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
                      <td
                        className={`sticky left-0 z-10 bg-white px-3.5 py-2 font-bold border-r border-slate-200 ${
                          !clickable ? 'text-slate-500' : 'text-slate-800'
                        }`}
                      >
                        {row.label || '-'}
                      </td>

                      {renderClickableCountCell(
                        tab,
                        row.over,
                        row,
                        false,
                        { status: 'OVER' },
                        'px-3 py-2 text-right font-semibold text-emerald-700 border-r border-slate-200'
                      )}
                      {renderClickableCountCell(
                        tab,
                        row.under,
                        row,
                        false,
                        { status: 'UNDER' },
                        'px-3 py-2 text-right font-semibold text-red-600 border-r border-slate-200'
                      )}
                      {renderClickableCountCell(
                        tab,
                        row.total,
                        row,
                        false,
                        {},
                        'px-3 py-2 text-right font-bold text-slate-900 border-r border-slate-200'
                      )}

                      {BUCKET_COLUMNS.map((b) =>
                        renderClickableCountCell(
                          tab,
                          row[b.key],
                          row,
                          false,
                          { underBucket: b.bucket },
                          'px-2.5 py-2 text-center font-semibold text-slate-900 border-r border-slate-200')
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
                  <td className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2 text-left border-r border-slate-200">
                    {total.label || 'TOTAL'}
                  </td>

                  {renderClickableCountCell(
                    tab,
                    total.over,
                    total,
                    true,
                    { status: 'OVER' },
                    'px-3 py-2 text-right text-emerald-700 border-r border-slate-200'
                  )}
                  {renderClickableCountCell(
                    tab,
                    total.under,
                    total,
                    true,
                    { status: 'UNDER' },
                    'px-3 py-2 text-right text-red-700 border-r border-slate-200'
                  )}
                  {renderClickableCountCell(
                    tab,
                    total.total,
                    total,
                    true,
                    {},
                    'px-3 py-2 text-right border-r border-slate-200'
                  )}

                  {BUCKET_COLUMNS.map((b) =>
                    renderClickableCountCell(
                      tab,
                      total[b.key],
                      total,
                      true,
                      { underBucket: b.bucket },
                      'px-2.5 py-2 text-center font-bold text-slate-900 border-r border-slate-200')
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

      {/* 1. HEADER */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <h1 className="text-lg md:text-xl font-bold text-slate-900">
          Dashboard — Breakdown
        </h1>
        <p className="text-xs md:text-sm text-slate-500 mt-1">
          Breakdown pencapaian SPD terhadap SPDRAB New Store Reguler berdasarkan Tipe Toko, Domain, Investasi, dan Modis.
        </p>
      </div>

      {/* 2. TAB */}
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

      {/* 3. FILTER (4 Row, 3 Grid) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          {/* ROW 1: Bulan GO (1) | Periode SPD (1) | Cabang (1) */}
          <div ref={dropdownRef} className="relative flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Bulan GO
            </label>
            <button
              type="button"
              onClick={() => setDropdownOpen((o) => !o)}
              className="h-9 w-full flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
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
              <div className="absolute left-0 top-full mt-1.5 z-30 w-full min-w-55 max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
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

          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Periode SPD {activeTab === 'modis' ? '(Monthly Only)' : ''}
            </label>
            <select
              value={draftPeriode}
              onChange={(e) => setDraftPeriode(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
            >
              {activeTab !== 'modis' && data?.merged_spd_options && data.merged_spd_options.length > 0
                ? data.merged_spd_options.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))
                : (data?.periode_options || []).map((p) => (
                    <option key={p} value={p}>
                      {formatMonthLabel(p)}
                    </option>
                  ))}
            </select>
          </div>

          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Cabang
            </label>
            <select
              value={draftCabang}
              disabled={!visibleFilters.cabang}
              onChange={(e) => setDraftCabang(e.target.value)}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none disabled:bg-slate-100 disabled:text-slate-400 cursor-pointer"
            >
              <option value="">Semua Cabang</option>
              {hierarchyOptions.cabang.map((val) => (
                <option key={val} value={val}>
                  {val}
                </option>
              ))}
            </select>
          </div>

          {/* ROW 2: SM (1) | RLM (1) | LOCAM (1) */}
          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              SM
            </label>
            <select
              value={draftSm}
              disabled={!visibleFilters.sm}
              onChange={(e) => {
                setDraftSm(e.target.value);
                setDraftRlm('');
                setDraftLocam('');
                setDraftCabang('');
              }}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none disabled:bg-slate-100 disabled:text-slate-400 cursor-pointer"
            >
              <option value="">Semua SM</option>
              {hierarchyOptions.sm.map((val) => (
                <option key={val} value={val}>
                  {val}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              RLM
            </label>
            <select
              value={draftRlm}
              disabled={!visibleFilters.rlm}
              onChange={(e) => {
                setDraftRlm(e.target.value);
                setDraftLocam('');
                setDraftCabang('');
              }}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none disabled:bg-slate-100 disabled:text-slate-400 cursor-pointer"
            >
              <option value="">Semua RLM</option>
              {hierarchyOptions.rlm.map((val) => (
                <option key={val} value={val}>
                  {val}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              LOCAM
            </label>
            <select
              value={draftLocam}
              disabled={!visibleFilters.locam}
              onChange={(e) => {
                setDraftLocam(e.target.value);
                setDraftCabang('');
              }}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none disabled:bg-slate-100 disabled:text-slate-400 cursor-pointer"
            >
              <option value="">Semua LOCAM</option>
              {hierarchyOptions.locam.map((val) => (
                <option key={val} value={val}>
                  {val}
                </option>
              ))}
            </select>
          </div>

          {/* ROW 3: Range Investasi (khusus Tab Investasi) | Kosong | Button Filter */}
          {activeTab === 'investasi' ? (
            <>
              <div className="flex flex-col">
                <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                  Range Investasi
                </label>
                <select
                  value={draftInvestasiRange}
                  onChange={(e) => setDraftInvestasiRange(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-blue focus:outline-none cursor-pointer"
                >
                  <option value="OVERALL">OVERALL</option>
                  <option value="UNDER 2M">UNDER 2M (&lt; Rp 2 M)</option>
                  <option value="2M s/d 2.5M">2M s/d 2.5M</option>
                  <option value="2.5M s/d 3M">2.5M s/d 3M</option>
                  <option value="UPPER 3M">UPPER 3M (&gt; Rp 3 M)</option>
                </select>
              </div>
              <div className="hidden md:block" />
            </>
          ) : (
            <div className="hidden md:block md:col-span-2" />
          )}
          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleApplyFilter}
              className="h-9 w-full md:w-auto min-w-30 inline-flex items-center justify-center gap-1.5 rounded-lg bg-brand-blue px-4 text-xs font-semibold text-white hover:bg-[#005291] shadow-xs transition-colors cursor-pointer"
            >
              <Filter className="w-3.5 h-3.5" />
              Filter
            </button>
          </div>

          {/* ROW 4: Filter Aktif Chips */}
          <div className="md:col-span-3 flex flex-wrap items-center gap-1.5 pt-3 border-t border-slate-100">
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
                {renderInvestasiTable(
                  tbl.level
                    ? `Breakdown Investasi by ${tbl.level === 'CABANG' ? 'Cabang' : tbl.level}`
                    : 'Breakdown Berdasarkan Investasi',
                  tbl
                )}
              </React.Fragment>
            ))
          ) : (
            renderInvestasiTable('Breakdown Berdasarkan Investasi', undefined)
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
