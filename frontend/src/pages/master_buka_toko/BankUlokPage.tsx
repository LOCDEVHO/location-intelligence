import React, { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Clock, FolderKanban, Search } from 'lucide-react';
import apiClient from '../../api/client';
import { BukaTokoSyncPanel, formatDateTimeWib } from './BukaTokoSyncPanel';
import type { BankUlokItem, PaginationMeta } from './types';

export const BankUlokPage: React.FC = () => {
  const [items, setItems] = useState<BankUlokItem[]>([]);
  const [pagination, setPagination] = useState<PaginationMeta>({
    page: 1,
    page_size: 20,
    total_count: 0,
    total_pages: 1,
  });
  const [spreadsheetConfigured, setSpreadsheetConfigured] = useState<boolean>(false);
  const [emptyReason, setEmptyReason] = useState<string | null>(null);
  const [filters, setFilters] = useState<{
    cab: string[];
    locam: string[];
    status_ulok: string[];
  }>({ cab: [], locam: [], status_ulok: [] });

  const [q, setQ] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [cab, setCab] = useState('');
  const [statusUlok, setStatusUlok] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get('/master-buka-toko/bank-ulok/', {
        params: {
          q,
          cab,
          status_ulok: statusUlok,
          page,
          page_size: 20,
        },
      });
      setItems(res.data.items || []);
      setPagination(res.data.pagination);
      setSpreadsheetConfigured(Boolean(res.data.spreadsheet_configured));
      setEmptyReason(res.data.empty_reason || null);
      if (res.data.filters) {
        setFilters(res.data.filters);
      }
    } finally {
      setLoading(false);
    }
  }, [q, cab, statusUlok, page]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    setQ(searchInput.trim());
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <span className="text-[11px] font-bold uppercase tracking-widest text-[#0066B3]">
            MASTER BUKA TOKO
          </span>
          <h1 className="text-xl font-extrabold text-slate-900 tracking-tight flex items-center gap-2">
            <FolderKanban className="w-5 h-5 text-[#FFCC00]" />
            <span>Bank ULOK (Usulan Lokasi)</span>
          </h1>
        </div>
      </div>

      <BukaTokoSyncPanel activeTarget="bank_ulok" onSyncCompleted={fetchData} />

      {/* Graceful Empty State saat Spreadsheet Bank ULOK belum dikonfigurasi */}
      {!loading && items.length === 0 && !spreadsheetConfigured ? (
        <div className="bg-white rounded-xl border border-amber-200 p-8 text-center shadow-xs">
          <div className="w-12 h-12 rounded-2xl bg-amber-50 border border-amber-200 text-amber-600 flex items-center justify-center mx-auto mb-3">
            <Clock className="w-6 h-6" />
          </div>
          <span className="inline-block px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-100 text-amber-800 mb-2">
            MENUNGGU KONFIGURASI SPREADSHEET ID
          </span>
          <h2 className="text-base font-extrabold text-slate-900">
            Data Bank ULOK Belum Ditautkan ke Sumber Google Sheets
          </h2>
          <p className="text-xs text-slate-600 max-w-xl mx-auto mt-1.5 leading-relaxed">
            {emptyReason ||
              'Variabel environment SPREADSHEET_BANK_ULOK_ID masih kosong. Pipeline mirroring tetap berjalan normal untuk Grand Map (GM) dan Evaluasi Buka Toko (EBT) dengan status partial.'}
          </p>
          <div className="mt-4 inline-flex flex-col sm:flex-row items-center gap-2 px-4 py-2.5 rounded-lg bg-slate-50 border border-slate-200 text-[11px] text-slate-600 font-mono">
            <span>ENV: SPREADSHEET_BANK_ULOK_ID=&lt;GOOGLE_SHEET_ID&gt;</span>
          </div>
        </div>
      ) : (
        <>
          {/* Filter & Search Bar */}
          <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-xs">
            <form onSubmit={handleSearchSubmit} className="grid grid-cols-1 md:grid-cols-4 gap-2.5">
              <div className="md:col-span-2 relative">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Cari Kode ULOK, Kode GM, Nama ULOK, Cabang..."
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

              <div className="flex items-center gap-2">
                <select
                  value={statusUlok}
                  onChange={(e) => {
                    setStatusUlok(e.target.value);
                    setPage(1);
                  }}
                  className="flex-1 px-2.5 py-2 text-xs border border-slate-200 rounded-lg bg-white text-slate-700"
                >
                  <option value="">Semua Status</option>
                  {filters.status_ulok.map((v) => (
                    <option key={v} value={v}>
                      {v}
                    </option>
                  ))}
                </select>

                <button
                  type="submit"
                  className="px-3.5 py-2 rounded-lg text-xs font-bold bg-[#0066B3] text-white hover:bg-[#005291] transition cursor-pointer"
                >
                  Cari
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
                      Nama ULOK
                    </th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">Kode GM</th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">Cab</th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">LOCAM</th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">R/F</th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">Bentuk Lahan</th>
                    <th className="px-3 py-2.5 text-right whitespace-nowrap">Luas Tanah (m²)</th>
                    <th className="px-3 py-2.5 text-right whitespace-nowrap">Luas Bangunan (m²)</th>
                    <th className="px-3 py-2.5 text-right whitespace-nowrap">Jarak GM (m)</th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">Status</th>
                    <th className="px-3 py-2.5 text-left whitespace-nowrap">Updated At</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {loading ? (
                    <tr>
                      <td colSpan={12} className="px-4 py-10 text-center text-slate-500">
                        Memuat data Bank ULOK...
                      </td>
                    </tr>
                  ) : items.length === 0 ? (
                    <tr>
                      <td colSpan={12} className="px-4 py-10 text-center text-slate-500">
                        Belum ada baris data pada tabel Bank ULOK.
                      </td>
                    </tr>
                  ) : (
                    items.map((row) => (
                      <tr key={row.id} className="hover:bg-slate-50 group">
                        <td className="sticky left-0 z-10 bg-white group-hover:bg-slate-50 px-3 py-2 font-mono font-bold text-[#0066B3] whitespace-nowrap">
                          {row.kode_ulok || '-'}
                        </td>
                        <td className="sticky left-[120px] z-10 bg-white group-hover:bg-slate-50 px-3 py-2 font-semibold text-slate-900 whitespace-nowrap border-r border-slate-200">
                          {row.nama_ulok}
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap font-mono text-slate-700">{row.kode_gm || '-'}</td>
                        <td className="px-3 py-2 whitespace-nowrap font-semibold text-slate-700">{row.cab || '-'}</td>
                        <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.locam || '-'}</td>
                        <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.r_f || '-'}</td>
                        <td className="px-3 py-2 whitespace-nowrap text-slate-600">{row.bentuk_lahan || '-'}</td>
                        <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                          {row.luas_tanah_m2 ? Number(row.luas_tanah_m2).toLocaleString('id-ID') : '-'}
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                          {row.luas_bangunan_m2 ? Number(row.luas_bangunan_m2).toLocaleString('id-ID') : '-'}
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap text-right font-mono text-slate-600">
                          {row.jarak_gm_m ? Number(row.jarak_gm_m).toLocaleString('id-ID') : '-'}
                        </td>
                        <td className="px-3 py-2 whitespace-nowrap font-semibold text-slate-700">
                          {row.status_ulok || '-'}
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

            <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="text-slate-600">
                Halaman <strong>{pagination.page}</strong> dari <strong>{pagination.total_pages}</strong>{' '}
                (Total <strong>{pagination.total_count.toLocaleString('id-ID')}</strong> baris Bank ULOK)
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
        </>
      )}
    </div>
  );
};
