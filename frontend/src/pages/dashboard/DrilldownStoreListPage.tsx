import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ExternalLink, Filter, Store } from 'lucide-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import apiClient from '../../api/client';
import { LoadingModal } from '../../components/layout/LoadingModal';
import { useAuth } from '../../context/AuthContext';

interface DrilldownStoreRow {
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
  investasi: number | null;
}

interface DrilldownResponse {
  source: string;
  granularity: 'monthly' | 'weekly';
  active_periode_spd: string | null;
  modis: string | null;
  status: string | null;
  under_bucket: string | null;
  row_count: number;
  summary: {
    over: number;
    under: number;
    not_opened: number;
    total: number;
    total_investasi: number;
  };
  rows: DrilldownStoreRow[];
}

const UNDER_BUCKET_STYLES = {
  A: { backgroundColor: '#E1E100', color: '#000000' },
  B: { backgroundColor: '#FFDD9C', color: '#000000' },
  C: { backgroundColor: '#F9B637', color: '#000000' },
  D: { backgroundColor: '#FB6C00', color: '#000000' },
  E: { backgroundColor: '#E73F1E', color: '#FFFFFF' },
  F: { backgroundColor: '#000000', color: '#FFFFFF' },
} as const;

const formatNumberId = (val: number | null | undefined) => {
  if (val === null || val === undefined) return '-';
  return new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }).format(val);
};

const formatPeriodLabel = (isoDate: string | null, granularity: 'monthly' | 'weekly') => {
  if (!isoDate) return '-';
  const d = new Date(`${isoDate}T00:00:00`);
  if (granularity === 'weekly') {
    return d.toLocaleDateString('en-US', { day: '2-digit', month: 'short', year: 'numeric' }).toUpperCase();
  }
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

const getUnderBucketLabel = (pctUnder: number): 'A' | 'B' | 'C' | 'D' | 'E' | 'F' => {
  if (pctUnder <= 10) return 'A';
  if (pctUnder <= 20) return 'B';
  if (pctUnder <= 30) return 'C';
  if (pctUnder <= 40) return 'D';
  if (pctUnder <= 50) return 'E';
  return 'F';
};

export const DrilldownStoreListPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [data, setData] = useState<DrilldownResponse | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const queryString = searchParams.toString();

  useEffect(() => {
    if (authLoading || !user) return;
    let active = true;

    const loadDrilldown = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await apiClient.get<DrilldownResponse>(
          `/dashboard/drilldown-stores/${queryString ? `?${queryString}` : ''}`
        );
        if (active) setData(res.data);
      } catch (err: any) {
        if (active) {
          setError(err?.response?.data?.detail || 'Gagal memuat daftar toko drilldown.');
        }
      } finally {
        if (active) setLoading(false);
      }
    };

    loadDrilldown();
    return () => {
      active = false;
    };
  }, [authLoading, user, queryString]);

  const contextBadges = useMemo(() => {
    const badges: string[] = [];
    const src = searchParams.get('source');
    if (src) badges.push(`Sumber: ${src.toUpperCase()}`);
    if (data?.active_periode_spd) {
      badges.push(`Periode: ${formatPeriodLabel(data.active_periode_spd, data.granularity)}`);
    }
    const sm = searchParams.getAll('sm');
    const rlm = searchParams.getAll('rlm');
    const locam = searchParams.getAll('locam');
    const cab = searchParams.getAll('cabang');
    const sType = searchParams.get('store_type');
    const dom = searchParams.get('domain');
    const modis = searchParams.get('modis');
    const st = searchParams.get('status');
    const bucket = searchParams.get('under_bucket');
    const bGo = searchParams.getAll('bulan_go');

    if (sm.length) badges.push(`SM: ${sm.join(', ')}`);
    if (rlm.length) badges.push(`RLM: ${rlm.join(', ')}`);
    if (locam.length) badges.push(`LOCAM: ${locam.join(', ')}`);
    if (cab.length) badges.push(`CABANG: ${cab.join(', ')}`);
    if (sType) badges.push(`Tipe Toko: ${sType}`);
    if (dom) badges.push(`Domain: ${dom}`);
    if (modis) badges.push(`Modis: ${modis}`);
    if (st) badges.push(`Status: ${st}`);
    if (bucket) badges.push(`Bucket Under: ${bucket}`);
    if (bGo.length) badges.push(`Bulan GO: ${bGo.length} bulan`);
    return badges;
  }, [searchParams, data]);

  const filteredRows = useMemo(() => {
    const rows = data?.rows || [];
    const q = searchTerm.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter(
      (r) =>
        r.kdtk.toLowerCase().includes(q) ||
        r.store_name.toLowerCase().includes(q) ||
        r.branch_id.toLowerCase().includes(q) ||
        (r.domain || '').toLowerCase().includes(q)
    );
  }, [data, searchTerm]);

  const handleBack = () => {
    const returnTo = searchParams.get('return_to');
    if (returnTo) {
      navigate(returnTo);
      return;
    }
    if (window.history.length > 1) {
      navigate(-1);
    } else {
      navigate('/dashboard/overview');
    }
  };

  return (
    <div className="space-y-4">
      <LoadingModal
        isOpen={loading || authLoading}
        title="Memuat Daftar Toko Drilldown"
        subtitle="Menarik rincian toko sesuai konteks filter..."
      />

      {/* Card 1: Header + Tombol Kembali */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-start gap-3">
            <button
              type="button"
              onClick={handleBack}
              className="mt-0.5 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 hover:bg-slate-50 cursor-pointer shrink-0"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Kembali
            </button>
            <div>
              <h1 className="text-lg md:text-xl font-bold text-slate-900">
                Drilldown Daftar Toko
              </h1>
              <p className="text-xs text-slate-500 mt-0.5">
                Rincian performa toko baru reguler berdasarkan entitas dan filter aktif
              </p>
            </div>
          </div>

          <div className="w-full sm:w-64">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Cari KDTK / Nama Toko / Cabang..."
              className="w-full h-9 rounded-lg border border-slate-300 px-3 text-xs font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            />
          </div>
        </div>

        {/* Context Filter Chips */}
        {contextBadges.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 mt-3 pt-3 border-t border-slate-100">
            <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 mr-1">
              <Filter className="w-3 h-3" /> Filter Aktif:
            </span>
            {contextBadges.map((b) => (
              <span
                key={b}
                className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-[11px] font-semibold text-blue-800"
              >
                {b}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Summary KPI Cards */}
      {data && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="bg-white rounded-xl border border-slate-200 p-3.5 shadow-2xs">
            <div className="text-[11px] font-bold uppercase text-slate-500">Total Toko</div>
            <div className="text-xl font-extrabold text-slate-900 mt-1">{data.summary.total}</div>
          </div>
          <div className="bg-white rounded-xl border border-emerald-200 p-3.5 shadow-2xs">
            <div className="text-[11px] font-bold uppercase text-emerald-700">OVER</div>
            <div className="text-xl font-extrabold text-emerald-700 mt-1">{data.summary.over}</div>
          </div>
          <div className="bg-white rounded-xl border border-red-200 p-3.5 shadow-2xs">
            <div className="text-[11px] font-bold uppercase text-red-700">UNDER</div>
            <div className="text-xl font-extrabold text-red-600 mt-1">{data.summary.under}</div>
          </div>
          <div className="bg-white rounded-xl border border-amber-200 p-3.5 shadow-2xs">
            <div className="text-[11px] font-bold uppercase text-amber-700">Not Opened</div>
            <div className="text-xl font-extrabold text-amber-600 mt-1">{data.summary.not_opened}</div>
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Tabel Daftar Toko (8 Kolom Wajib) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Store className="w-4 h-4 text-[#0066B3]" />
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
              Daftar Toko ({filteredRows.length})
            </h2>
          </div>
          {data?.modis && (
            <span className="text-xs font-bold text-[#0066B3]">
              Metrik Modis: {data.modis}
            </span>
          )}
        </div>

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
                  {data?.modis ? `SPDRAB ${data.modis}` : 'SPDRAB'}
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
              {filteredRows.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-400">
                    Tidak ada data toko yang sesuai filter.
                  </td>
                </tr>
              ) : (
                filteredRows.map((row) => {
                  const diff = (row.spd || 0) - (row.spdrab || 0);
                  const bucket =
                    row.status === 'UNDER'
                      ? row.under_bucket || getUnderBucketLabel(row.pct_under || 0)
                      : null;
                  const catLabel =
                    row.status === 'OVER'
                      ? 'OVER'
                      : row.status === 'UNDER'
                      ? `UNDER (${bucket})`
                      : 'NOT OPENED';

                  return (
                    <tr key={row.kdtk} className="hover:bg-blue-50/40 transition-colors">
                      {/* 1. KDTK */}
                      <td className="sticky left-0 z-10 bg-white px-3 py-2.5 font-mono font-bold text-[#0066B3] border-r border-slate-200">
                        {row.kdtk}
                      </td>

                      {/* 2. NAMA TOKO */}
                      <td className="px-3 py-2.5 font-semibold text-slate-800 border-r border-slate-200 max-w-[230px] truncate">
                        {row.store_name}
                      </td>

                      {/* 3. CAB(SM/RLM/LOCAM) */}
                      <td className="px-3 py-2.5 text-slate-700 border-r border-slate-200">
                        <span className="font-bold text-slate-900">{row.branch_id}</span>{' '}
                        <span className="text-slate-500">
                          ({row.sm || '-'} / {row.rlm || '-'} / {row.locam || '-'})
                        </span>
                      </td>

                      {/* 4. FORMAT/TIPE/DOMAIN */}
                      <td className="px-3 py-2.5 text-slate-700 border-r border-slate-200">
                        {row.store_format || 'REG'} / {row.store_type || '-'} / {row.domain || '-'}
                      </td>

                      {/* 5. TGLGO */}
                      <td className="px-3 py-2.5 text-center font-mono text-slate-700 border-r border-slate-200">
                        {row.tglbuka || '-'}
                      </td>

                      {/* 6. SPDRAB */}
                      <td className="px-3 py-2.5 text-right font-mono text-slate-700 border-r border-slate-200">
                        {formatNumberId(row.spdrab)}
                      </td>

                      {/* 7. SPDTERAKHIR/RANGE/CAT */}
                      <td className="px-3 py-2.5 text-right border-r border-slate-200">
                        <div className="inline-flex items-center justify-end gap-2">
                          <span className="font-mono font-bold text-slate-900">
                            {formatNumberId(row.spd)}
                          </span>
                          <span
                            className={`font-mono text-[11px] font-semibold ${
                              diff > 0 ? 'text-emerald-700' : 'text-red-600'
                            }`}
                          >
                            ({diff > 0 ? '+' : ''}
                            {formatNumberId(diff)} | {row.achievement_pct.toFixed(1)}%)
                          </span>
                          <span
                            style={
                              bucket
                                ? UNDER_BUCKET_STYLES[bucket as keyof typeof UNDER_BUCKET_STYLES]
                                : undefined
                            }
                            className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-extrabold ${
                              row.status === 'OVER'
                                ? 'bg-emerald-100 text-emerald-800'
                                : row.status === 'NOT OPENED'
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
                            navigate(`/store-analysis/overview/${encodeURIComponent(row.kdtk)}`)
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
    </div>
  );
};

export default DrilldownStoreListPage;
