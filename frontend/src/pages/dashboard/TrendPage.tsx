import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
  type ChartData,
  type ChartOptions,
} from 'chart.js';
import { Chart } from 'react-chartjs-2';
import { Calendar, CalendarRange, Check, Filter, Lock, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

type HierarchyLevel = 'SM' | 'RLM' | 'LOCAM' | 'CABANG';
type TrendGranularity = 'monthly' | 'weekly';

interface TrendSeriesItem {
  periode: string;
  label: string;
  kdtk_over: number;
  kdtk_under: number;
  total_opened: number;
  pct_over: number | null;
}

interface TrendTableRow {
  periode: string;
  periode_label: string;
  kdtk_over: number;
  kdtk_under: number;
  not_opened_yet: number;
  total_opened: number;
  total_toko: number;
  pct_over: string;
}

interface TrendResponse {
  granularity: TrendGranularity;
  role: string;
  username: string;
  locked_branch: string | null;
  available_filter_levels: HierarchyLevel[];
  hierarchy_options: Record<HierarchyLevel, string[]>;
  bulan_go_options: string[];
  active_bulan_go?: string[];
  is_all_bulan_go?: boolean;
  weekly_month_options: string[];
  active_periode_bulan: string[];
  target_branch_count: number;
  series: TrendSeriesItem[];
  table_rows: TrendTableRow[];
}

const formatMonthLabel = (isoDate: string) => {
  if (!isoDate) return '-';
  const d = new Date(`${isoDate}T00:00:00`);
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

export const TrendPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState<TrendGranularity>('monthly');
  const [data, setData] = useState<TrendResponse | null>(null);

  // Draft filter states
  const [draftHier, setDraftHier] = useState<Record<HierarchyLevel, string[]>>({
    SM: [],
    RLM: [],
    LOCAM: [],
    CABANG: [],
  });
  const [draftBulanGo, setDraftBulanGo] = useState<string[]>([]);
  const [draftAllBulanGo, setDraftAllBulanGo] = useState<boolean>(false);
  const [draftPeriodeBulan, setDraftPeriodeBulan] = useState<string[]>([]);

  // Applied filter states
  const [appliedHier, setAppliedHier] = useState<Record<HierarchyLevel, string[]>>({
    SM: [],
    RLM: [],
    LOCAM: [],
    CABANG: [],
  });
  const [appliedBulanGo, setAppliedBulanGo] = useState<string[]>([]);
  const [appliedAllBulanGo, setAppliedAllBulanGo] = useState<boolean>(false);
  const [appliedPeriodeBulan, setAppliedPeriodeBulan] = useState<string[]>([]);

  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const filterBarRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      const target = e.target as HTMLElement | null;
      if (!target || !target.closest('[data-dropdown-container="true"]')) {
        setOpenDropdown(null);
      }
    };
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpenDropdown(null);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  const fetchTrend = useCallback(
    async (opts: {
      granularityMode: TrendGranularity;
      hierFilters: Record<HierarchyLevel, string[]>;
      bulanGoFilters?: string[];
      isAllBulanGo?: boolean;
      periodeBulanFilters?: string[];
    }) => {
      const {
        granularityMode,
        hierFilters,
        bulanGoFilters = [],
        isAllBulanGo = false,
        periodeBulanFilters = [],
      } = opts;

      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        params.set('granularity', granularityMode);
        hierFilters.SM.forEach((v) => params.append('sm', v));
        hierFilters.RLM.forEach((v) => params.append('rlm', v));
        hierFilters.LOCAM.forEach((v) => params.append('locam', v));
        hierFilters.CABANG.forEach((v) => params.append('cabang', v));

        if (isAllBulanGo) {
          params.append('bulan_go', 'ALL');
        } else if (bulanGoFilters.length > 0) {
          bulanGoFilters.forEach((b) => params.append('bulan_go', b));
        }

        if (granularityMode === 'weekly' && periodeBulanFilters.length > 0) {
          periodeBulanFilters.forEach((pb) => params.append('periode_bulan', pb));
        }

        const qs = params.toString();
        const res = await apiClient.get<TrendResponse>(`/dashboard/trend/${qs ? `?${qs}` : ''}`);
        setData(res.data);

        const resolvedAll =
          typeof res.data.is_all_bulan_go === 'boolean'
            ? res.data.is_all_bulan_go
            : isAllBulanGo;
        const resolvedBulanGo = resolvedAll ? [] : res.data.active_bulan_go || bulanGoFilters;
        const resolvedPeriodeBulan =
          granularityMode === 'weekly'
            ? res.data.active_periode_bulan || periodeBulanFilters
            : periodeBulanFilters;

        setDraftBulanGo(resolvedBulanGo);
        setDraftAllBulanGo(resolvedAll);
        setAppliedHier(hierFilters);
        setAppliedBulanGo(resolvedBulanGo);
        setAppliedAllBulanGo(resolvedAll);

        if (granularityMode === 'weekly') {
          setDraftPeriodeBulan(resolvedPeriodeBulan);
          setAppliedPeriodeBulan(resolvedPeriodeBulan);
        }
      } catch (err: any) {
        if (err?.response?.status === 401) {
          setError('Sesi login tidak valid atau kedaluwarsa (401 Unauthorized). Silakan login ulang.');
        } else {
          setError(err?.response?.data?.detail || 'Gagal memuat data Dashboard Trend.');
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!authLoading && user) {
      fetchTrend({
        granularityMode: 'monthly',
        hierFilters: { SM: [], RLM: [], LOCAM: [], CABANG: [] },
      });
    }
  }, [authLoading, user, fetchTrend]);

  const handleTabSwitch = (nextTab: TrendGranularity) => {
    if (nextTab === activeTab) return;
    setActiveTab(nextTab);
    setOpenDropdown(null);

    if (nextTab === 'weekly') {
      // Pada Weekly, jika belum ada filter Bulan GO yang dikunci dari weekly, tampilkan ALL kecuali user sudah pilih manual
      const keepExplicitGo = !draftAllBulanGo && draftBulanGo.length > 0;
      fetchTrend({
        granularityMode: 'weekly',
        hierFilters: draftHier,
        bulanGoFilters: keepExplicitGo ? draftBulanGo : [],
        isAllBulanGo: !keepExplicitGo,
        periodeBulanFilters: draftPeriodeBulan,
      });
    } else {
      // Kembali ke Monthly: jika sebelumnya ALL dari Weekly, reset ke default bulan ke-6 dari backend
      const hasExplicitGo = !draftAllBulanGo && draftBulanGo.length > 0;
      fetchTrend({
        granularityMode: 'monthly',
        hierFilters: draftHier,
        bulanGoFilters: hasExplicitGo ? draftBulanGo : [],
        isAllBulanGo: false,
      });
    }
  };

  const toggleHierarchyItem = (level: HierarchyLevel, value: string) => {
    const current = draftHier[level];
    const updatedList = current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value].sort();

    setDraftHier({
      ...draftHier,
      [level]: updatedList,
      ...(level === 'SM' ? { RLM: [], LOCAM: [], CABANG: [] } : {}),
      ...(level === 'RLM' ? { LOCAM: [], CABANG: [] } : {}),
      ...(level === 'LOCAM' ? { CABANG: [] } : {}),
    });
  };

  const clearHierarchyLevel = (level: HierarchyLevel) => {
    setDraftHier({
      ...draftHier,
      [level]: [],
      ...(level === 'SM' ? { RLM: [], LOCAM: [], CABANG: [] } : {}),
      ...(level === 'RLM' ? { LOCAM: [], CABANG: [] } : {}),
      ...(level === 'LOCAM' ? { CABANG: [] } : {}),
    });
  };

  const toggleBulanGo = (bulan: string) => {
    setDraftAllBulanGo(false);
    setDraftBulanGo((prev) =>
      prev.includes(bulan) ? prev.filter((b) => b !== bulan) : [...prev, bulan].sort()
    );
  };

  const selectAllBulanGo = () => {
    setDraftAllBulanGo(true);
    setDraftBulanGo([]);
    setOpenDropdown(null);
  };

  const togglePeriodeBulan = (bulan: string) => {
    setDraftPeriodeBulan((prev) =>
      prev.includes(bulan) ? prev.filter((b) => b !== bulan) : [...prev, bulan].sort()
    );
  };

  const handleApplyFilter = () => {
    setOpenDropdown(null);
    const effectiveAll = draftAllBulanGo || draftBulanGo.length === 0;
    fetchTrend({
      granularityMode: activeTab,
      hierFilters: draftHier,
      bulanGoFilters: effectiveAll ? [] : draftBulanGo,
      isAllBulanGo: effectiveAll,
      periodeBulanFilters: draftPeriodeBulan,
    });
  };

  const openDrilldown = (
    periodeIso: string,
    statusFilter?: 'OVER' | 'UNDER' | 'NOT_OPENED'
  ) => {
    const params = new URLSearchParams();
    params.set('source', `trend_${activeTab}`);
    params.set('granularity', activeTab);
    params.set('periode_spd', periodeIso);
    params.set('return_to', '/dashboard/trend');

    appliedHier.SM.forEach((v) => params.append('sm', v));
    appliedHier.RLM.forEach((v) => params.append('rlm', v));
    appliedHier.LOCAM.forEach((v) => params.append('locam', v));
    appliedHier.CABANG.forEach((v) => params.append('cabang', v));

    if (appliedAllBulanGo) {
      params.append('bulan_go', 'ALL');
    } else {
      appliedBulanGo.forEach((b) => params.append('bulan_go', b));
    }

    if (statusFilter) params.set('status', statusFilter);

    navigate(`/dashboard/drilldown?${params.toString()}`);
  };

  const renderClickableCell = (val: number, onClick: () => void) => {
    if (!val || val <= 0) return <span>{val}</span>;
    return (
      <button
        type="button"
        onClick={onClick}
        className="hover:opacity-75 cursor-pointer font-bold"
      >
        {val}
      </button>
    );
  };

  const chartData: ChartData<'bar' | 'line', (number | null)[], string> = useMemo(() => {
    const series = data?.series || [];
    return {
      labels: series.map((s) => s.label),
      datasets: [
        {
          type: 'line' as const,
          label: '%OVER',
          data: series.map((s) => (s.total_opened > 0 ? s.pct_over : null)),
          borderColor: '#2E8533',
          backgroundColor: '#2E8533',
          borderWidth: 2.2,
          pointRadius: 5,
          pointHoverRadius: 6,
          tension: 0.15,
          spanGaps: false,
          yAxisID: 'yPct',
          order: 0,
        },
        {
          type: 'bar' as const,
          label: 'KDTK-OVER',
          data: series.map((s) => (s.total_opened > 0 ? s.kdtk_over : 0)),
          backgroundColor: '#348A37',
          borderRadius: 4,
          barPercentage: 0.72,
          categoryPercentage: 0.55,
          yAxisID: 'yCount',
          order: 1,
        },
        {
          type: 'bar' as const,
          label: 'KDTK-UNDER',
          data: series.map((s) => (s.total_opened > 0 ? s.kdtk_under : 0)),
          backgroundColor: '#F24438',
          borderRadius: 4,
          barPercentage: 0.72,
          categoryPercentage: 0.55,
          yAxisID: 'yCount',
          order: 2,
        },
      ],
    };
  }, [data]);

  const chartOptions: ChartOptions<'bar' | 'line'> = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false,
      },
      onClick: (_event, elements) => {
        if (!elements || elements.length === 0) return;
        const first = elements[0];
        const idx = first.index;
        const dsIdx = first.datasetIndex;
        const targetPoint = data?.series?.[idx];
        if (!targetPoint) return;

        if (dsIdx === 1) {
          openDrilldown(targetPoint.periode, 'OVER');
        } else if (dsIdx === 2) {
          openDrilldown(targetPoint.periode, 'UNDER');
        } else {
          openDrilldown(targetPoint.periode);
        }
      },
      plugins: {
        legend: {
          position: 'top',
          align: 'start',
          labels: {
            usePointStyle: true,
            boxWidth: 10,
            font: { size: 12, weight: 'bold' },
          },
        },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const val = ctx.parsed.y;
              if (val === null || val === undefined) return `${ctx.dataset.label}: -`;
              if (ctx.dataset.yAxisID === 'yPct') {
                return `${ctx.dataset.label}: ${val.toFixed(2)}%`;
              }
              return `${ctx.dataset.label}: ${val} toko`;
            },
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          ticks: { font: { weight: 'bold', size: 11 }, color: '#111827' },
        },
        yCount: {
          type: 'linear',
          position: 'left',
          beginAtZero: true,
          grace: '20%',
          title: {
            display: true,
            text: 'KDTK-OVER  |  KDTK-UNDER',
            font: { weight: 'bold', size: 11 },
            color: '#111827',
          },
          grid: { color: '#E2E8F0' },
          ticks: { precision: 0, font: { weight: 'bold', size: 11 } },
        },
        yPct: {
          type: 'linear',
          position: 'right',
          min: 0,
          max: 100,
          title: {
            display: true,
            text: '%OVER',
            font: { weight: 'bold', size: 11 },
            color: '#1E5E22',
          },
          grid: { drawOnChartArea: false },
          ticks: {
            callback: (v) => `${v}%`,
            font: { weight: 'bold', size: 11 },
            color: '#1E5E22',
          },
        },
      },
    }),
    [data, activeTab, appliedHier, appliedBulanGo, appliedAllBulanGo]
  );

  const filterLevels = data?.available_filter_levels || [];

  const bulanGoButtonLabel = draftAllBulanGo
    ? 'Semua Bulan GO (ALL)'
    : draftBulanGo.length === 0
    ? 'Semua Bulan GO (ALL)'
    : draftBulanGo.length === 1
    ? formatMonthLabel(draftBulanGo[0])
    : `${draftBulanGo.length} Bulan GO`;

  const tabs: Array<{
    key: TrendGranularity;
    label: string;
    icon: React.ReactNode;
  }> = [
    {
      key: 'monthly',
      label: 'Monthly',
      icon: <Calendar className="w-4 h-4 shrink-0" />,
    },
    {
      key: 'weekly',
      label: 'Weekly',
      icon: <CalendarRange className="w-4 h-4 shrink-0" />,
    },
  ];

  return (
    <div className="space-y-4">
      <LoadingModal
        isOpen={loading || authLoading}
        title={activeTab === 'monthly' ? 'Memuat Trend Monthly' : 'Memuat Trend Weekly'}
        subtitle="Mengolah tren pencapaian new store reguler..."
      />

      {/* CARD 1: Header Card Terpisah */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <h1 className="text-lg md:text-xl font-bold text-slate-900">
          Dashboard — Trend
        </h1>
        <p className="text-xs md:text-sm text-slate-500 mt-1">
          {activeTab === 'monthly'
            ? `Tren pencapaian 6 periode SPD bulanan terakhir New Store Reguler (${data?.target_branch_count ?? 0} Cabang).`
            : `Tren pencapaian SPD mingguan New Store Reguler (${data?.target_branch_count ?? 0} Cabang).`}
        </p>
      </div>

      {/* CARD 2: Filter & Filter Aktif dalam 1 Container */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm px-5 py-4">
        <div ref={filterBarRef} className="grid grid-cols-1 lg:grid-cols-4 gap-3 items-end w-full">
          {/* Multi-select Bulan GO */}
          <div data-dropdown-container="true" className="relative flex flex-col lg:col-span-4">
            <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Bulan GO
            </label>
            <button
              type="button"
              onClick={() => setOpenDropdown(openDropdown === 'BULAN_GO' ? null : 'BULAN_GO')}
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

            {openDropdown === 'BULAN_GO' && (
              <div className="absolute left-0 top-full mt-1.5 z-30 w-64 max-h-72 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                <button
                  type="button"
                  onClick={selectAllBulanGo}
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
                      onClick={() => toggleBulanGo(b)}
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

          {/* Multi-select Periode Bulan (khusus Tab Weekly) */}
          {activeTab === 'weekly' && (
            <div data-dropdown-container="true" className="relative flex flex-col lg:col-span-4">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Periode Bulan
              </label>
              <button
                type="button"
                onClick={() =>
                  setOpenDropdown(openDropdown === 'PERIODE_BULAN' ? null : 'PERIODE_BULAN')
                }
                className="h-9 w-full flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
              >
                <span className="flex items-center gap-1.5 truncate">
                  <CalendarRange className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                  {draftPeriodeBulan.length === 0
                    ? 'Semua Periode Bulan'
                    : draftPeriodeBulan.length === 1
                    ? formatMonthLabel(draftPeriodeBulan[0])
                    : `${draftPeriodeBulan.length} Bulan SPD`}
                </span>
                {draftPeriodeBulan.length > 0 && (
                  <span
                    onClick={(e) => {
                      e.stopPropagation();
                      setDraftPeriodeBulan([]);
                    }}
                    className="text-slate-400 hover:text-red-600 p-0.5"
                  >
                    <X className="w-3.5 h-3.5" />
                  </span>
                )}
              </button>

              {openDropdown === 'PERIODE_BULAN' && (
                <div className="absolute left-0 top-full mt-1.5 z-30 w-60 max-h-60 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                  {(data?.weekly_month_options || []).map((m) => {
                    const checked = draftPeriodeBulan.includes(m);
                    return (
                      <button
                        key={m}
                        type="button"
                        onClick={() => togglePeriodeBulan(m)}
                        className="w-full flex items-center justify-between px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 rounded-lg cursor-pointer"
                      >
                        <span>{formatMonthLabel(m)}</span>
                        {checked && <Check className="w-3.5 h-3.5 text-brand-blue" />}
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {/* Locked Cabang Badge untuk role CABANG */}
          {data?.role === 'CABANG' && data?.locked_branch && (
            <div className="flex flex-col">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                CAB
              </span>
              <div className="h-9 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-100 px-3 text-sm font-bold text-slate-700">
                <Lock className="w-3.5 h-3.5 text-slate-500" />
                {data.locked_branch}
              </div>
            </div>
          )}

          {/* Filter RBAC Cascading: SM > RLM > LOCAM > CAB */}
          {filterLevels.map((lvl) => {
            const options = data?.hierarchy_options?.[lvl] || [];
            const selected = draftHier[lvl];
            const isOpen = openDropdown === lvl;
            const displayLabel = lvl === 'CABANG' ? 'CAB' : lvl;

            return (
              <div key={lvl} data-dropdown-container="true" className="relative flex flex-col lg:col-span-2">
                <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                  {displayLabel}
                </label>
                <button
                  type="button"
                  onClick={() => setOpenDropdown(isOpen ? null : lvl)}
                  className="h-9 w-full flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-sm font-medium text-slate-800 hover:bg-slate-50 cursor-pointer"
                >
                  <span className="truncate">
                    {selected.length === 0
                      ? `Semua ${displayLabel}`
                      : selected.length === 1
                      ? selected[0]
                      : `${displayLabel} (${selected.length})`}
                  </span>
                  {selected.length > 0 && (
                    <span
                      onClick={(e) => {
                        e.stopPropagation();
                        clearHierarchyLevel(lvl);
                      }}
                      className="text-slate-400 hover:text-red-600 p-0.5"
                    >
                      <X className="w-3.5 h-3.5" />
                    </span>
                  )}
                </button>

                {isOpen && (
                  <div className="absolute left-0 top-full mt-1.5 z-30 w-56 max-h-60 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                    <button
                      type="button"
                      onClick={() => {
                        clearHierarchyLevel(lvl);
                        setOpenDropdown(null);
                      }}
                      className="w-full text-left px-3 py-1.5 text-xs font-semibold text-brand-blue hover:bg-blue-50 rounded-lg mb-1 cursor-pointer"
                    >
                      Semua {displayLabel} (ALL)
                    </button>
                    <div className="border-t border-slate-100 my-1" />
                    {options.length === 0 ? (
                      <div className="px-3 py-2 text-xs text-slate-400">
                        Tidak ada data {displayLabel}
                      </div>
                    ) : (
                      options.map((opt) => {
                        const checked = selected.includes(opt);
                        return (
                          <button
                            key={opt}
                            type="button"
                            onClick={() => toggleHierarchyItem(lvl, opt)}
                            className="w-full flex items-center justify-between px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 rounded-lg cursor-pointer"
                          >
                            <span>{opt}</span>
                            {checked && <Check className="w-3.5 h-3.5 text-brand-blue" />}
                          </button>
                        );
                      })
                    )}
                  </div>
                )}
              </div>
            );
          })}

          <div className="lg:col-span-4 flex justify-end pt-1">
            <button
              type="button"
              onClick={handleApplyFilter}
              className="h-9 w-full lg:w-auto inline-flex items-center justify-center gap-1.5 rounded-lg bg-brand-blue px-6 text-xs font-semibold text-white hover:bg-[#005291] shadow-xs transition-colors cursor-pointer"
            >
              <Filter className="w-3.5 h-3.5" />
              Filter
            </button>
          </div>
        </div>

        {/* Filter Aktif Chips di dalam Card Container yang sama */}
        <div className="flex flex-wrap items-center gap-1.5 mt-3.5 pt-3 border-t border-slate-100">
          <span className="text-xs font-semibold text-slate-500 mr-1">Filter Aktif:</span>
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
                Bulan GO: {formatMonthLabel(b)}
              </span>
            ))
          ) : (
            <span className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800">
              Bulan GO: Semua Bulan (ALL)
            </span>
          )}

          {activeTab === 'weekly' &&
            appliedPeriodeBulan.map((pb) => (
              <span
                key={pb}
                className="inline-flex items-center rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-xs font-semibold text-slate-700"
              >
                Periode: {formatMonthLabel(pb)}
              </span>
            ))}

          {appliedHier.SM.map((v) => (
            <span
              key={`sm-${v}`}
              className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800"
            >
              SM: {v}
            </span>
          ))}
          {appliedHier.RLM.map((v) => (
            <span
              key={`rlm-${v}`}
              className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800"
            >
              RLM: {v}
            </span>
          ))}
          {appliedHier.LOCAM.map((v) => (
            <span
              key={`locam-${v}`}
              className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800"
            >
              LOCAM: {v}
            </span>
          ))}
          {appliedHier.CABANG.map((v) => (
            <span
              key={`cab-${v}`}
              className="inline-flex items-center rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-semibold text-indigo-800"
            >
              CAB: {v}
            </span>
          ))}
        </div>
      </div>

      {/* CARD 3: Tab Section Tersendiri & Responsive (50% L, 100% M ke bawah, tanpa subtitle) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-3">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-2.5">
          {tabs.map((tab) => {
            const isSelected = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                onClick={() => handleTabSwitch(tab.key)}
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

      {/* Combo Clustered Bar + Line Chart */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
            {activeTab === 'monthly'
              ? 'Trend KDTK-OVER vs KDTK-UNDER & %OVER (6 Periode Bulanan Terakhir)'
              : 'Trend Mingguan KDTK-OVER vs KDTK-UNDER & %OVER'}
          </h2>
        </div>

        <div className="overflow-x-auto">
          <div className="min-w-160 h-90">
            <Chart type="bar" data={chartData} options={chartOptions} />
          </div>
        </div>
      </div>

      {/* Tabel Ringkasan Lengkap */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80">
          <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
            {activeTab === 'monthly'
              ? 'Ringkasan Data Per Periode SPD Bulanan'
              : 'Ringkasan Data Per Periode SPD Mingguan'}
          </h2>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse whitespace-nowrap">
            <thead>
              <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                <th className="sticky left-0 z-10 bg-slate-100 px-4 py-2.5 text-left font-bold border-r border-slate-200">
                  PERIODE
                </th>
                <th className="px-4 py-2.5 text-right font-bold text-emerald-700 border-r border-slate-200">
                  KDTK-OVER
                </th>
                <th className="px-4 py-2.5 text-right font-bold text-red-700 border-r border-slate-200">
                  KDTK-UNDER
                </th>
                <th className="px-4 py-2.5 text-right font-bold text-amber-700 border-r border-slate-200">
                  NOT OPENED YET
                </th>
                <th className="px-4 py-2.5 text-right font-bold text-slate-900 border-r border-slate-200">
                  TOTAL OPENED
                </th>
                <th className="px-4 py-2.5 text-right font-bold text-slate-700 border-r border-slate-200">
                  TOTAL TOKO
                </th>
                <th className="px-4 py-2.5 text-right font-bold bg-emerald-50/70 text-emerald-900">
                  %OVER
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(data?.table_rows || []).map((row) => (
                <tr key={row.periode} className="hover:bg-blue-50/40 transition-colors">
                  <td className="sticky left-0 z-10 bg-white px-4 py-2.5 font-bold text-slate-800 border-r border-slate-200">
                    {row.periode_label}
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold text-emerald-700 border-r border-slate-200">
                    {renderClickableCell(row.kdtk_over, () => openDrilldown(row.periode, 'OVER'))}
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold text-red-600 border-r border-slate-200">
                    {renderClickableCell(row.kdtk_under, () => openDrilldown(row.periode, 'UNDER'))}
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold text-amber-600 border-r border-slate-200">
                    {renderClickableCell(row.not_opened_yet, () =>
                      openDrilldown(row.periode, 'NOT_OPENED')
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-right font-bold text-slate-900 border-r border-slate-200">
                    {renderClickableCell(row.total_opened, () => openDrilldown(row.periode))}
                  </td>
                  <td className="px-4 py-2.5 text-right font-medium text-slate-700 border-r border-slate-200">
                    {renderClickableCell(row.total_toko, () => openDrilldown(row.periode))}
                  </td>
                  <td className="px-4 py-2.5 text-right font-bold text-emerald-900 bg-emerald-50/40">
                    {row.pct_over}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default TrendPage;
