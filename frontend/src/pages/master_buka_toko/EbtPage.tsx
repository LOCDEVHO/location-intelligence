import React, { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, ClipboardCheck, Search } from 'lucide-react';
import apiClient from '../../api/client';
import { BukaTokoSyncPanel, formatDateTimeWib } from './BukaTokoSyncPanel';
import type { EbtItem, PaginationMeta } from './types';

const formatCurrency = (val: string | null): string => {
  if (!val) return '-';
  const num = Number(val);
  if (Number.isNaN(num)) return val;
  return new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }).format(num);
};

export const EbtPage: React.FC = () => {
  const [items, setItems] = useState<EbtItem[]>([]);
  const [pagination, setPagination] = useState<PaginationMeta>({
    page: 1,
    page_size: 20,
    total_count: 0,
    total_pages: 1,
  });
  const [filters, setFilters] = useState<{
    cab: string[];
    locam: string[];
    tahapan: string[];
    tahun: string[];
  }>({ cab: [], locam: [], tahapan: [], tahun: [] });

  const [q, setQ] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [cab, setCab] = useState('');
  const [locam, setLocam] = useState('');
  const [tahapan, setTahapan] = useState('');
  const [tahun, setTahun] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get('/master-buka-toko/ebt/', {
        params: {
          q,
          cab,
          locam,
          tahapan,
          tahun,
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
  }, [q, cab, locam, tahapan, tahun, page]);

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
    setTahapan('');
    setTahun('');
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
            <ClipboardCheck className="w-5 h-5 text-[#0066B3]" />
            <span>Evaluasi Buka Toko (EBT)</span>
          </h1>
        </div>
      </div>

      <BukaTokoSyncPanel activeTarget="ebt" onSyncCompleted={fetchData} />

      {/* Filter & Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
        <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 md:grid-cols-6 gap-2.5">
          <div className="md:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Cari Kode ULOK, Kode GM, KDTK, Nama Toko, Cabang..."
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
            value={tahapan}
            onChange={(e) => {
              setTahapan(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-700"
          >
            <option value="">Semua Tahapan</option>
            {filters.tahapan.map((v) => (
              <option key={v} value={v}>
                {v}
              </option>
            ))}
          </select>

          <select
            value={tahun}
            onChange={(e) => {
              setTahun(e.target.value);
              setPage(1);
            }}
            className="px-2.5 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-700"
          >
            <option value="">Semua Tahun</option>
            {filters.tahun.map((v) => (
              <option key={v} value={v}>
                Tahun: {v}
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
                  Kode ULOK
                </th>
                <th className="sticky left-[120px] z-10 bg-slate-100 px-3 py-2.5 text-left whitespace-nowrap border-r border-slate-200">
                  Nama Proposal / Toko
                </th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Kode GM</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">KDTK</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Cab</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">LOCAM</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Kota / Kab</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Tahapan</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Progres Proposal</th>
                <th className="px-3 py-2.5 text-right whitespace-nowrap">Investasi</th>
                <th className="px-3 py-2.5 text-right whitespace-nowrap">SPD</th>
                <th className="px-3 py-2.5 text-right whitespace-nowrap">STD</th>
                <th className="px-3 py-2.5 text-right whitespace-nowrap">APC</th>
                <th className="px-3 py-2.5 text-right whitespace-nowrap">Margin (%)</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Est. GO</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Real. GO</th>
                <th className="px-3 py-2.5 text-left whitespace-nowrap">Updated At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={17} className="px-4 py-10 text-center text-slate-500">
                    Memuat data Evaluasi Buka Toko (EBT)...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={17} className="px-4 py-10 text-center text-slate-500">
                    Tidak ada data Evaluasi Buka Toko yang sesuai filter pencarian.
                  </td>
                </tr>
              ) : (
                items.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50 group">
                    <td className="sticky left-0 z-10 bg-white group-hover:bg-slate-50 px-3 py-2 font-mono font-bold text-[#0066B3] whitespace-nowrap">
                      {row.kode_ulok || '-'}
                    </td>
                    <td
                      className="sticky left-[120px] z-10 bg-white group-hover:bg-slate-50 px-3 py-2 font-semibold text-slate-900 whitespace-nowrap border-r border-slate-200 max-w-[240px] truncate"
                      title={row.nama_toko}
                    >
                      {row.nama_toko}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap font-mono text-slate-700">
                      {row.kode_gm || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap font-mono font-bold text-slate-800">
                      {row.kode_toko || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap font-semibold text-slate-700">
                      {row.cab || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.locam || '-'}</td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">
                      {row.nama_kota_kab || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap">
                      {row.tahapan ? (
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-sky-50 text-[#0066B3] border border-sky-200">
                          {row.tahapan}
                        </span>
                      ) : (
                        '-'
                      )}
                    </td>
                    <td
                      className="px-3 py-2 whitespace-nowrap text-slate-600 max-w-[200px] truncate"
                      title={row.progres_proposal || ''}
                    >
                      {row.progres_proposal || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-700">
                      {formatCurrency(row.investasi)}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-right font-mono font-semibold text-slate-800">
                      {formatCurrency(row.spd)}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                      {row.std !== null ? row.std.toLocaleString('id-ID') : '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                      {formatCurrency(row.apc)}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                      {row.margin ? `${Number(row.margin).toFixed(2)}%` : '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-slate-600">
                      {row.tgl_estimasi_go || '-'}
                    </td>
                    <td className="px-3 py-2 whitespace-nowrap text-emerald-700 font-semibold">
                      {row.tgl_realisasi_go || '-'}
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
            <strong>{pagination.total_count.toLocaleString('id-ID')}</strong> baris EBT)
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
