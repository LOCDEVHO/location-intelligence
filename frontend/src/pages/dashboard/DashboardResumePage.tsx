import React, { useEffect, useMemo, useState } from 'react';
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
import { RefreshCw, ShieldAlert } from 'lucide-react';
import apiClient from '../../api/client';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

interface TrendTableRow {
  year: number;
  values: (number | null)[];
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

interface ResumeResponse {
  trend_data?: TrendData;
  new_store?: {
    spd_periode: string | null;
    pnl_periode: string | null;
    rows: NewStoreRow[];
    total: NewStoreTotal | null;
  };
  supabase_error?: string | null;
}

function formatMonthYearUpper(isoDate: string | null | undefined): string {
  if (!isoDate) return '-';
  const dt = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(dt.getTime())) return isoDate;
  return dt.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
}

export const DashboardResumePage: React.FC = () => {
  const [data, setData] = useState<ResumeResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchResume = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await apiClient.get<ResumeResponse>('/dashboard/resume/');
      const payload = res.data;

      if (!payload || typeof payload !== 'object') {
        setData(null);
        setErrorMsg('Format respons API Dashboard Resume tidak valid.');
        return;
      }

      setData(payload);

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
  };

  useEffect(() => {
    fetchResume();
  }, []);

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
            onClick={fetchResume}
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
            1. Trend Bulanan Resume Performance (%)
          </h2>
          <span className="text-[11px] font-semibold text-slate-500">Geser ke samping pada layar kecil &rarr;</span>
        </div>

        <div className="p-4 sm:p-5 space-y-5">
          {/* Line Chart: Horizontal Scrollable pada layar sempit */}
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

          {/* Pivot Table (Jan - Dec): Horizontal Scrollable + Sticky Kolom Tahun */}
          <div className="w-full overflow-x-auto border border-slate-300 rounded-lg">
            <table className="w-full min-w-[680px] text-center border-collapse text-xs">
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
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {loading ? (
                  <tr>
                    <td colSpan={13} className="py-6 text-center text-slate-400">
                      Memuat tabel pivot...
                    </td>
                  </tr>
                ) : tableRows.length > 0 ? (
                  tableRows.map((row) => (
                    <tr key={row.year} className="hover:bg-sky-50/60 transition">
                      <td className="py-2 px-3 border border-slate-300 font-extrabold text-slate-800 bg-slate-50 text-left sticky left-0 z-10">
                        {row.year}
                      </td>
                      {(row.values ?? []).map((val, idx) => (
                        <td
                          key={idx}
                          className={`py-2 px-2 border border-slate-300 font-semibold whitespace-nowrap ${
                            val !== null ? 'text-slate-800' : 'text-slate-300'
                          }`}
                        >
                          {val !== null ? `${val}%` : '-'}
                        </td>
                      ))}
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={13} className="py-6 text-center text-slate-400">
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
            2. Resume Performance New Store (Usia 1–6 Bulan)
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

        <div className="p-4 sm:p-5">
          {loading ? (
            <div className="py-10 text-center text-xs text-slate-400">
              Menghitung performa toko baru dari Master Toko...
            </div>
          ) : newStoreRows.length > 0 ? (
            <>
              <div className="w-full overflow-x-auto border border-slate-400 rounded-lg">
                <table className="w-full min-w-[920px] text-center border-collapse text-xs leading-tight">
                  <thead>
                    {/* Group Header Row 1 */}
                    <tr className="font-extrabold uppercase text-white bg-[#0079C2]">
                      <th
                        rowSpan={2}
                        className="py-2.5 px-3 border border-sky-800 bg-[#0079C2] sticky left-0 z-20 text-left"
                      >
                        Bulan Opening
                      </th>
                      <th rowSpan={2} className="py-2.5 px-2.5 border border-sky-800 bg-[#0079C2]">
                        Usia Toko
                      </th>
                      <th colSpan={4} className="py-2 px-2 border border-sky-800 bg-[#0079C2]">
                        SPD ({spdCutOffLabel})
                      </th>
                      <th colSpan={4} className="py-2 px-2 border border-sky-800 bg-[#0066A4]">
                        P&amp;L Cut Off ({pnlCutOffLabel})
                      </th>
                      <th colSpan={5} className="py-2 px-2 border border-sky-800 bg-[#005487]">
                        Kuadran Performance
                      </th>
                    </tr>
                    {/* Sub-Header Row 2 */}
                    <tr className="font-bold uppercase text-slate-900">
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#D9EDF8]">Over</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#D9EDF8]">Under</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#B8DFF5]">Total</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#B8DFF5]">% Over</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#E2EFDA]">Profit</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#E2EFDA]">Loss</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#C6E0B4]">Total</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#C6E0B4]">% Profit</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#FFF2CC]">K I</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#FFF2CC]">K II</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#FFF2CC]">K III</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#FFF2CC]">K IV</th>
                      <th className="py-2 px-2.5 border border-slate-300 bg-[#FFE699]">Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {newStoreRows.map((r) => (
                      <tr key={r.bulan_opening} className="hover:bg-sky-50/50 transition">
                        <td className="py-2 px-3 border border-slate-300 font-bold text-slate-800 text-left whitespace-nowrap bg-white sticky left-0 z-10">
                          {r.bulan_opening}
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 font-semibold text-slate-700 whitespace-nowrap">
                          {r.usia_label}
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 text-emerald-700 font-semibold">
                          {r.spd_over}
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 text-red-600 font-semibold">
                          {r.spd_under}
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 font-bold bg-slate-50">{r.spd_total}</td>
                        <td className="py-2 px-2.5 border border-slate-300 font-extrabold text-[#0079C2] bg-[#EDF6FC]">
                          {r.spd_pct_over}%
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 text-emerald-700 font-semibold">
                          {r.pnl_profit}
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 text-red-600 font-semibold">
                          {r.pnl_loss}
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 font-bold bg-slate-50">{r.pnl_total}</td>
                        <td className="py-2 px-2.5 border border-slate-300 font-extrabold text-emerald-800 bg-[#EEF5E9]">
                          {r.pnl_pct_profit}%
                        </td>
                        <td className="py-2 px-2.5 border border-slate-300 font-semibold text-emerald-700">{r.k1}</td>
                        <td className="py-2 px-2.5 border border-slate-300 font-semibold text-sky-700">{r.k2}</td>
                        <td className="py-2 px-2.5 border border-slate-300 font-semibold text-amber-700">{r.k3}</td>
                        <td className="py-2 px-2.5 border border-slate-300 font-semibold text-red-600">{r.k4}</td>
                        <td className="py-2 px-2.5 border border-slate-300 font-bold bg-slate-50">{r.k_total}</td>
                      </tr>
                    ))}
                  </tbody>
                  {newStoreTotal && (
                    <tfoot>
                      <tr className="font-extrabold text-slate-900 border-t-2 border-slate-500 bg-[#FFF2CC]">
                        <td
                          colSpan={2}
                          className="py-2.5 px-3 border border-slate-400 text-left uppercase bg-[#FFF2CC] sticky left-0 z-10"
                        >
                          Total Usia 1–6 Bulan
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-emerald-800">
                          {newStoreTotal.spd_over}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-red-700">
                          {newStoreTotal.spd_under}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400">{newStoreTotal.spd_total}</td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-[#0079C2]">
                          {newStoreTotal.spd_pct_over}%
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-emerald-800">
                          {newStoreTotal.pnl_profit}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-red-700">
                          {newStoreTotal.pnl_loss}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400">{newStoreTotal.pnl_total}</td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-emerald-800">
                          {newStoreTotal.pnl_pct_profit}%
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-emerald-800">
                          {newStoreTotal.k1}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-sky-800">
                          {newStoreTotal.k2}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-amber-800">
                          {newStoreTotal.k3}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400 text-red-700">
                          {newStoreTotal.k4}
                        </td>
                        <td className="py-2.5 px-2.5 border border-slate-400">{newStoreTotal.k_total}</td>
                      </tr>
                    </tfoot>
                  )}
                </table>
              </div>

              {/* Keterangan Kuadran */}
              <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-[11px] text-slate-600 bg-slate-50 px-3.5 py-2 rounded-lg border border-slate-200">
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
