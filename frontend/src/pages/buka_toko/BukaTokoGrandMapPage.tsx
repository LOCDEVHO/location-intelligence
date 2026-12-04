import React, { useEffect, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Filter,
  Loader2,
  LocateFixed,
  Search,
  ShieldCheck,
} from 'lucide-react';
import apiClient from '../../api/client';

interface GrandMapItem {
  kode_gm: string;
  locam: string | null;
  cab: string | null;
  nama_grand_map: string;
  kota_kab: string | null;
  kecamatan: string | null;
  desa_kelurahan: string | null;
  koordinat: string | null;
  domain: string | null;
  perijinan: string | null;
  epipoint: string | null;
  coding: string | null;
  evaluasi_am_ho: string | null;
  progress: string | null;
  on_off_gm: string | null;
  nama_ulok: string | null;
  koordinat_ulok: string | null;
  jarak_m: string | null;
  kdtk: string | null;
  nama_toko: string | null;
  manager: string | null;
  supervisor: string | null;
  surveyor_finder: string | null;
}

interface ScopedGrandMapResponse {
  items: GrandMapItem[];
  pagination: {
    page: number;
    page_size: number;
    total_count: number;
    total_pages: number;
  };
  meta: {
    role: string;
    visible_filters: {
      sm: boolean;
      rlm: boolean;
      locam: boolean;
      cab: boolean;
    };
    locked_cab: string | null;
  };
  filters: {
    selected: {
      sm: string;
      rlm: string;
      locam: string;
      cab: string;
      on_off_gm: string;
      perijinan: string;
    };
    options: {
      sm: string[];
      rlm: string[];
      locam: string[];
      cab: string[];
      on_off_gm: string[];
      perijinan: string[];
    };
  };
}

export const BukaTokoGrandMapPage: React.FC = () => {
  const [data, setData] = useState<ScopedGrandMapResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string>('');

  const [q, setQ] = useState<string>('');
  const [sm, setSm] = useState<string>('');
  const [rlm, setRlm] = useState<string>('');
  const [locam, setLocam] = useState<string>('');
  const [cab, setCab] = useState<string>('');
  const [onOffGm, setOnOffGm] = useState<string>('');
  const [perijinan, setPerijinan] = useState<string>('');
  const [page, setPage] = useState<number>(1);

  const fetchGrandMap = async (override?: {
    page?: number;
    q?: string;
    sm?: string;
    rlm?: string;
    locam?: string;
    cab?: string;
    on_off_gm?: string;
    perijinan?: string;
  }) => {
    setLoading(true);
    setError('');
    try {
      const targetPage = override?.page ?? page;
      const targetQ = override?.q !== undefined ? override.q : q;
      const targetSm = override?.sm !== undefined ? override.sm : sm;
      const targetRlm = override?.rlm !== undefined ? override.rlm : rlm;
      const targetLocam = override?.locam !== undefined ? override.locam : locam;
      const targetCab = override?.cab !== undefined ? override.cab : cab;
      const targetOnOff = override?.on_off_gm !== undefined ? override.on_off_gm : onOffGm;
      const targetPerijinan = override?.perijinan !== undefined ? override.perijinan : perijinan;

      const params: Record<string, string | number> = {
        page: targetPage,
        page_size: 25,
      };
      if (targetQ.trim()) params.q = targetQ.trim();
      if (targetSm) params.sm = targetSm;
      if (targetRlm) params.rlm = targetRlm;
      if (targetLocam) params.locam = targetLocam;
      if (targetCab) params.cab = targetCab;
      if (targetOnOff) params.on_off_gm = targetOnOff;
      if (targetPerijinan) params.perijinan = targetPerijinan;

      const resp = await apiClient.get<ScopedGrandMapResponse>('/buka-toko/gm/', { params });
      const payload = resp.data;
      setData(payload);
      setPage(payload.pagination.page);
      setSm(payload.filters.selected.sm || '');
      setRlm(payload.filters.selected.rlm || '');
      setLocam(payload.filters.selected.locam || '');
      setCab(payload.filters.selected.cab || '');
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Gagal memuat data Grand Map.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGrandMap({ page: 1 });
  }, []);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchGrandMap({ page: 1 });
  };

  const handleReset = () => {
    setQ('');
    setSm('');
    setRlm('');
    setLocam('');
    setCab('');
    setOnOffGm('');
    setPerijinan('');
    fetchGrandMap({
      page: 1,
      q: '',
      sm: '',
      rlm: '',
      locam: '',
      cab: '',
      on_off_gm: '',
      perijinan: '',
    });
  };

  const buildMapsUrl = (coord: string | null) => {
    if (!coord) return null;
    const cleaned = coord.replace(/\s+/g, '');
    if (!cleaned.includes(',')) return null;
    return `https://www.google.com/maps?q=${encodeURIComponent(cleaned)}`;
  };

  const visibleFilters = data?.meta.visible_filters;
  const pagination = data?.pagination;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-brand-blue/10 text-brand-blue shrink-0">
            <LocateFixed className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">
                Grand Map (GM)
              </h1>
              {data && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-brand-blue/10 text-brand-blue">
                  <ShieldCheck className="w-3 h-3" />
                  Scope: {data.meta.role}
                  {data.meta.locked_cab ? ` (${data.meta.locked_cab})` : ''}
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Direktori Titik Potensi Grand Map dalam Cakupan Wilayah Anda — Total{' '}
              <span className="font-bold text-slate-800">
                {(pagination?.total_count ?? 0).toLocaleString('id-ID')}
              </span>{' '}
              titik
            </p>
          </div>
        </div>
      </div>

      {/* Filter & Search Card */}
      <form
        onSubmit={handleSearchSubmit}
        className="bg-white rounded-xl border border-slate-200 p-4 shadow-xs space-y-3"
      >
        <div className="flex items-center gap-2 text-xs font-bold text-slate-700 uppercase tracking-wider">
          <Filter className="w-3.5 h-3.5 text-brand-blue" />
          <span>Pencarian &amp; Filter Wilayah</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="sm:col-span-2">
            <label className="block text-[11px] font-bold text-slate-600 mb-1">
              Cari Kode GM / Nama GM / ULOK / KDTK / Kecamatan
            </label>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Ketik kata kunci pencarian..."
                className="w-full pl-8 pr-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-brand-blue"
              />
            </div>
          </div>

          {visibleFilters?.sm && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">SM</label>
              <select
                value={sm}
                onChange={(e) => {
                  const v = e.target.value;
                  setSm(v);
                  setRlm('');
                  setLocam('');
                  setCab('');
                  fetchGrandMap({ page: 1, sm: v, rlm: '', locam: '', cab: '' });
                }}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value="">Semua SM</option>
                {(data?.filters.options.sm ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters?.rlm && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">RLM</label>
              <select
                value={rlm}
                onChange={(e) => {
                  const v = e.target.value;
                  setRlm(v);
                  setLocam('');
                  setCab('');
                  fetchGrandMap({ page: 1, rlm: v, locam: '', cab: '' });
                }}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value="">Semua RLM</option>
                {(data?.filters.options.rlm ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters?.locam && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">LOCAM</label>
              <select
                value={locam}
                onChange={(e) => {
                  const v = e.target.value;
                  setLocam(v);
                  setCab('');
                  fetchGrandMap({ page: 1, locam: v, cab: '' });
                }}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value="">Semua LOCAM</option>
                {(data?.filters.options.locam ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          {visibleFilters?.cab && (
            <div>
              <label className="block text-[11px] font-bold text-slate-600 mb-1">CAB</label>
              <select
                value={cab}
                onChange={(e) => {
                  const v = e.target.value;
                  setCab(v);
                  fetchGrandMap({ page: 1, cab: v });
                }}
                className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
              >
                <option value="">Semua Cabang</option>
                {(data?.filters.options.cab ?? []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="block text-[11px] font-bold text-slate-600 mb-1">ON / OFF GM</label>
            <select
              value={onOffGm}
              onChange={(e) => {
                const v = e.target.value;
                setOnOffGm(v);
                fetchGrandMap({ page: 1, on_off_gm: v });
              }}
              className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="">Semua Status</option>
              {(data?.filters.options.on_off_gm ?? []).map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-bold text-slate-600 mb-1">Perijinan</label>
            <select
              value={perijinan}
              onChange={(e) => {
                const v = e.target.value;
                setPerijinan(v);
                fetchGrandMap({ page: 1, perijinan: v });
              }}
              className="w-full px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white"
            >
              <option value="">Semua Perijinan</option>
              {(data?.filters.options.perijinan ?? []).map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end gap-2">
            <button
              type="submit"
              disabled={loading}
              className="flex-1 px-4 py-2 rounded-lg text-xs font-bold bg-brand-blue text-white hover:bg-[#005291] transition cursor-pointer"
            >
              Cari
            </button>
            <button
              type="button"
              onClick={handleReset}
              disabled={loading}
              className="px-3 py-2 rounded-lg text-xs font-semibold border border-slate-300 text-slate-600 hover:bg-slate-50 transition cursor-pointer"
            >
              Reset
            </button>
          </div>
        </div>
      </form>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-xs font-semibold text-red-700">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        {loading && !data ? (
          <div className="py-16 flex flex-col items-center justify-center text-slate-500 gap-2">
            <Loader2 className="w-6 h-6 animate-spin text-brand-blue" />
            <span className="text-xs font-semibold">Memuat data Grand Map...</span>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-max min-w-full border-collapse text-xs">
              <thead>
                <tr className="bg-brand-blue text-white text-[11px] font-bold uppercase tracking-wider">
                  <th className="sticky left-0 z-20 bg-brand-blue px-3 py-2.5 text-left border-r border-sky-700">
                    Kode GM
                  </th>
                  <th className="px-3 py-2.5 text-left">Cabang</th>
                  <th className="px-3 py-2.5 text-left">LOCAM</th>
                  <th className="px-3 py-2.5 text-left min-w-[210px]">Nama Grand Map</th>
                  <th className="px-3 py-2.5 text-left">Kota / Kab</th>
                  <th className="px-3 py-2.5 text-left">Kecamatan</th>
                  <th className="px-3 py-2.5 text-left">Domain</th>
                  <th className="px-3 py-2.5 text-left">Perijinan</th>
                  <th className="px-3 py-2.5 text-left">ON / OFF GM</th>
                  <th className="px-3 py-2.5 text-left">Progress</th>
                  <th className="px-3 py-2.5 text-left">Koordinat GM</th>
                  <th className="px-3 py-2.5 text-left min-w-[180px]">Nama ULOK</th>
                  <th className="px-3 py-2.5 text-left">KDTK / Toko</th>
                  <th className="px-3 py-2.5 text-left">Manager / SPV</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {(data?.items ?? []).length === 0 ? (
                  <tr>
                    <td colSpan={14} className="px-4 py-12 text-center text-slate-500">
                      Tidak ada titik Grand Map yang sesuai dengan filter saat ini.
                    </td>
                  </tr>
                ) : (
                  (data?.items ?? []).map((item) => {
                    const gmMapUrl = buildMapsUrl(item.koordinat);
                    const isOn = (item.on_off_gm || '').toUpperCase().includes('ON');
                    return (
                      <tr key={item.kode_gm} className="hover:bg-slate-50">
                        <td className="sticky left-0 z-10 bg-white px-3 py-2 font-mono font-bold text-brand-blue border-r border-slate-200 whitespace-nowrap">
                          {item.kode_gm}
                        </td>
                        <td className="px-3 py-2 font-semibold text-slate-800 whitespace-nowrap">
                          {item.cab || '-'}
                        </td>
                        <td className="px-3 py-2 text-slate-600 whitespace-nowrap">
                          {item.locam || '-'}
                        </td>
                        <td className="px-3 py-2 font-semibold text-slate-900">
                          {item.nama_grand_map}
                        </td>
                        <td className="px-3 py-2 text-slate-600 whitespace-nowrap">
                          {item.kota_kab || '-'}
                        </td>
                        <td className="px-3 py-2 text-slate-600 whitespace-nowrap">
                          {item.kecamatan || '-'}
                        </td>
                        <td className="px-3 py-2 text-slate-600 whitespace-nowrap">
                          {item.domain || '-'}
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap">
                          <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold text-[11px]">
                            {item.perijinan || '-'}
                          </span>
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap">
                          {item.on_off_gm ? (
                            <span
                              className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                                isOn
                                  ? 'bg-emerald-100 text-emerald-800'
                                  : 'bg-slate-200 text-slate-700'
                              }`}
                            >
                              {item.on_off_gm}
                            </span>
                          ) : (
                            '-'
                          )}
                        </td>
                        <td className="px-3 py-2 text-slate-700 whitespace-nowrap">
                          {item.progress || '-'}
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap">
                          {gmMapUrl ? (
                            <a
                              href={gmMapUrl}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-brand-blue hover:underline font-mono text-[11px]"
                            >
                              <span>{item.koordinat}</span>
                              <ExternalLink className="w-3 h-3" />
                            </a>
                          ) : (
                            <span className="text-slate-400">{item.koordinat || '-'}</span>
                          )}
                        </td>
                        <td className="px-3 py-2 text-slate-700">{item.nama_ulok || '-'}</td>
                        <td className="px-3 py-2 whitespace-nowrap">
                          {item.kdtk ? (
                            <span className="font-mono font-bold text-slate-800">
                              {item.kdtk} {item.nama_toko ? `- ${item.nama_toko}` : ''}
                            </span>
                          ) : (
                            '-'
                          )}
                        </td>
                        <td className="px-3 py-2 text-slate-600 whitespace-nowrap">
                          {[item.manager, item.supervisor].filter(Boolean).join(' / ') || '-'}
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        {pagination && pagination.total_pages > 0 && (
          <div className="px-4 py-3 border-t border-slate-200 bg-slate-50 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-slate-600">
            <div>
              Halaman <span className="font-bold text-slate-900">{pagination.page}</span> dari{' '}
              <span className="font-bold text-slate-900">{pagination.total_pages}</span> (Total{' '}
              <span className="font-bold text-slate-900">
                {pagination.total_count.toLocaleString('id-ID')}
              </span>{' '}
              data)
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                disabled={loading || pagination.page <= 1}
                onClick={() => fetchGrandMap({ page: pagination.page - 1 })}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold hover:bg-slate-100 disabled:opacity-40 cursor-pointer"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
                <span>Prev</span>
              </button>
              <button
                type="button"
                disabled={loading || pagination.page >= pagination.total_pages}
                onClick={() => fetchGrandMap({ page: pagination.page + 1 })}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold hover:bg-slate-100 disabled:opacity-40 cursor-pointer"
              >
                <span>Next</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
