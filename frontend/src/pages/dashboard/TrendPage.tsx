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
import { Check, Filter, Lock, X } from 'lucide-react';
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
  role: string;
  username: string;
  locked_branch: string | null;
  available_filter_levels: HierarchyLevel[];
  hierarchy_options: Record<HierarchyLevel, string[]>;
  bulan_go_options: string[];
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
  const [data, setData] = useState<TrendResponse | null>(null);

  // Draft filter states (baru dieksekusi ke API saat tombol Filter diklik)
  const [draftHier, setDraftHier] = useState<Record<HierarchyLevel, string[]>>({
    SM: [],
    RLM: [],
    LOCAM: [],
    CABANG: [],
  });
  const [draftBulanGo, setDraftBulanGo] = useState<string[]>([]);

  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const filterBarRef = useRef<HTMLDivElement | null>(null);

  // Tutup dropdown saat klik di luar area filter bar atau tekan Escape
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
      hierFilters: Record<HierarchyLevel, string[]>,
      bulanGoFilters: string[]
    ) => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        hierFilters.SM.forEach((v) => params.append('sm', v));
        hierFilters.RLM.forEach((v) => params.append('rlm', v));
        hierFilters.LOCAM.forEach((v) => params.append('locam', v));
        hierFilters.CABANG.forEach((v) => params.append('cabang', v));
        bulanGoFilters.forEach((b) => params.append('bulan_go', b));

        const qs = params.toString();
        const res = await apiClient.get<TrendResponse>(`/dashboard/trend/${qs ? `?${qs}` : ''}`);
        setData(res.data);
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

  // Initial load saat user siap (menggunakan default kosong = semua scope)
  useEffect(() => {
    if (!authLoading && user) {
      fetchTrend(
        { SM: [], RLM: [], LOCAM: [], CABANG: [] },
        []
      );
    }
  }, [authLoading, user, fetchTrend]);

  const toggleHierarchyItem = (level: HierarchyLevel, value: string) => {
    const current = draftHier[level];
    const updatedList = current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value].sort();

    const nextHier: Record<HierarchyLevel, string[]> = {
      ...draftHier,
      [level]: updatedList,
      ...(level === 'SM' ? { RLM: [], LOCAM: [], CABANG: [] } : {}),
      ...(level === 'RLM' ? { LOCAM: [], CABANG: [] } : {}),
      ...(level === 'LOCAM' ? { CABANG: [] } : {}),
    };

    setDraftHier(nextHier);
  };

  const clearHierarchyLevel = (level: HierarchyLevel) => {
    const nextHier: Record<HierarchyLevel, string[]> = {
      ...draftHier,
      [level]: [],
      ...(level === 'SM' ? { RLM: [], LOCAM: [], CABANG: [] } : {}),
      ...(level === 'RLM' ? { LOCAM: [], CABANG: [] } : {}),
      ...(level === 'LOCAM' ? { CABANG: [] } : {}),
    };
    setDraftHier(nextHier);
  };

  const toggleBulanGo = (bulan: string) => {
    setDraftBulanGo((prev) =>
      prev.includes(bulan) ? prev.filter((b) => b !== bulan) : [...prev, bulan].sort()
    );
  };

  const clearBulanGo = () => {
    setDraftBulanGo([]);
  };

  const handleApplyFilter = () => {
    setOpenDropdown(null);
    fetchTrend(draftHier, draftBulanGo);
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
    []
  );

  const filterLevels = data?.available_filter_levels || [];

  return (
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading || authLoading}
        title="Memuat Dashboard Trend"
        subtitle="Mengolah tren pencapaian 6 periode terakhir..."
      />

      {/* Header & Multi-Level Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="text-lg md:text-xl font-bold text-slate-900">
              Dashboard — Trend
            </h1>
            <p className="text-xs md:text-sm text-slate-500 mt-0.5">
              Tren Pencapaian 6 Periode SPD Terakhir ({data?.target_branch_count ?? 0} Cabang dalam Scope)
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
                    className="h-9 min-w-[145px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-800 hover:bg-slate-50 cursor-pointer"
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

            <div className="relative flex flex-col">
              <label className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
                Bulan GO
              </label>
              <button
                type="button"
                onClick={() => setOpenDropdown(openDropdown === 'BULAN_GO' ? null : 'BULAN_GO')}
                className="h-9 min-w-[185px] flex items-center justify-between gap-2 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-800 hover:bg-slate-50 cursor-pointer"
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
                      clearBulanGo();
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
                      clearBulanGo();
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
            Trend KDTK-OVER vs KDTK-UNDER &amp; %OVER (6 Periode Terakhir)
          </h2>
          <span className="text-xs text-slate-500">
            *Toko belum buka (NOT OPENED YET) tidak digambar pada grafik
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
            Ringkasan Data Per Periode SPD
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
                    {row.kdtk_over}
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold text-red-600 border-r border-slate-200">
                    {row.kdtk_under}
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold text-amber-600 border-r border-slate-200">
                    {row.not_opened_yet}
                  </td>
                  <td className="px-4 py-2.5 text-right font-bold text-slate-900 border-r border-slate-200">
                    {row.total_opened}
                  </td>
                  <td className="px-4 py-2.5 text-right font-medium text-slate-700 border-r border-slate-200">
                    {row.total_toko}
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
