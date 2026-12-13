import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
  type ChartOptions,
} from 'chart.js';
import { Line } from 'react-chartjs-2';
import { RefreshCw, RotateCcw, ShieldAlert } from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

interface TrendTableRow {
  year: number;
  values: (number | null)[];
  avg?: number | null;
}

interface TrendChartSeries {
  year: number;
  data: (number | null)[];
}

interface TrendData {
  years: number[];
  month_labels: string[];
  table_rows: TrendTableRow[];
  chart_series: TrendChartSeries[];
}

interface NewStoreRow {
  usia_bulan?: number;
  bulan_opening: string;
  usia_label: string;
  spd_over: number;
  spd_under: number;
  spd_total: number;
  spd_pct_over: number;
  pnl_profit: number;
  pnl_loss: number;
  pnl_total: number;
  pnl_pct_profit: number;
  k1: number;
  k2: number;
  k3: number;
  k4: number;
  k_total: number;
}

interface NewStoreTotal {
  spd_over: number;
  spd_under: number;
  spd_total: number;
  spd_pct_over: number;
  pnl_profit: number;
  pnl_loss: number;
  pnl_total: number;
  pnl_pct_profit: number;
  k1: number;
  k2: number;
  k3: number;
  k4: number;
  k_total: number;
}

interface ResumeActiveFilters {
  bulan_go: string[];
  periode_spd: string | null;
  periode_pnl: string | null;
}

interface ResumeResponse {
  trend_data?: TrendData;
  new_store?: {
    spd_periode: string | null;
    pnl_periode: string | null;
    bulan_go_options?: string[];
    spd_periode_options?: string[];
    pnl_periode_options?: string[];
    active_filters?: ResumeActiveFilters;
    rows: NewStoreRow[];
    total: NewStoreTotal | null;
  };
  is_superadmin?: boolean;
  supabase_error?: string | null;
}

interface ResumeFilterQuery {
  bulanGo?: string[];
  periodeSpd?: string;
  periodePnl?: string;
  resetFilters?: boolean;
}

function formatMonthYearUpper(isoDate: string | null | undefined): string {
  if (!isoDate) return '-';
  const dt = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(dt.getTime())) return isoDate;
  return dt.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
}

export const DashboardResumePage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<ResumeResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [selectedBulanGo, setSelectedBulanGo] = useState<string[]>([]);
  const [selectedPeriodeSpd, setSelectedPeriodeSpd] = useState<string>('');
  const [selectedPeriodePnl, setSelectedPeriodePnl] = useState<string>('');

  // Tampilkan kontrol filter hanya untuk superadmin agar role lain mengikuti state controller yang aktif.
  const isSuperadmin = Boolean(
    data?.is_superadmin ||
      user?.is_superadmin ||
      String(user?.role || '').toUpperCase() === 'SUPERADMIN'
  );

  const fetchResume = useCallback(async (query?: ResumeFilterQuery) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const params = new URLSearchParams();
      if (query?.resetFilters) {
        params.set('reset_filters', '1');
      } else if (query) {
        (query.bulanGo ?? []).forEach((b) => params.append('bulan_go', b));
        if (query.periodeSpd) params.set('periode_spd', query.periodeSpd);
        if (query.periodePnl) params.set('periode_pnl', query.periodePnl);
      }

      const url = params.toString() ? `/dashboard/resume/?${params.toString()}` : '/dashboard/resume/';
      const res = await apiClient.get<ResumeResponse>(url);
      const payload = res.data;

      if (!payload || typeof payload !== 'object') {
        setData(null);
        setErrorMsg('Format respons API Dashboard Resume tidak valid.');
        return;
      }

      setData(payload);

      const active = payload.new_store?.active_filters;
      setSelectedBulanGo(active?.bulan_go ?? []);
      setSelectedPeriodeSpd(active?.periode_spd ?? '');
      setSelectedPeriodePnl(active?.periode_pnl ?? '');

      if (payload.supabase_error) {
        setErrorMsg(`Koneksi Supabase Master Toko gagal: ${payload.supabase_error}`);
      } else if (!payload.trend_data || !payload.new_store) {
        setErrorMsg('Struktur data Dashboard Resume dari backend belum lengkap.');
      }
    } catch (err: unknown) {
      setData(null);
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      const detail = axiosErr?.response?.data?.detail;
      setErrorMsg(
        detail
          ? `Gagal memuat data Dashboard Resume: ${detail}`
          : 'Gagal memuat data Dashboard Resume. Pastikan server backend Django aktif dan sesi login valid.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchResume();
  }, [fetchResume]);

  const handleToggleBulanGo = (val: string) => {
    setSelectedBulanGo((prev) =>
      prev.includes(val) ? prev.filter((item) => item !== val) : [...prev, val]
    );
  };

  const handleApplySuperadminFilters = () => {
    if (!isSuperadmin) return;
    fetchResume({
      bulanGo: selectedBulanGo,
      periodeSpd: selectedPeriodeSpd || undefined,
      periodePnl: selectedPeriodePnl || undefined,
    });
  };

  const handleResetSuperadminFilters = () => {
    if (!isSuperadmin) return;
    setSelectedBulanGo([]);
    setSelectedPeriodeSpd('');
    setSelectedPeriodePnl('');
    fetchResume({ resetFilters: true });
  };

  const chartSeries = data?.trend_data?.chart_series ?? [];
  const tableRows = data?.trend_data?.table_rows ?? [];
  const monthLabels = data?.trend_data?.month_labels ?? [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  const newStoreRows = data?.new_store?.rows ?? [];
  const newStoreTotal = data?.new_store?.total ?? null;
  const bulanGoOptions = data?.new_store?.bulan_go_options ?? [];
  const spdPeriodeOptions = data?.new_store?.spd_periode_options ?? [];
  const pnlPeriodeOptions = data?.new_store?.pnl_periode_options ?? [];

  const chartData = useMemo(() => {
    const palette = [
      { border: '#856404', bg: '#856404', dash: [] as number[] },
      { border: '#0079C2', bg: '#0079C2', dash: [] as number[] },
      { border: '#F59E0B', bg: '#F59E0B', dash: [6, 4] },
      { border: '#E31E24', bg: '#E31E24', dash: [6, 4] },
    ];

    return {
      labels: monthLabels,
      datasets: chartSeries.map((item, idx) => {
        const style = palette[idx % palette.length];
        return {
          label: String(item.year),
          data: item.data ?? [],
          borderColor: style.border,
          backgroundColor: style.bg,
          pointBackgroundColor: style.bg,
          pointBorderColor: '#FFFFFF',
          pointBorderWidth: 1.5,
          borderWidth: 3,
          borderDash: style.dash,
          pointRadius: 5.5,
          pointHoverRadius: 7.5,
          tension: 0.15,
          spanGaps: false,
          fill: false,
        };
      }),
    };
  }, [chartSeries, monthLabels]);

  const chartOptions: ChartOptions<'line'> = useMemo(
    () => ({
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        title: {
          display: true,
          text: 'TREND ACHIEVEMENT SPD RAB',
          font: { size: 15, weight: 'bold' },
          color: '#0F172A',
          padding: { bottom: 10 },
        },
        legend: {
          position: 'top',
          labels: {
            usePointStyle: true,
            pointStyle: 'circle',
            padding: 20,
            color: '#1E293B',
            font: { size: 12, weight: 'bold' },
          },
        },
        tooltip: {
          backgroundColor: '#0F172A',
          titleColor: '#FFFFFF',
          bodyColor: '#F8FAFC',
          padding: 10,
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y !== null ? `${ctx.parsed.y}%` : '-'}`,
          },
        },
      },
      scales: {
        y: {
          min: 0,
          max: 85,
          ticks: {
            stepSize: 10,
            color: '#334155',
            callback: (val) => `${val}%`,
            font: { size: 11, weight: 'bold' },
          },
          grid: { color: '#CBD5E1' },
        },
        x: {
          grid: { display: false },
          ticks: {
            color: '#1E293B',
            font: { size: 12, weight: 'bold' },
          },
        },
      },
    }),
    []
  );

  const spdCutOffLabel = formatMonthYearUpper(data?.new_store?.spd_periode ?? null);
  const pnlCutOffLabel = formatMonthYearUpper(data?.new_store?.pnl_periode ?? null);

  return (
    <div className="w-full min-w-0 space-y-6">
      {/* Header Halaman */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-lg sm:text-xl font-extrabold text-slate-900 tracking-tight">
            Dashboard — Resume Performance
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Ringkasan tren pencapaian bulanan dan evaluasi performa toko baru usia 1–6 bulan (Nasional).
          </p>
        </div>

        <div className="flex items-center gap-2 self-start">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs text-slate-600 shadow-2xs">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>
              Scope: <strong>Nasional (Seluruh Cabang)</strong>
            </span>
          </div>
          <button
            type="button"
            onClick={() => fetchResume()}
            disabled={loading}
            title="Refresh Data"
            className="p-2 rounded-lg bg-white border border-slate-200 text-slate-600 hover:text-[#0066B3] hover:border-[#0066B3] transition cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 flex items-start gap-2.5 text-xs font-semibold text-red-700">
          <ShieldAlert className="w-4 h-4 text-[#E31E24] shrink-0 mt-0.5" />
          <span className="break-all">{errorMsg}</span>
        </div>
      )}

      {/* ===================================================================== */}
      {/* SECTION 1: TREND BULANAN RESUME PERFORMANCE (%) (CHART + PIVOT TABLE) */}
      {/* ===================================================================== */}
      <section className="w-full min-w-0 bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 border-b border-slate-200 bg-slate-50/70 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xs sm:text-sm font-extrabold uppercase tracking-wider text-slate-800">
            Trend Bulanan Resume Performance (%)
          </h2>
        </div>

        <div className="p-4 sm:p-5 space-y-5">
          {/* Line Chart */}
          <div className="w-full overflow-x-auto rounded-xl border border-slate-200 bg-slate-50">
            <div className="min-w-[680px] h-[360px] sm:h-[440px] p-4">
              {loading ? (
                <div className="h-full flex items-center justify-center text-xs text-slate-400">
                  Memuat grafik tren bulanan...
                </div>
              ) : chartSeries.length > 0 ? (
                <Line data={chartData} options={chartOptions} />
              ) : (
                <div className="h-full flex items-center justify-center text-xs text-slate-400">
                  Belum ada data Resume Performance.
                </div>
              )}
            </div>
          </div>

          {/* Pivot Table (Jan - Dec + AVG) */}
          <div className="w-full overflow-x-auto border border-slate-300 rounded-lg">
            <table className="w-full min-w-[720px] text-center border-collapse text-xs">
              <thead>
                <tr className="text-white font-bold uppercase tracking-wider bg-[#0079C2]">
                  <th className="py-2.5 px-3 border border-sky-700 text-left w-24 bg-[#0079C2] sticky left-0 z-10">
                    Tahun
                  </th>
                  {monthLabels.map((m) => (
                    <th key={m} className="py-2.5 px-2 border border-sky-700 bg-[#0079C2]">
                      {m}
                    </th>
                  ))}
                  <th className="py-2.5 px-2.5 border border-sky-700 bg-slate-900">
                    AVG
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {loading ? (
                  <tr>
                    <td colSpan={14} className="py-6 text-center text-slate-400">
                      Memuat tabel pivot...
                    </td>
                  </tr>
                ) : tableRows.length > 0 ? (
                  tableRows.map((row) => {
                    const vals = row.values ?? [];
                    const nonNull = vals.filter((v): v is number => v !== null);
                    const avgVal =
                      row.avg != null
                        ? row.avg
                        : nonNull.length > 0
                        ? Math.round(nonNull.reduce((a, b) => a + b, 0) / nonNull.length)
                        : null;
                    return (
                      <tr key={row.year} className="hover:bg-sky-50/60 transition">
                        <td className="py-2 px-3 border border-slate-300 font-extrabold text-slate-800 bg-slate-50 text-left sticky left-0 z-10">
                          {row.year}
                        </td>
                        {vals.map((val, idx) => (
                          <td
                            key={idx}
                            className={`py-2 px-2 border border-slate-300 font-semibold whitespace-nowrap ${
                              val !== null ? 'text-slate-800' : 'text-slate-300'
                            }`}
                          >
                            {val !== null ? `${val}%` : '-'}
                          </td>
                        ))}
                        <td className="py-2 px-2.5 border border-slate-300 font-extrabold text-slate-900 bg-slate-100 whitespace-nowrap">
                          {avgVal !== null ? `${avgVal}%` : '-'}
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={14} className="py-6 text-center text-slate-400">
                      Belum ada data Resume Performance.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* ===================================================================== */}
      {/* SECTION 2: RESUME PERFORMANCE NEW STORE (USIA 1 - 6 BULAN)            */}
      {/* ===================================================================== */}
      <section className="w-full min-w-0 bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="px-4 sm:px-5 py-3.5 border-b border-slate-200 bg-slate-50/70 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xs sm:text-sm font-extrabold uppercase tracking-wider text-slate-800">
            Resume Performance New Store (Usia 1–6 Bulan)
          </h2>
          <div className="flex flex-wrap items-center gap-2 sm:gap-3 text-[11px] text-slate-600">
            <span>
              SPD Cut-Off: <strong className="text-[#0079C2]">{spdCutOffLabel}</strong>
            </span>
            <span>&bull;</span>
            <span>
              P&amp;L Cut-Off: <strong className="text-[#E31E24]">{pnlCutOffLabel}</strong>
            </span>
          </div>
        </div>

        <div className="p-4 sm:p-5 space-y-4">
          {isSuperadmin && (
            <div className="p-3.5 rounded-xl bg-sky-50/70 border border-sky-200 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-bold text-slate-800">
                  Controller Filter Superadmin (Berlaku untuk Seluruh Role)
                </span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleResetSuperadminFilters}
                    disabled={loading}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-100 transition cursor-pointer disabled:opacity-50"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    Reset Default
                  </button>
                  <button
                    type="button"
                    onClick={handleApplySuperadminFilters}
                    disabled={loading}
                    className="px-3 py-1.5 rounded-lg bg-[#0079C2] text-white text-xs font-bold hover:bg-[#0066A4] transition cursor-pointer disabled:opacity-50"
                  >
                    Terapkan Filter
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {/* Filter Bulan GO (Multi-select) */}
                <div>
                  <label className="block text-[11px] font-bold text-slate-700 mb-1">
                    Bulan GO (Multi-Select)
                  </label>
                  <div className="max-h-28 overflow-y-auto p-2 rounded-lg bg-white border border-slate-300 flex flex-wrap gap-1.5">
                    {bulanGoOptions.length > 0 ? (
                      bulanGoOptions.map((bgo) => {
                        const checked = selectedBulanGo.includes(bgo);
                        return (
                          <button
                            key={bgo}
                            type="button"
                            onClick={() => handleToggleBulanGo(bgo)}
                            className={`px-2 py-1 rounded text-[11px] font-semibold border transition cursor-pointer ${
                              checked
                                ? 'bg-[#0079C2] text-white border-[#0079C2]'
                                : 'bg-slate-50 text-slate-700 border-slate-200 hover:border-slate-400'
                            }`}
                          >
                            {formatMonthYearUpper(bgo)}
                          </button>
                        );
                      })
                    ) : (
                      <span className="text-[11px] text-slate-400">Tidak ada opsi Bulan GO</span>
                    )}
                  </div>
                </div>

                {/* Filter Periode SPD */}
                <div>
                  <label
                    htmlFor="resume-periode-spd"
                    className="block text-[11px] font-bold text-slate-700 mb-1"
                  >
                    Periode SPD
                  </label>
                  <select
                    id="resume-periode-spd"
                    value={selectedPeriodeSpd}
                    onChange={(e) => setSelectedPeriodeSpd(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-800"
                  >
                    <option value="">Terbaru (Cut-Off Otomatis)</option>
                    {spdPeriodeOptions.map((per) => (
                      <option key={per} value={per}>
                        {formatMonthYearUpper(per)} ({per})
                      </option>
                    ))}
                  </select>
                </div>

                {/* Filter Periode PNL */}
                <div>
                  <label
                    htmlFor="resume-periode-pnl"
                    className="block text-[11px] font-bold text-slate-700 mb-1"
                  >
                    Periode PNL
                  </label>
                  <select
                    id="resume-periode-pnl"
                    value={selectedPeriodePnl}
                    onChange={(e) => setSelectedPeriodePnl(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-800"
                  >
                    <option value="">Terbaru (Cut-Off Otomatis)</option>
                    {pnlPeriodeOptions.map((per) => (
                      <option key={per} value={per}>
                        {formatMonthYearUpper(per)} ({per})
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          )}

          {loading ? (
            <div className="py-10 text-center text-xs text-slate-400">
              Menghitung performa toko baru dari Master Toko...
            </div>
          ) : newStoreRows.length > 0 ? (
            <>
              <div className="w-full overflow-x-auto border border-slate-400 rounded-lg">
                <table className="w-full min-w-[960px] text-center border-collapse text-xs leading-tight">
                  <thead>
                    <tr className="font-extrabold uppercase">
                      <th
                        rowSpan={2}
                        className="py-2.5 px-3 border border-slate-400 bg-slate-300 text-slate-900 sticky left-0 z-20"
                      >
                        Usia Toko
                      </th>
                      <th
                        rowSpan={2}
                        className="py-2.5 px-3 border border-slate-400 bg-slate-300 text-slate-900"
                      >
                        Bulan Opening
                      </th>
                      <th colSpan={4} className="py-2 px-2 border border-slate-400 bg-slate-900 text-white">
                        SPD {spdCutOffLabel}
                      </th>
                      <th colSpan={4} className="py-2 px-2 border border-slate-400 bg-slate-900 text-white">
                        PNL {pnlCutOffLabel}
                      </th>
                      <th colSpan={4} className="py-2 px-2 border border-slate-400 bg-slate-900 text-white">
                        Kuadran Performance
                      </th>
                    </tr>
                    <tr className="font-bold uppercase">
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">CAT</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">Jumlah Toko</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">Total</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">%</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">CAT</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">Jumlah Toko</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">Total</th>
                      <th className="py-2 px-2 border border-slate-400 bg-slate-200 text-slate-900">%</th>
                      <th className="py-2 px-2.5 border border-slate-400 bg-[#276F27] text-white">K I</th>
                      <th className="py-2 px-2.5 border border-slate-400 bg-[#FBC02D] text-slate-900">K II</th>
                      <th className="py-2 px-2.5 border border-slate-400 bg-[#95271D] text-white">K III</th>
                      <th className="py-2 px-2.5 border border-slate-400 bg-black text-white">K IV</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[...newStoreRows]
                      .sort((a, b) => (b.usia_bulan ?? 0) - (a.usia_bulan ?? 0))
                      .map((r) => (
                        <React.Fragment key={r.bulan_opening}>
                          <tr className="bg-white">
                            <td
                              rowSpan={2}
                              className="py-2 px-3 border border-slate-400 font-bold text-slate-900 whitespace-nowrap bg-white sticky left-0 z-10"
                            >
                              {r.usia_label}
                            </td>
                            <td
                              rowSpan={2}
                              className="py-2 px-3 border border-slate-400 font-bold text-slate-900 whitespace-nowrap"
                            >
                              {r.bulan_opening}
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 bg-[#266210] text-white font-bold">
                              OVER
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 font-semibold text-slate-800">
                              {r.spd_over}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-bold text-slate-900">
                              {r.spd_total}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-extrabold text-slate-900">
                              {r.spd_pct_over}%
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 bg-[#266210] text-white font-bold">
                              PROFIT
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 font-semibold text-slate-800">
                              {r.pnl_profit}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-bold text-slate-900">
                              {r.pnl_total}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-extrabold text-slate-900">
                              {r.pnl_pct_profit}%
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-semibold text-slate-900">
                              {r.k1}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-semibold text-slate-900">
                              {r.k2}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-semibold text-slate-900">
                              {r.k3}
                            </td>
                            <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-semibold text-slate-900">
                              {r.k4}
                            </td>
                          </tr>
                          <tr className="bg-white">
                            <td className="py-1.5 px-2.5 border border-slate-400 bg-[#8E1523] text-white font-bold">
                              UNDER
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 font-semibold text-slate-800">
                              {r.spd_under}
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 bg-[#8E1523] text-white font-bold">
                              LOSS
                            </td>
                            <td className="py-1.5 px-2.5 border border-slate-400 font-semibold text-slate-800">
                              {r.pnl_loss}
                            </td>
                          </tr>
                        </React.Fragment>
                      ))}
                  </tbody>
                  {newStoreTotal && (
                    <tfoot>
                      <tr className="font-extrabold text-slate-900 bg-slate-200 border-t-2 border-slate-500">
                        <td colSpan={2} className="py-2 px-3 border border-slate-400 uppercase bg-slate-200 sticky left-0 z-10">
                          TOTAL
                        </td>
                        <td colSpan={4} className="py-2 px-2.5 border border-slate-400">
                          {newStoreTotal.spd_total}
                        </td>
                        <td colSpan={4} className="py-2 px-2.5 border border-slate-400">
                          {newStoreTotal.pnl_total}
                        </td>
                        <td colSpan={4} className="py-2 px-2.5 border border-slate-400">
                          {newStoreTotal.k_total}
                        </td>
                      </tr>
                      <tr className="font-bold text-slate-900 bg-white">
                        <td
                          colSpan={2}
                          rowSpan={2}
                          className="py-2 px-3 border border-slate-400 font-extrabold uppercase bg-white sticky left-0 z-10"
                        >
                          TOTAL USIA 1-{newStoreRows.length || 6} BULAN
                        </td>
                        <td className="py-1.5 px-2.5 border border-slate-400 bg-[#266210] text-white font-bold">
                          OVER
                        </td>
                        <td className="py-1.5 px-2.5 border border-slate-400">{newStoreTotal.spd_over}</td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-extrabold">
                          {newStoreTotal.spd_total}
                        </td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-extrabold">
                          {newStoreTotal.spd_pct_over}%
                        </td>
                        <td className="py-1.5 px-2.5 border border-slate-400 bg-[#266210] text-white font-bold">
                          PROFIT
                        </td>
                        <td className="py-1.5 px-2.5 border border-slate-400">{newStoreTotal.pnl_profit}</td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-extrabold">
                          {newStoreTotal.pnl_total}
                        </td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400 font-extrabold">
                          {newStoreTotal.pnl_pct_profit}%
                        </td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400">{newStoreTotal.k1}</td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400">{newStoreTotal.k2}</td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400">{newStoreTotal.k3}</td>
                        <td rowSpan={2} className="py-2 px-2.5 border border-slate-400">{newStoreTotal.k4}</td>
                      </tr>
                      <tr className="font-bold text-slate-900 bg-white">
                        <td className="py-1.5 px-2.5 border border-slate-400 bg-[#8E1523] text-white font-bold">
                          UNDER
                        </td>
                        <td className="py-1.5 px-2.5 border border-slate-400">{newStoreTotal.spd_under}</td>
                        <td className="py-1.5 px-2.5 border border-slate-400 bg-[#8E1523] text-white font-bold">
                          LOSS
                        </td>
                        <td className="py-1.5 px-2.5 border border-slate-400">{newStoreTotal.pnl_loss}</td>
                      </tr>
                    </tfoot>
                  )}
                </table>
              </div>

              <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-[11px] text-slate-600 bg-slate-50 px-3.5 py-2 rounded-lg border border-slate-200">
                <span className="font-bold text-slate-700">Keterangan Kuadran:</span>
                <span>
                  <strong className="text-emerald-700">K I</strong> = SPD Over &amp; P&amp;L &ge; 0
                </span>
                <span>
                  <strong className="text-sky-700">K II</strong> = SPD Under &amp; P&amp;L &ge; 0
                </span>
                <span>
                  <strong className="text-amber-700">K III</strong> = SPD Over &amp; P&amp;L &lt; 0
                </span>
                <span>
                  <strong className="text-red-600">K IV</strong> = SPD Under &amp; P&amp;L &lt; 0
                </span>
              </div>
            </>
          ) : (
            <div className="py-10 text-center text-xs text-slate-400 border border-dashed border-slate-300 rounded-lg">
              Tidak ditemukan data toko baru (usia 1–6 bulan).
            </div>
          )}
        </div>
      </section>
    </div>
  );
};

export default DashboardResumePage;
