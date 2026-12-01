import React, { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, MapPin, Search } from 'lucide-react';
import apiClient from '../../api/client';
import { BukaTokoSyncPanel, formatDateTimeWib } from './BukaTokoSyncPanel';
import type { GrandMapItem, PaginationMeta } from './types';

export const GrandMapPage: React.FC = () => {
  const [items, setItems] = useState<GrandMapItem[]>([]);
  const [pagination, setPagination] = useState<PaginationMeta>({
    page: 1,
    page_size: 20,
    total_count: 0,
    total_pages: 1,
  });
  const [filters, setFilters] = useState<{
    cab: string[];
    locam: string[];
    on_off_gm: string[];
    perijinan: string[];
  }>({ cab: [], locam: [], on_off_gm: [], perijinan: [] });

  const [q, setQ] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [cab, setCab] = useState('');
  const [locam, setLocam] = useState('');
  const [onOffGm, setOnOffGm] = useState('');
  const [perijinan, setPerijinan] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get('/master-buka-toko/gm/', {
        params: {
          q,
          cab,
          locam,
          on_off_gm: onOffGm,
          perijinan,
          page,
          page_size: 20,
        },
      });
      setItems(res.data.items || []);
      setPagination(res.data.pagination);
      if (res.data.filters) {
        setFilters(res.data.filters);
      }
    } finally {
      setLoading(false);
    }
  }, [q, cab, locam, onOffGm, perijinan, page]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    setQ(searchInput.trim());
  };

  const resetFilters = () => {
    setSearchInput('');
    setQ('');
    setCab('');
    setLocam('');
    setOnOffGm('');
    setPerijinan('');
    setPage(1);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <span className="text-[11px] font-bold uppercase tracking-widest text-[#0066B3]">
            MASTER BUKA TOKO
          </span>
          <h1 className="text-xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
            <MapPin className="w-5 h-5 text-[#E31E24]" />
            <span>Grand Map (GM)</span>
          </h1>
        </div>
      </div>

      <BukaTokoSyncPanel activeTarget="gm" onSyncCompleted={fetchData} />

      {/* Filter & Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs space-y-3">
        <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 md:grid-cols-6 gap-2.5">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Cari Kode GM, Nama GM, Cabang, Kota, KDTK..."
              className="w-full pl-9 pr-3 py-2 text-xs border border-slate-200 rounded-lg focus:outline-none focus:border-[#0066B3]"
            />
          </div>

          <select
            value={cab}
            onChange={(e) => {
              setCab(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-700"
          >
            <option value="">Semua Cabang</option>
            {filters.cab.map((v) => (
              <option key={v} value={v}>
                Cabang: {v}
              </option>
            ))}
          </select>

          <select
            value={locam}
            onChange={(e) => {
              setLocam(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-700"
          >
            <option value="">Semua LOCAM</option>
            {filters.locam.map((v) => (
              <option key={v} value={v}>
                LOCAM: {v}
              </option>
            ))}
          </select>

          <select
            value={onOffGm}
            onChange={(e) => {
              setOnOffGm(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-700"
          >
            <option value="">Status GM (Semua)</option>
            {filters.on_off_gm.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>

          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="flex-1 px-3 py-2 rounded-lg text-xs font-bold bg-[#0066B3] text-white hover:bg-[#005291] transition cursor-pointer"
            >
              Cari
            </button>
            <button
              type="button"
              onClick={resetFilters}
              className="px-3 py-2 rounded-lg text-xs font-semibold bg-slate-100 text-slate-600 hover:bg-slate-200 transition cursor-pointer"
            >
              Reset
            </button>
          </div>
        </form>
      </div>

      {/* Data Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-xs">
            <thead className="bg-slate-100 text-slate-600 font-bold uppercase text-[10px] border-b border-slate-200">
              <tr>
                <th className="sticky left-0 z-10 bg-slate-100 px-3 py-2.5 text-left whitespace-nowrap">
                  Kode GM
                </th>
                <th className="sticky left-[120px] z-10 bg-slate-100 px-3 py-2.5 text-left whitespace-nowrap border-r border-slate-200">
                  Nama Grand Map
                </th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Cab</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">LOCAM</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Kota / Kab</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Kecamatan</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Domain</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Perijinan</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Status GM</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Progress</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Nama ULOK</th>
                <th className="px-3 py-2.5 text-right whitespace-nowrap">Jarak (m)</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">KDTK</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Nama Toko</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Updated At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={15} className="px-4 py-10 text-center text-slate-500">
                    Memuat data Grand Map...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={15} className="px-4 py-10 text-center text-slate-500">
                    Tidak ada data Grand Map yang sesuai filter pencarian.
                  </td>
                </tr>
              ) : (
                items.map((row) => (
                  <tr key={row.kode_gm} className="hover:bg-slate-50 group">
                    <td className="sticky left-0 z-10 bg-white group-hover:bg-slate-50 px-3 py-2 font-mono font-bold text-[#0066B3] whitespace-nowrap">
                      {row.kode_gm}
                    </td>
                    <td className="sticky left-[120px] z-10 bg-white group-hover:bg-slate-50 px-3 py-2 font-semibold text-slate-900 whitespace-nowrap border-r border-slate-200 max-w-[240px] truncate" title={row.nama_grand_map}>
                      {row.nama_grand_map}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap font-semibold text-slate-700">{row.cab || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.locam || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.kota_kab || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.kecamatan || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.domain || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.perijinan || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      {row.on_off_gm ? (
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            row.on_off_gm.includes('ON')
                              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                              : 'bg-slate-100 text-slate-600'
                          }`}
                        >
                          {row.on_off_gm}
                        </span>
                      ) : (
                        '-'
                      )}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.progress || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-700 max-w-[200px] truncate" title={row.nama_ulok || ''}>
                      {row.nama_ulok || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                      {row.jarak_m ? Number(row.jarak_m).toLocaleString('id-ID') : '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap font-mono font-bold text-slate-800">
                      {row.kdtk || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-700 max-w-[200px] truncate">
                      {row.nama_toko || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-500">
                      {formatDateTimeWib(row.updated_at)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="text-slate-600">
            Menampilkan halaman <strong>{pagination.page}</strong> dari{' '}
            <strong>{pagination.total_pages}</strong> (Total{' '}
            <strong>{pagination.total_count.toLocaleString('id-ID')}</strong> baris GM)
          </span>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={pagination.page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="p-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 disabled:opacity-40 hover:bg-slate-100 cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              type="button"
              disabled={pagination.page >= pagination.total_pages}
              onClick={() => setPage((p) => Math.min(pagination.total_pages, p + 1))}
              className="p-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 disabled:opacity-40 hover:bg-slate-100 cursor-pointer"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
