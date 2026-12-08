import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeft, ExternalLink, Filter, Search, Store } from 'lucide-react';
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

const getUnderCategory = (row: DrilldownStoreRow): string => {
  if (row.status === 'OVER') return 'OVER';
  if (row.status === 'NOT OPENED') return 'NOT OPENED';
  const u = row.pct_under ?? 0;
  if (u <= 10) return 'A (1-10%)';
  if (u <= 20) return 'B (11-20%)';
  if (u <= 30) return 'C (21-30%)';
  if (u <= 40) return 'D (31-40%)';
  if (u <= 50) return 'E (41-50%)';
  return 'F (>50%)';
};

export const DrilldownStoreListPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [data, setData] = useState<DrilldownResponse | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'OVER' | 'UNDER' | 'NOT OPENED'>('ALL');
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

  const selectedEntityTitle = useMemo(() => {
    const cab = searchParams.getAll('cabang');
    const locam = searchParams.getAll('locam');
    const rlm = searchParams.getAll('rlm');
    const sm = searchParams.getAll('sm');
    const sType = searchParams.get('store_type');
    const dom = searchParams.get('domain');
    const modis = searchParams.get('modis');

    if (cab.length) return `Cabang ${cab.join(', ')}`;
    if (locam.length) return `LOCAM ${locam.join(', ')}`;
    if (rlm.length) return `RLM ${rlm.join(', ')}`;
    if (sm.length) return `SM ${sm.join(', ')}`;
    if (sType) return `Tipe Toko ${sType}`;
    if (dom) return `Domain ${dom}`;
    if (modis) return `Kategori Modis ${modis}`;
    return 'Seluruh Entitas Terfilter';
  }, [searchParams]);

  const contextBadges = useMemo(() => {
    const badges: string[] = [];
    if (data?.active_periode_spd) {
      badges.push(`Periode SPD: ${formatPeriodLabel(data.active_periode_spd, data.granularity)}`);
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
    if (bucket) badges.push(`Kategori Under: ${bucket}`);
    if (bGo.length) {
      badges.push(bGo.includes('ALL') ? 'Bulan GO: ALL' : `Bulan GO: ${bGo.length} bulan`);
    }
    return badges;
  }, [searchParams, data]);

  const filteredRows = useMemo(() => {
    const rows = data?.rows || [];
    const q = searchTerm.trim().toLowerCase();
    return rows.filter((r) => {
      if (statusFilter !== 'ALL' && r.status !== statusFilter) return false;
      if (!q) return true;
      return (
        r.kdtk.toLowerCase().includes(q) ||
        r.store_name.toLowerCase().includes(q) ||
        r.branch_id.toLowerCase().includes(q) ||
        r.sm.toLowerCase().includes(q) ||
        r.rlm.toLowerCase().includes(q) ||
        r.locam.toLowerCase().includes(q)
      );
    });
  }, [data, searchTerm, statusFilter]);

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
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading || authLoading}
        title="Memuat Daftar Toko"
        subtitle="Menarik rincian toko sesuai baris entitas yang dipilih..."
      />

      {/* Card 1: Header (Selaras dengan Overview) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="text-lg md:text-xl font-bold text-slate-900">
              Detail Daftar Toko — {selectedEntityTitle}
            </h1>
            <p className="text-xs md:text-sm text-slate-500 mt-0.5">
              Rincian performa New Store Reguler (klik tombol DETAIL untuk membuka Store Overview per toko)
            </p>
          </div>

          <button
            type="button"
            onClick={handleBack}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-bold text-slate-700 hover:bg-slate-50 cursor-pointer self-start sm:self-auto shrink-0"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Kembali
          </button>
        </div>
      </div>

      {/* Card 2: Pencarian & Quick Filter Status */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div className="relative w-full md:w-80">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Cari KDTK / Nama Toko / Cabang / SM..."
              className="w-full h-9 rounded-lg border border-slate-300 pl-8 pr-3 text-xs font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {(['ALL', 'OVER', 'UNDER', 'NOT OPENED'] as const).map((st) => {
              const count =
                st === 'ALL'
                  ? data?.summary.total ?? 0
                  : st === 'OVER'
                  ? data?.summary.over ?? 0
                  : st === 'UNDER'
                  ? data?.summary.under ?? 0
                  : data?.summary.not_opened ?? 0;
              const active = statusFilter === st;
              return (
                <button
                  key={st}
                  type="button"
                  onClick={() => setStatusFilter(st)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold transition cursor-pointer ${
                    active
                      ? 'bg-[#0066B3] text-white'
                      : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                  }`}
                >
                  {st} ({count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Filter Aktif dalam satu card container */}
        <div className="flex flex-wrap items-center gap-1.5 mt-3 pt-3 border-t border-slate-100">
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 mr-1">
            <Filter className="w-3 h-3" /> Filter Aktif:
          </span>
          {contextBadges.length === 0 ? (
            <span className="text-xs text-slate-500">Semua Data</span>
          ) : (
            contextBadges.map((b) => (
              <span
                key={b}
                className="inline-flex items-center rounded-full bg-blue-50 border border-blue-200 px-2.5 py-0.5 text-xs font-semibold text-blue-800"
              >
                {b}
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

      {/* Card 4: Tabel 8 Kolom */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 bg-slate-50/80 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Store className="w-4 h-4 text-[#0066B3]" />
            <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
              Daftar Toko — {selectedEntityTitle}
            </h2>
          </div>
          <span className="text-xs font-semibold text-slate-500">
            {filteredRows.length} Toko
          </span>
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
                  const categoryLabel = getUnderCategory(row);
                  const isOver = row.status === 'OVER';
                  const isNotOpened = row.status === 'NOT OPENED';
                  return (
                    <tr key={row.kdtk} className="hover:bg-blue-50/40 transition-colors">
                      {/* 1. KDTK */}
                      <td className="sticky left-0 z-10 bg-white px-3 py-2.5 font-mono font-bold text-[#0066B3] border-r border-slate-200">
                        {row.kdtk}
                      </td>

                      {/* 2. NAMA TOKO */}
                      <td className="px-3 py-2.5 font-semibold text-slate-800 border-r border-slate-200 max-w-[240px] truncate">
                        {row.store_name}
                      </td>

                      {/* 3. CAB(SM/RLM/LOCAM) */}
                      <td className="px-3 py-2.5 border-r border-slate-200">
                        <div className="font-bold text-slate-800">{row.branch_id}</div>
                        <div className="text-[11px] text-slate-500">
                          {row.sm} / {row.rlm} / {row.locam}
                        </div>
                      </td>

                      {/* 4. FORMAT/TIPE/DOMAIN */}
                      <td className="px-3 py-2.5 border-r border-slate-200">
                        <div className="font-semibold text-slate-800">
                          {row.store_format || 'REG'} • {row.store_type}
                        </div>
                        <div className="text-[11px] text-slate-500">{row.domain}</div>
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
                        <div className="font-mono font-bold text-slate-900">
                          {formatNumberId(row.spd)}
                        </div>
                        <div className="mt-0.5 flex items-center justify-end gap-1.5">
                          <span className="font-mono text-[11px] text-slate-500">
                            {row.achievement_pct.toFixed(1)}%
                          </span>
                          <span
                            className={`inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-extrabold ${
                              isOver
                                ? 'bg-emerald-100 text-emerald-800'
                                : isNotOpened
                                ? 'bg-amber-100 text-amber-800'
                                : 'bg-red-100 text-red-800'
                            }`}
                          >
                            {categoryLabel}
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
