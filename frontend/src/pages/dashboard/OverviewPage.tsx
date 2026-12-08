import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Check,
  ChevronRight,
  ExternalLink,
  Filter,
  Search,
  Store,
  X,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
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

export interface DrilldownStoreItem {
  kdtk: string;
  store_name: string;
  branch_id: string;
  sm: string;
  rlm: string;
  locam: string;
  store_format?: string;
  store_type: string;
  domain: string;
  tglbuka: string | null;
  spdrab: number;
  spd: number;
  achievement_pct: number;
  pct_under: number;
  under_bucket?: string | null;
  status: 'OVER' | 'UNDER' | 'NOT OPENED';
}

interface DrilldownStoreListResponse {
  active_periode_spd: string | null;
  row_count: number;
  rows: DrilldownStoreItem[];
}

interface SelectedEntityContext {
  level: 'SM' | 'RLM' | 'LOCAM' | 'CABANG';
  label: string;
  sm?: string;
  rlm?: string;
  locam?: string;
  cabang?: string;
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

const formatNumberId = (val: number | null | undefined) => {
  if (val === null || val === undefined) return '-';
  return new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }).format(val);
};

const getUnderBucketLabel = (pctUnder: number): 'A' | 'B' | 'C' | 'D' | 'E' | 'F' => {
  if (pctUnder <= 10) return 'A';
  if (pctUnder <= 20) return 'B';
  if (pctUnder <= 30) return 'C';
  if (pctUnder <= 40) return 'D';
  if (pctUnder <= 50) return 'E';
  return 'F';
};

export const OverviewPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState<OverviewResponse | null>(null);

  const [draftPeriode, setDraftPeriode] = useState<string>('');
  const [draftBulanGo, setDraftBulanGo] = useState<string[]>([]);
  const [draftAllBulanGo, setDraftAllBulanGo] = useState<boolean>(false);

  const [appliedBulanGo, setAppliedBulanGo] = useState<string[]>([]);
  const [appliedAllBulanGo, setAppliedAllBulanGo] = useState<boolean>(false);

  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // State untuk Row-Click Entity Drilldown Panel
  const [selectedEntity, setSelectedEntity] = useState<SelectedEntityContext | null>(null);
  const [entityStores, setEntityStores] = useState<DrilldownStoreItem[]>([]);
  const [loadingStores, setLoadingStores] = useState<boolean>(false);
  const [storeError, setStoreError] = useState<string | null>(null);
  const [storeSearch, setStoreSearch] = useState<string>('');

  const dropdownRef = useRef<HTMLDivElement | null>(null);
  const detailPanelRef = useRef<HTMLDivElement | null>(null);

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

  const fetchOverview = useCallback(
    async (periodeParam?: string, bulanGoParam?: string[], isAllBulanGo?: boolean) => {
      setLoading(true);
      setError(null);
      setSelectedEntity(null);
      setEntityStores([]);
      setStoreError(null);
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

        const queryString = params.toString();
        const url = `/dashboard/overview/${queryString ? `?${queryString}` : ''}`;
        const res = await apiClient.get<OverviewResponse>(url);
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
          setError(err?.response?.data?.detail || 'Gagal memuat data Dashboard Overview.');
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!authLoading && user) {
      fetchOverview();
    }
  }, [authLoading, user, fetchOverview]);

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
    fetchOverview(draftPeriode, draftBulanGo, draftAllBulanGo);
  };

  const buildEntityQueryParams = (ctx: SelectedEntityContext) => {
    const params = new URLSearchParams();
    params.set('source', 'overview');
    params.set('return_to', '/dashboard/overview');
    if (data?.active_periode_spd) {
      params.set('periode_spd', data.active_periode_spd);
    }
    if (appliedAllBulanGo) {
      params.append('bulan_go', 'ALL');
    } else {
      appliedBulanGo.forEach((b) => params.append('bulan_go', b));
    }
    if (ctx.sm) params.append('sm', ctx.sm);
    if (ctx.rlm) params.append('rlm', ctx.rlm);
    if (ctx.locam) params.append('locam', ctx.locam);
    if (ctx.cabang) params.append('cabang', ctx.cabang);
    return params;
  };

  const handleRowClick = async (level: OverviewLevelTable['level'], row: OverviewRow) => {
    if (!row.total || row.total <= 0) return;

    const entityName = row[level] || '-';
    const ctx: SelectedEntityContext = {
      level,
      label: `${level}: ${entityName}`,
      ...(row.SM && row.SM !== '-' ? { sm: row.SM } : {}),
      ...(row.RLM && row.RLM !== '-' ? { rlm: row.RLM } : {}),
      ...(row.LOCAM && row.LOCAM !== '-' ? { locam: row.LOCAM } : {}),
      ...(row.CABANG && row.CABANG !== '-' ? { cabang: row.CABANG } : {}),
    };

    setSelectedEntity(ctx);
    setStoreSearch('');
    setLoadingStores(true);
    setStoreError(null);

    setTimeout(() => {
      detailPanelRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }, 80);

    try {
      const params = buildEntityQueryParams(ctx);
      const res = await apiClient.get<DrilldownStoreListResponse>(
        `/dashboard/drilldown-stores/?${params.toString()}`
      );
      setEntityStores(res.data.rows || []);
    } catch (err: any) {
      setStoreError(err?.response?.data?.detail || 'Gagal memuat daftar toko untuk entitas terpilih.');
      setEntityStores([]);
    } finally {
      setLoadingStores(false);
    }
  };

  const openFullDrilldownPage = () => {
    if (!selectedEntity) return;
    const params = buildEntityQueryParams(selectedEntity);
    navigate(`/dashboard/drilldown?${params.toString()}`);
  };

  const filteredEntityStores = useMemo(() => {
    const q = storeSearch.trim().toLowerCase();
    if (!q) return entityStores;
    return entityStores.filter(
      (s) =>
        s.kdtk.toLowerCase().includes(q) ||
        s.store_name.toLowerCase().includes(q) ||
        s.branch_id.toLowerCase().includes(q) ||
        (s.domain || '').toLowerCase().includes(q)
    );
  }, [entityStores, storeSearch]);

  const isRowSelected = (level: OverviewLevelTable['level'], row: OverviewRow) => {
    if (!selectedEntity || selectedEntity.level !== level) return false;
    return selectedEntity.label === `${level}: ${row[level] || '-'}`;
  };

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
        title="Memuat Dashboard Overview"
        subtitle="Menghitung ringkasan performa new store reguler per level hierarki..."
      />

      {/* CARD 1: Header Card */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <h1 className="text-lg md:text-xl font-bold text-slate-900">
          Dashboard — Overview
        </h1>
        <p className="text-xs md:text-sm text-slate-500 mt-1">
          Monitoring pencapaian SPD terhadap SPDRAB New Store Reguler berjenjang per level hierarki. Klik baris entitas pada tabel untuk melihat daftar toko.
        </p>
      </div>

      {/* CARD 2: Filter Card */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <div className="flex flex-wrap items-end gap-3">
          <div ref={dropdownRef} className="relative flex flex-col">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Bulan GO
            </label>
            <button
              type="button"
              onClick={() => setDropdownOpen((o) => !o)}
              className="h-9 min-w-[225px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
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
              className="h-9 min-w-[155px] rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none cursor-pointer"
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

      {/* CARD 3: Filter Aktif Card */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-3 flex flex-wrap items-center gap-2">
        <span className="text-xs font-semibold text-slate-500 mr-1">Filter Aktif:</span>
        {data?.active_periode_spd && (
          <span className="inline-flex items-center rounded-full bg-slate-100 border border-slate-200 px-3 py-0.5 text-xs font-semibold text-slate-700">
            Periode SPD: {formatMonthLabel(data.active_periode_spd)}
          </span>
        )}
        {appliedAllBulanGo ? (
          <span className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-3 py-0.5 text-xs font-semibold text-blue-800">
            Bulan GO: Semua Bulan (ALL)
          </span>
        ) : appliedBulanGo.length > 0 ? (
          appliedBulanGo.map((b) => (
            <span
              key={b}
              className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-3 py-0.5 text-xs font-semibold text-blue-800"
            >
              Bulan GO: {formatMonthLabel(b)}
            </span>
          ))
        ) : (
          <span className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-3 py-0.5 text-xs font-semibold text-blue-800">
            Bulan GO: Semua Bulan (ALL)
          </span>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Cascading Level Tables (Row-Click Only, Tanpa Drilldown Per Angka) */}
      {(data?.tables || []).map((tbl) => (
        <div
          key={tbl.level}
          className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden"
        >
          <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                Performance by {tbl.level === 'CABANG' ? 'Cabang' : tbl.level}
              </h2>
              <span className="hidden sm:inline text-[11px] text-slate-400 font-medium">
                (Klik baris untuk lihat daftar toko)
              </span>
            </div>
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
                {tbl.rows.map((row, rIdx) => {
                  const clickable = row.total > 0;
                  const active = isRowSelected(tbl.level, row);
                  return (
                    <tr
                      key={`${tbl.level}-${rIdx}`}
                      onClick={clickable ? () => handleRowClick(tbl.level, row) : undefined}
                      title={
                        clickable
                          ? `Klik untuk menampilkan ${row.total} toko di bawah ${tbl.level} ${row[tbl.level] || ''}`
                          : 'Tidak ada toko baru pada filter ini'
                      }
                      className={`transition-colors ${
                        !clickable
                          ? 'bg-slate-50/60 text-slate-400 cursor-default'
                          : active
                          ? 'bg-blue-100/80 ring-1 ring-inset ring-[#0066B3] cursor-pointer'
                          : 'hover:bg-blue-50/70 cursor-pointer'
                      }`}
                    >
                      {tbl.hierarchy_cols.map((col, cIdx) => (
                        <td
                          key={col}
                          className={`px-3 py-2 font-semibold border-r border-slate-200 ${
                            !clickable ? 'text-slate-500' : 'text-slate-800'
                          } ${
                            cIdx === 0
                              ? `sticky left-0 z-10 ${active ? 'bg-blue-100' : 'bg-white'}`
                              : ''
                          }`}
                        >
                          <span className="inline-flex items-center gap-1">
                            {row[col]}
                            {clickable && col === tbl.level && (
                              <ChevronRight className="w-3.5 h-3.5 text-[#0066B3] inline" />
                            )}
                          </span>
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
                  );
                })}
              </tbody>
              <tfoot>
                <tr className="bg-slate-100 font-bold text-slate-900 border-t-2 border-slate-300">
                  <td
                    colSpan={tbl.hierarchy_cols.length}
                    className="sticky left-0 z-10 bg-slate-100 px-3 py-2 text-left border-r border-slate-200"
                  >
                    TOTAL {tbl.level === 'CABANG' ? 'CABANG' : tbl.level}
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
                  <td style={UNDER_BUCKET_STYLES.A} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                    {tbl.total.u_0_10}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.B} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                    {tbl.total.u_10_20}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.C} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                    {tbl.total.u_20_30}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.D} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                    {tbl.total.u_30_40}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.E} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
                    {tbl.total.u_40_50}
                  </td>
                  <td style={UNDER_BUCKET_STYLES.F} className="px-2.5 py-2 text-center font-bold border-r border-slate-200">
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

      {/* PANEL DETAIL TOKO (8 KOLOM WAJIB SAAT BARIS DIKLIK) */}
      {selectedEntity && (
        <div
          ref={detailPanelRef}
          className="bg-white rounded-xl border-2 border-[#0066B3]/30 shadow-md overflow-hidden"
        >
          <div className="px-4 py-3.5 border-b border-slate-200 bg-blue-50/60 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Store className="w-5 h-5 text-[#0066B3] shrink-0" />
              <div>
                <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wide">
                  Daftar Toko Baru — {selectedEntity.label} ({filteredEntityStores.length} Toko)
                </h3>
                <p className="text-xs text-slate-600">
                  Periode SPD: {data?.active_periode_spd ? formatMonthLabel(data.active_periode_spd) : '-'}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={storeSearch}
                  onChange={(e) => setStoreSearch(e.target.value)}
                  placeholder="Cari KDTK / Nama Toko..."
                  className="h-8 w-52 rounded-lg border border-slate-300 bg-white pl-8 pr-2.5 text-xs font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
                />
              </div>

              <button
                type="button"
                onClick={openFullDrilldownPage}
                className="h-8 inline-flex items-center gap-1 rounded-lg border border-[#0066B3] bg-white px-3 text-xs font-semibold text-[#0066B3] hover:bg-blue-50 cursor-pointer"
              >
                <span>Buka Halaman Penuh</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </button>

              <button
                type="button"
                onClick={() => setSelectedEntity(null)}
                className="h-8 inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-semibold text-slate-600 hover:bg-slate-100 cursor-pointer"
                title="Tutup panel daftar toko"
              >
                <X className="w-3.5 h-3.5" />
                <span>Tutup</span>
              </button>
            </div>
          </div>

          {storeError && (
            <div className="p-4 text-xs text-red-700 bg-red-50 border-b border-red-200">
              {storeError}
            </div>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse whitespace-nowrap">
              <thead>
                <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                  <th className="sticky left-0 z-10 bg-slate-100 px-3 py-2.5 text-left font-bold border-r border-slate-200">
                    KDTK
                  </th>
                  <th className="px-3 py-2.5 text-left font-bold border-r border-slate-200">
                    NAMA TOKO
                  </th>
                  <th className="px-3 py-2.5 text-left font-bold border-r border-slate-200">
                    CAB(SM/RLM/LOCAM)
                  </th>
                  <th className="px-3 py-2.5 text-left font-bold border-r border-slate-200">
                    FORMAT/TIPE/DOMAIN
                  </th>
                  <th className="px-3 py-2.5 text-center font-bold border-r border-slate-200">
                    TGLGO
                  </th>
                  <th className="px-3 py-2.5 text-right font-bold border-r border-slate-200">
                    SPDRAB
                  </th>
                  <th className="px-3 py-2.5 text-right font-bold border-r border-slate-200">
                    SPDTERAKHIR/RANGE/CAT
                  </th>
                  <th className="px-3 py-2.5 text-center font-bold">
                    DETAIL
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {loadingStores ? (
                  <tr>
                    <td colSpan={8} className="px-4 py-8 text-center text-slate-500 font-medium">
                      Memuat daftar toko untuk {selectedEntity.label}...
                    </td>
                  </tr>
                ) : filteredEntityStores.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="px-4 py-8 text-center text-slate-400">
                      Tidak ada toko yang sesuai filter pencarian.
                    </td>
                  </tr>
                ) : (
                  filteredEntityStores.map((store) => {
                    const diff = (store.spd || 0) - (store.spdrab || 0);
                    const bucket =
                      store.status === 'UNDER'
                        ? store.under_bucket || getUnderBucketLabel(store.pct_under || 0)
                        : null;
                    const catLabel =
                      store.status === 'OVER'
                        ? 'OVER'
                        : store.status === 'UNDER'
                        ? `UNDER (${bucket})`
                        : 'NOT OPENED';

                    return (
                      <tr key={store.kdtk} className="hover:bg-blue-50/40 transition-colors">
                        {/* 1. KDTK */}
                        <td className="sticky left-0 z-10 bg-white px-3 py-2.5 font-mono font-bold text-[#0066B3] border-r border-slate-200">
                          {store.kdtk}
                        </td>

                        {/* 2. NAMA TOKO */}
                        <td className="px-3 py-2.5 font-semibold text-slate-800 border-r border-slate-200 max-w-[230px] truncate">
                          {store.store_name}
                        </td>

                        {/* 3. CAB(SM/RLM/LOCAM) */}
                        <td className="px-3 py-2.5 text-slate-700 border-r border-slate-200">
                          <span className="font-bold text-slate-900">{store.branch_id}</span>{' '}
                          <span className="text-slate-500">
                            ({store.sm || '-'} / {store.rlm || '-'} / {store.locam || '-'})
                          </span>
                        </td>

                        {/* 4. FORMAT/TIPE/DOMAIN */}
                        <td className="px-3 py-2.5 text-slate-700 border-r border-slate-200">
                          {store.store_format || 'REG'} / {store.store_type || '-'} /{' '}
                          {store.domain || '-'}
                        </td>

                        {/* 5. TGLGO */}
                        <td className="px-3 py-2.5 text-center font-mono text-slate-700 border-r border-slate-200">
                          {store.tglbuka || '-'}
                        </td>

                        {/* 6. SPDRAB */}
                        <td className="px-3 py-2.5 text-right font-mono text-slate-700 border-r border-slate-200">
                          {formatNumberId(store.spdrab)}
                        </td>

                        {/* 7. SPDTERAKHIR/RANGE/CAT */}
                        <td className="px-3 py-2.5 text-right border-r border-slate-200">
                          <div className="inline-flex items-center justify-end gap-2">
                            <span className="font-mono font-bold text-slate-900">
                              {formatNumberId(store.spd)}
                            </span>
                            <span
                              className={`font-mono text-[11px] font-semibold ${
                                diff > 0 ? 'text-emerald-700' : 'text-red-600'
                              }`}
                            >
                              ({diff > 0 ? '+' : ''}
                              {formatNumberId(diff)} | {store.achievement_pct.toFixed(1)}%)
                            </span>
                            <span
                              style={
                                bucket
                                  ? UNDER_BUCKET_STYLES[bucket as keyof typeof UNDER_BUCKET_STYLES]
                                  : undefined
                              }
                              className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-extrabold ${
                                store.status === 'OVER'
                                  ? 'bg-emerald-100 text-emerald-800'
                                  : store.status === 'NOT OPENED'
                                  ? 'bg-amber-100 text-amber-800'
                                  : ''
                              }`}
                            >
                              {catLabel}
                            </span>
                          </div>
                        </td>

                        {/* 8. DETAIL */}
                        <td className="px-3 py-2.5 text-center">
                          <button
                            type="button"
                            onClick={() =>
                              navigate(`/store-analysis/overview/${encodeURIComponent(store.kdtk)}`)
                            }
                            className="inline-flex items-center gap-1 rounded-md bg-[#0066B3] hover:bg-[#005291] px-2.5 py-1 text-[11px] font-bold text-white transition cursor-pointer"
                          >
                            <span>DETAIL</span>
                            <ExternalLink className="w-3 h-3" />
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default OverviewPage;
