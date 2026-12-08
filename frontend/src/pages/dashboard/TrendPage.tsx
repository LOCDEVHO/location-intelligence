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

  const [draftHier, setDraftHier] = useState<Record<HierarchyLevel, string[]>>({
    SM: [],
    RLM: [],
    LOCAM: [],
    CABANG: [],
  });
  const [draftBulanGo, setDraftBulanGo] = useState<string[]>([]);
  const [draftPeriodeBulan, setDraftPeriodeBulan] = useState<string[]>([]);

  const [appliedHier, setAppliedHier] = useState<Record<HierarchyLevel, string[]>>({
    SM: [],
    RLM: [],
    LOCAM: [],
    CABANG: [],
  });
  const [appliedBulanGo, setAppliedBulanGo] = useState<string[]>([]);

  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const filterBarRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (filterBarRef.current && !filterBarRef.current.contains(e.target as Node)) {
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
    async (
      granularityMode: TrendGranularity,
      hierFilters: Record<HierarchyLevel, string[]>,
      bulanGoFilters: string[],
      periodeBulanFilters: string[]
    ) => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        params.set('granularity', granularityMode);
        hierFilters.SM.forEach((v) => params.append('sm', v));
        hierFilters.RLM.forEach((v) => params.append('rlm', v));
        hierFilters.LOCAM.forEach((v) => params.append('locam', v));
        hierFilters.CABANG.forEach((v) => params.append('cabang', v));
        bulanGoFilters.forEach((b) => params.append('bulan_go', b));
        if (granularityMode === 'weekly') {
          periodeBulanFilters.forEach((pb) => params.append('periode_bulan', pb));
        }

        const qs = params.toString();
        const res = await apiClient.get<TrendResponse>(`/dashboard/trend/${qs ? `?${qs}` : ''}`);
        setData(res.data);
        setAppliedHier(hierFilters);
        setAppliedBulanGo(bulanGoFilters);
        if (granularityMode === 'weekly' && res.data.active_periode_bulan) {
          setDraftPeriodeBulan(res.data.active_periode_bulan);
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
      fetchTrend(
        'monthly',
        { SM: [], RLM: [], LOCAM: [], CABANG: [] },
        [],
        []
      );
    }
  }, [authLoading, user, fetchTrend]);

  const handleTabSwitch = (nextTab: TrendGranularity) => {
    if (nextTab === activeTab) return;
    setActiveTab(nextTab);
    setOpenDropdown(null);
    fetchTrend(nextTab, draftHier, draftBulanGo, draftPeriodeBulan);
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
    setDraftBulanGo((prev) =>
      prev.includes(bulan) ? prev.filter((b) => b !== bulan) : [...prev, bulan].sort()
    );
  };

  const togglePeriodeBulan = (bulan: string) => {
    setDraftPeriodeBulan((prev) =>
      prev.includes(bulan) ? prev.filter((b) => b !== bulan) : [...prev, bulan].sort()
    );
  };

  const handleApplyFilter = () => {
    setOpenDropdown(null);
    fetchTrend(activeTab, draftHier, draftBulanGo, draftPeriodeBulan);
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
    appliedBulanGo.forEach((b) => params.append('bulan_go', b));

    if (statusFilter) params.set('status', statusFilter);

    navigate(`/dashboard/drilldown?${params.toString()}`);
  };

  const renderClickableCell = (val: number, onClick: () => void) => {
    if (!val || val <= 0) return <span>{val}</span>;
    return (
      <button
        type="button"
        onClick={onClick}
        className="underline decoration-dotted underline-offset-2 hover:opacity-75 cursor-pointer font-bold"
        title="Klik untuk melihat daftar toko"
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
    [data, activeTab, appliedHier, appliedBulanGo]
  );

  const filterLevels = data?.available_filter_levels || [];

  return (
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading || authLoading}
        title={activeTab === 'monthly' ? 'Memuat Trend Monthly' : 'Memuat Trend Weekly'}
        subtitle="Mengolah tren pencapaian new store reguler..."
      />

      {/* Header, Tabs & Multi-Level Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="text-lg md:text-xl font-bold text-slate-900">
              Dashboard — Trend
            </h1>
            <p className="text-xs md:text-sm text-slate-500 mt-0.5">
              {activeTab === 'monthly'
                ? `Tren Pencapaian 6 Periode SPD Bulanan Terakhir (${data?.target_branch_count ?? 0} Cabang)`
                : `Tren Pencapaian SPD Mingguan (${data?.target_branch_count ?? 0} Cabang)`}
            </p>
          </div>

          <div ref={filterBarRef} className="flex flex-wrap items-end gap-2.5">
            {data?.role === 'CABANG' && data?.locked_branch && (
              <div className="flex flex-col">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                  Cabang
                </span>
                <div className="h-9 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-100 px-3 text-xs font-bold text-slate-700">
                  <Lock className="w-3.5 h-3.5 text-slate-500" />
                  {data.locked_branch}
                </div>
              </div>
            )}

            {filterLevels.map((lvl) => {
              const options = data?.hierarchy_options?.[lvl] || [];
              const selected = draftHier[lvl];
              const isOpen = openDropdown === lvl;

              return (
                <div key={lvl} className="relative flex flex-col">
                  <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                    {lvl}
                  </label>
                  <button
                    type="button"
                    onClick={() => setOpenDropdown(isOpen ? null : lvl)}
                    className="h-9 min-w-[140px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-800 hover:bg-slate-50 cursor-pointer"
                  >
                    <span className="truncate">
                      {selected.length === 0 ? `ALL ${lvl}` : `${lvl} (${selected.length})`}
                    </span>
                    {selected.length > 0 && (
                      <span
                        onClick={(e) => {
                          e.stopPropagation();
                          clearHierarchyLevel(lvl);
                        }}
                        className="text-slate-400 hover:text-red-600"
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
                        className="w-full text-left px-2.5 py-1.5 text-xs font-semibold text-[#0066B3] hover:bg-blue-50 rounded-lg mb-1 cursor-pointer"
                      >
                        Semua {lvl} (ALL)
                      </button>
                      {options.length === 0 ? (
                        <div className="px-2.5 py-2 text-xs text-slate-400">
                          Tidak ada data {lvl}
                        </div>
                      ) : (
                        options.map((opt) => {
                          const checked = selected.includes(opt);
                          return (
                            <button
                              key={opt}
                              type="button"
                              onClick={() => toggleHierarchyItem(lvl, opt)}
                              className="w-full flex items-center justify-between px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 rounded-lg cursor-pointer"
                            >
                              <span>{opt}</span>
                              {checked && <Check className="w-3.5 h-3.5 text-[#0066B3]" />}
                            </button>
                          );
                        })
                      )}
                    </div>
                  )}
                </div>
              );
            })}

            {/* Multi-select Periode Bulan (khusus Tab Weekly) */}
            {activeTab === 'weekly' && (
              <div className="relative flex flex-col">
                <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                  Periode Bulan
                </label>
                <button
                  type="button"
                  onClick={() =>
                    setOpenDropdown(openDropdown === 'PERIODE_BULAN' ? null : 'PERIODE_BULAN')
                  }
                  className="h-9 min-w-[185px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-800 hover:bg-slate-50 cursor-pointer"
                >
                  <span className="flex items-center gap-1.5 truncate">
                    <CalendarRange className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                    {draftPeriodeBulan.length === 0
                      ? 'Semua Periode Bulan'
                      : `${draftPeriodeBulan.length} Bulan SPD`}
                  </span>
                  {draftPeriodeBulan.length > 0 && (
                    <span
                      onClick={(e) => {
                        e.stopPropagation();
                        setDraftPeriodeBulan([]);
                      }}
                      className="text-slate-400 hover:text-red-600"
                    >
                      <X className="w-3.5 h-3.5" />
                    </span>
                  )}
                </button>

                {openDropdown === 'PERIODE_BULAN' && (
                  <div className="absolute right-0 top-full mt-1.5 z-30 w-60 max-h-60 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                    {(data?.weekly_month_options || []).map((m) => {
                      const checked = draftPeriodeBulan.includes(m);
                      return (
                        <button
                          key={m}
                          type="button"
                          onClick={() => togglePeriodeBulan(m)}
                          className="w-full flex items-center justify-between px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 rounded-lg cursor-pointer"
                        >
                          <span>{formatMonthLabel(m)}</span>
                          {checked && <Check className="w-3.5 h-3.5 text-[#0066B3]" />}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

            {/* Multi-select Bulan GO */}
            <div className="relative flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Bulan GO
              </label>
              <button
                type="button"
                onClick={() => setOpenDropdown(openDropdown === 'BULAN_GO' ? null : 'BULAN_GO')}
                className="h-9 min-w-[180px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-800 hover:bg-slate-50 cursor-pointer"
              >
                <span className="flex items-center gap-1.5 truncate">
                  <Filter className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                  {draftBulanGo.length === 0
                    ? 'Semua Bulan GO'
                    : `${draftBulanGo.length} Bulan GO`}
                </span>
                {draftBulanGo.length > 0 && (
                  <span
                    onClick={(e) => {
                      e.stopPropagation();
                      setDraftBulanGo([]);
                    }}
                    className="text-slate-400 hover:text-red-600"
                  >
                    <X className="w-3.5 h-3.5" />
                  </span>
                )}
              </button>

              {openDropdown === 'BULAN_GO' && (
                <div className="absolute right-0 top-full mt-1.5 z-30 w-60 max-h-60 overflow-y-auto rounded-xl border border-slate-200 bg-white shadow-lg p-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      setDraftBulanGo([]);
                      setOpenDropdown(null);
                    }}
                    className="w-full text-left px-2.5 py-1.5 text-xs font-semibold text-[#0066B3] hover:bg-blue-50 rounded-lg mb-1 cursor-pointer"
                  >
                    Semua Bulan GO (ALL)
                  </button>
                  {(data?.bulan_go_options || []).map((b) => {
                    const checked = draftBulanGo.includes(b);
                    return (
                      <button
                        key={b}
                        type="button"
                        onClick={() => toggleBulanGo(b)}
                        className="w-full flex items-center justify-between px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 rounded-lg cursor-pointer"
                      >
                        <span>{formatMonthLabel(b)}</span>
                        {checked && <Check className="w-3.5 h-3.5 text-[#0066B3]" />}
                      </button>
                    );
                  })}
                </div>
              )}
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

        {/* 2 Tab Selector: Monthly vs Weekly */}
        <div className="flex items-center gap-2 mt-4 pt-3 border-t border-slate-200">
          <button
            type="button"
            onClick={() => handleTabSwitch('monthly')}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-bold transition cursor-pointer ${
              activeTab === 'monthly'
                ? 'bg-[#0066B3] text-white shadow-xs'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            <Calendar className="w-3.5 h-3.5" />
            <span>1. Monthly (6 Periode Terakhir)</span>
          </button>

          <button
            type="button"
            onClick={() => handleTabSwitch('weekly')}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-bold transition cursor-pointer ${
              activeTab === 'weekly'
                ? 'bg-[#0066B3] text-white shadow-xs'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            <CalendarRange className="w-3.5 h-3.5" />
            <span>2. Weekly (Per Minggu)</span>
          </button>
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
          <span className="text-xs text-slate-500">
            *Klik batang grafik atau angka tabel untuk drilldown daftar toko
          </span>
        </div>

        <div className="overflow-x-auto">
          <div className="min-w-[640px] h-[360px]">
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
