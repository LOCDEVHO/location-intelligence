// import React, { useCallback, useEffect, useState } from 'react';
// import { Link, useNavigate } from 'react-router-dom';
// import {
//   Building2,
//   ChevronLeft,
//   ChevronRight,
//   Eye,
//   Filter,
//   RotateCcw,
//   Search,
//   Store,
// } from 'lucide-react';
// import apiClient from '../../api/client';
// import { useAuth } from '../../context/AuthContext';
// import { LoadingModal } from '../../components/layout/LoadingModal';

// interface StoreDirectoryItem {
//   kdtk: string;
//   loc_id: string;
//   store_name: string;
//   branch_id: string;
//   branch_name: string;
//   region: string | null;
//   sm: string;
//   rlm: string;
//   locam: string;
//   location_status: string | null;
//   province: string | null;
//   regency: string | null;
//   is_current: boolean;
//   predecessor: string | null;
//   store_format: string | null;
//   store_type: string | null;
//   domain: string | null;
//   class: string | null;
//   tglbuka: string | null;
//   spdrab: number | null;
//   latest_spd_periode: string | null;
//   latest_spd: number | null;
//   spd_status: 'OVER' | 'UNDER' | null;
//   spd_ach_pct: number | null;
// }

// interface FilterOptions {
//   sm: string[];
//   rlm: string[];
//   locam: string[];
//   branches: string[];
//   statuses: string[];
//   store_formats: string[];
//   store_types: string[];
//   domains: string[];
// }

// interface StoreDirectoryResponse {
//   total_count: number;
//   page: number;
//   page_size: number;
//   total_pages: number;
//   items: StoreDirectoryItem[];
//   filter_options: FilterOptions;
// }

// const formatCurrencyIDR = (val: number | null | undefined) => {
//   if (val === null || val === undefined) return '-';
//   return new Intl.NumberFormat('id-ID', {
//     maximumFractionDigits: 0,
//   }).format(val);
// };

// const formatDateShort = (isoDate: string | null | undefined) => {
//   if (!isoDate) return '-';
//   const d = new Date(`${isoDate.slice(0, 10)}T00:00:00`);
//   return d.toLocaleDateString('id-ID', {
//     day: '2-digit',
//     month: 'short',
//     year: 'numeric',
//   });
// };

// export const StoreOverviewPage: React.FC = () => {
//   const { user, isLoading: authLoading } = useAuth();
//   const navigate = useNavigate();

//   const [data, setData] = useState<StoreDirectoryResponse | null>(null);
//   const [loading, setLoading] = useState<boolean>(true);
//   const [error, setError] = useState<string | null>(null);

//   const [q, setQ] = useState('');
//   const [sm, setSm] = useState('');
//   const [rlm, setRlm] = useState('');
//   const [locam, setLocam] = useState('');
//   const [branchId, setBranchId] = useState('');
//   const [statusFilter, setStatusFilter] = useState('ACTIVE');
//   const [storeFormat, setStoreFormat] = useState('');
//   const [storeType, setStoreType] = useState('');
//   const [domain, setDomain] = useState('');
//   const [isCurrent, setIsCurrent] = useState('true');

//   const [appliedFilters, setAppliedFilters] = useState({
//     q: '',
//     sm: '',
//     rlm: '',
//     locam: '',
//     branch_id: '',
//     status: 'ACTIVE',
//     store_format: '',
//     store_type: '',
//     domain: '',
//     is_current: 'true',
//   });
//   const [page, setPage] = useState(1);
//   const pageSize = 20;

//   const fetchStores = useCallback(
//     async (targetPage: number, filters: typeof appliedFilters) => {
//       setLoading(true);
//       setError(null);
//       try {
//         const params = new URLSearchParams();
//         params.set('page', String(targetPage));
//         params.set('page_size', String(pageSize));
//         if (filters.q.trim()) params.set('q', filters.q.trim());
//         if (filters.sm) params.set('sm', filters.sm);
//         if (filters.rlm) params.set('rlm', filters.rlm);
//         if (filters.locam) params.set('locam', filters.locam);
//         if (filters.branch_id) params.set('branch_id', filters.branch_id);
//         if (filters.status) params.set('status', filters.status);
//         if (filters.store_format) params.set('store_format', filters.store_format);
//         if (filters.store_type) params.set('store_type', filters.store_type);
//         if (filters.domain) params.set('domain', filters.domain);
//         if (filters.is_current) params.set('is_current', filters.is_current);

//         const res = await apiClient.get<StoreDirectoryResponse>(
//           `/stores/?${params.toString()}`
//         );
//         setData(res.data);
//       } catch (err: any) {
//         if (err?.response?.status === 401) {
//           setError('Sesi login kedaluwarsa (401). Silakan login kembali.');
//         } else {
//           setError(err?.response?.data?.detail || 'Gagal memuat direktori toko.');
//         }
//       } finally {
//         setLoading(false);
//       }
//     },
//     []
//   );

//   useEffect(() => {
//     if (!authLoading && user) {
//       fetchStores(page, appliedFilters);
//     }
//   }, [authLoading, user, page, appliedFilters, fetchStores]);

//   const handleApplyFilter = (e: React.FormEvent) => {
//     e.preventDefault();
//     setPage(1);
//     setAppliedFilters({
//       q,
//       sm,
//       rlm,
//       locam,
//       branch_id: branchId,
//       status: statusFilter,
//       store_format: storeFormat,
//       store_type: storeType,
//       domain,
//       is_current: isCurrent,
//     });
//   };

//   const handleResetFilter = () => {
//     setQ('');
//     setSm('');
//     setRlm('');
//     setLocam('');
//     setBranchId('');
//     setStatusFilter('ACTIVE');
//     setStoreFormat('');
//     setStoreType('');
//     setDomain('');
//     setIsCurrent('true');
//     setPage(1);
//     setAppliedFilters({
//       q: '',
//       sm: '',
//       rlm: '',
//       locam: '',
//       branch_id: '',
//       status: 'ACTIVE',
//       store_format: '',
//       store_type: '',
//       domain: '',
//       is_current: 'true',
//     });
//   };

//   const opts = data?.filter_options;

//   return (
//     <div className="space-y-6">
//       <LoadingModal
//         isOpen={loading || authLoading}
//         title="Memuat Direktori Toko"
//         subtitle="Mengambil profil toko & pencapaian SPD dalam cakupan hierarki Anda..."
//       />

//       <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
//         <div>
//           <div className="flex items-center gap-2">
//             <Store className="w-5 h-5 text-[#0066B3]" />
//             <h1 className="text-lg md:text-xl font-bold text-slate-900">
//               Store Overview — Direktori Toko
//             </h1>
//           </div>
//           <p className="text-xs md:text-sm text-slate-500 mt-0.5">
//             Pencarian master profil toko, hierarki wilayah, dan ringkasan performa SPD dalam cakupan akses Anda
//           </p>
//         </div>

//         <div className="inline-flex items-center gap-2 rounded-lg bg-blue-50 border border-blue-200 px-3.5 py-2 text-xs font-bold text-[#0066B3]">
//           <Building2 className="w-4 h-4" />
//           <span>Total Toko Ditemukan: {(data?.total_count ?? 0).toLocaleString('id-ID')}</span>
//         </div>
//       </div>

//       <form
//         onSubmit={handleApplyFilter}
//         className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5 space-y-4"
//       >
//         <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
//           <div className="md:col-span-5">
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Cari KDTK / LOC ID / Nama Toko
//             </label>
//             <div className="relative">
//               <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
//               <input
//                 type="text"
//                 value={q}
//                 onChange={(e) => setQ(e.target.value)}
//                 placeholder="Contoh: T87Y, LOC-..., SUDIRMAN..."
//                 className="w-full h-9 pl-9 pr-3 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-none"
//               />
//             </div>
//           </div>

//           <div className="md:col-span-2">
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               SM
//             </label>
//             <select
//               value={sm}
//               onChange={(e) => {
//                 setSm(e.target.value);
//                 setRlm('');
//                 setLocam('');
//                 setBranchId('');
//               }}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua SM</option>
//               {(opts?.sm || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>

//           <div className="md:col-span-2">
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               RLM
//             </label>
//             <select
//               value={rlm}
//               onChange={(e) => {
//                 setRlm(e.target.value);
//                 setLocam('');
//                 setBranchId('');
//               }}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua RLM</option>
//               {(opts?.rlm || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>

//           <div className="md:col-span-3">
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               LOCAM
//             </label>
//             <select
//               value={locam}
//               onChange={(e) => {
//                 setLocam(e.target.value);
//                 setBranchId('');
//               }}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua LOCAM</option>
//               {(opts?.locam || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>
//         </div>

//         <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 items-end">
//           <div>
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Cabang
//             </label>
//             <select
//               value={branchId}
//               onChange={(e) => setBranchId(e.target.value)}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua Cabang</option>
//               {(opts?.branches || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>

//           <div>
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Status Lokasi
//             </label>
//             <select
//               value={statusFilter}
//               onChange={(e) => setStatusFilter(e.target.value)}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua Status</option>
//               <option value="ACTIVE">ACTIVE</option>
//               <option value="INACTIVE">INACTIVE</option>
//             </select>
//           </div>

//           <div>
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Format Toko
//             </label>
//             <select
//               value={storeFormat}
//               onChange={(e) => setStoreFormat(e.target.value)}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua Format</option>
//               {(opts?.store_formats || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>

//           <div>
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Tipe Toko
//             </label>
//             <select
//               value={storeType}
//               onChange={(e) => setStoreType(e.target.value)}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua Tipe</option>
//               {(opts?.store_types || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>

//           <div>
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Domain
//             </label>
//             <select
//               value={domain}
//               onChange={(e) => setDomain(e.target.value)}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="">Semua Domain</option>
//               {(opts?.domains || []).map((v) => (
//                 <option key={v} value={v}>
//                   {v}
//                 </option>
//               ))}
//             </select>
//           </div>

//           <div>
//             <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
//               Profil KDTK
//             </label>
//             <select
//               value={isCurrent}
//               onChange={(e) => setIsCurrent(e.target.value)}
//               className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
//             >
//               <option value="true">Current (Aktif)</option>
//               <option value="false">Historis (Non-Current)</option>
//               <option value="">Semua Profil</option>
//             </select>
//           </div>
//         </div>

//         <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
//           <button
//             type="button"
//             onClick={handleResetFilter}
//             className="h-9 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
//           >
//             <RotateCcw className="w-3.5 h-3.5" />
//             Reset
//           </button>
//           <button
//             type="submit"
//             className="h-9 inline-flex items-center gap-1.5 rounded-lg bg-[#0066B3] px-4 text-xs font-semibold text-white hover:bg-[#005291] shadow-xs cursor-pointer"
//           >
//             <Filter className="w-3.5 h-3.5" />
//             Filter
//           </button>
//         </div>
//       </form>

//       {error && (
//         <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
//           {error}
//         </div>
//       )}

//       <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
//         <div className="overflow-x-auto">
//           <table className="w-full text-xs border-collapse whitespace-nowrap">
//             <thead>
//               <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
//                 <th className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2.5 text-left font-bold border-r border-slate-200">
//                   KDTK
//                 </th>
//                 <th className="px-3.5 py-2.5 text-left font-bold border-r border-slate-200">
//                   NAMA TOKO
//                 </th>
//                 <th className="px-3 py-2.5 text-left font-bold border-r border-slate-200">
//                   LOC ID
//                 </th>
//                 <th className="px-3 py-2.5 text-left font-bold border-r border-slate-200">
//                   CABANG (SM / RLM / LOCAM)
//                 </th>
//                 <th className="px-3 py-2.5 text-left font-bold border-r border-slate-200">
//                   FORMAT / TIPE / DOMAIN
//                 </th>
//                 <th className="px-3 py-2.5 text-center font-bold border-r border-slate-200">
//                   TGL GO
//                 </th>
//                 <th className="px-3 py-2.5 text-right font-bold border-r border-slate-200">
//                   SPDRAB
//                 </th>
//                 <th className="px-3 py-2.5 text-right font-bold border-r border-slate-200">
//                   SPD TERAKHIR
//                 </th>
//                 <th className="px-3 py-2.5 text-center font-bold border-r border-slate-200">
//                   STATUS
//                 </th>
//                 <th className="px-3 py-2.5 text-center font-bold">
//                   DETAIL
//                 </th>
//               </tr>
//             </thead>
//             <tbody className="divide-y divide-slate-200">
//               {!data || data.items.length === 0 ? (
//                 <tr>
//                   <td colSpan={10} className="px-4 py-8 text-center text-slate-400">
//                     Tidak ditemukan toko yang sesuai dengan kriteria filter Anda.
//                   </td>
//                 </tr>
//               ) : (
//                 data.items.map((store) => (
//                   <tr
//                     key={store.kdtk}
//                     onClick={() => navigate(`/store-analysis/overview/${encodeURIComponent(store.kdtk)}`)}
//                     className="hover:bg-blue-50/50 transition-colors cursor-pointer"
//                   >
//                     <td className="sticky left-0 z-10 bg-white px-3.5 py-2.5 font-mono font-bold text-[#0066B3] border-r border-slate-200">
//                       <div className="flex items-center gap-1.5">
//                         <span>{store.kdtk}</span>
//                         {!store.is_current && (
//                           <span className="px-1.5 py-0.5 text-[10px] rounded bg-slate-100 text-slate-500">
//                             HIST
//                           </span>
//                         )}
//                       </div>
//                     </td>
//                     <td className="px-3.5 py-2.5 border-r border-slate-200">
//                       <div className="font-bold text-slate-900">{store.store_name || '-'}</div>
//                       <div className="text-[11px] text-slate-500">
//                         {[store.regency, store.province].filter(Boolean).join(', ') || '-'}
//                       </div>
//                     </td>
//                     <td className="px-3 py-2.5 font-mono text-slate-700 border-r border-slate-200">
//                       {store.loc_id}
//                     </td>
//                     <td className="px-3 py-2.5 border-r border-slate-200">
//                       <div className="font-bold text-slate-800">
//                         {store.branch_id} — {store.branch_name}
//                       </div>
//                       <div className="text-[11px] text-slate-500">
//                         SM: {store.sm} • RLM: {store.rlm} • LOCAM: {store.locam}
//                       </div>
//                     </td>
//                     <td className="px-3 py-2.5 border-r border-slate-200">
//                       <div className="font-semibold text-slate-800">
//                         {[store.store_format, store.store_type].filter(Boolean).join(' / ') || '-'}
//                       </div>
//                       <div className="text-[11px] text-slate-500">
//                         {store.domain || '-'} {store.class ? `(${store.class})` : ''}
//                       </div>
//                     </td>
//                     <td className="px-3 py-2.5 text-center text-slate-700 border-r border-slate-200">
//                       {formatDateShort(store.tglbuka)}
//                     </td>
//                     <td className="px-3 py-2.5 text-right font-semibold text-slate-700 border-r border-slate-200">
//                       {formatCurrencyIDR(store.spdrab)}
//                     </td>
//                     <td className="px-3 py-2.5 text-right border-r border-slate-200">
//                       <div className="font-bold text-slate-900">
//                         {formatCurrencyIDR(store.latest_spd)}
//                       </div>
//                       {store.spd_status && (
//                         <span
//                           className={`inline-block mt-0.5 px-1.5 py-0.5 rounded text-[10px] font-bold ${
//                             store.spd_status === 'OVER'
//                               ? 'bg-emerald-100 text-emerald-800'
//                               : 'bg-red-100 text-red-700'
//                           }`}
//                         >
//                           {store.spd_status} ({store.spd_ach_pct}%)
//                         </span>
//                       )}
//                     </td>
//                     <td className="px-3 py-2.5 text-center border-r border-slate-200">
//                       <span
//                         className={`inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold ${
//                           store.location_status === 'ACTIVE'
//                             ? 'bg-emerald-100 text-emerald-700'
//                             : 'bg-slate-200 text-slate-600'
//                         }`}
//                       >
//                         {store.location_status || '-'}
//                       </span>
//                     </td>
//                     <td
//                       className="px-3 py-2.5 text-center"
//                       onClick={(e) => e.stopPropagation()}
//                     >
//                       <Link
//                         to={`/store-analysis/overview/${encodeURIComponent(store.kdtk)}`}
//                         className="inline-flex items-center gap-1 rounded-lg bg-[#0066B3]/10 hover:bg-[#0066B3] text-[#0066B3] hover:text-white px-2.5 py-1.5 text-xs font-bold transition-colors"
//                       >
//                         <Eye className="w-3.5 h-3.5" />
//                         Detail
//                       </Link>
//                     </td>
//                   </tr>
//                 ))
//               )}
//             </tbody>
//           </table>
//         </div>

//         {data && data.total_pages > 0 && (
//           <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-slate-600">
//             <div>
//               Menampilkan halaman <span className="font-bold text-slate-900">{data.page}</span> dari{' '}
//               <span className="font-bold text-slate-900">{data.total_pages}</span> (Total{' '}
//               <span className="font-bold text-slate-900">
//                 {data.total_count.toLocaleString('id-ID')}
//               </span>{' '}
//               toko)
//             </div>
//             <div className="flex items-center gap-2">
//               <button
//                 type="button"
//                 disabled={page <= 1}
//                 onClick={() => setPage((p) => Math.max(1, p - 1))}
//                 className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
//               >
//                 <ChevronLeft className="w-3.5 h-3.5" />
//                 Sebelumnya
//               </button>
//               <button
//                 type="button"
//                 disabled={page >= data.total_pages}
//                 onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
//                 className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
//               >
//                 Berikutnya
//                 <ChevronRight className="w-3.5 h-3.5" />
//               </button>
//             </div>
//           </div>
//         )}
//       </div>
//     </div>
//   );
// };

// export default StoreOverviewPage;

import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Building2,
  ChevronLeft,
  ChevronRight,
  Eye,
  Filter,
  RotateCcw,
  Search,
  Store,
} from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

interface StoreDirectoryItem {
  kdtk: string;
  loc_id: string;
  store_name: string;
  branch_id: string;
  branch_name: string;
  region: string | null;
  sm: string;
  rlm: string;
  locam: string;
  location_status: string | null;
  province: string | null;
  regency: string | null;
  is_current: boolean;
  predecessor: string | null;
  store_format: string | null;
  store_type: string | null;
  domain: string | null;
  class: string | null;
  tglbuka: string | null;
  spdrab: number | null;
  latest_spd_periode: string | null;
  latest_spd: number | null;
  spd_status: 'OVER' | 'UNDER' | null;
  spd_ach_pct: number | null;
}

interface FilterOptions {
  sm: string[];
  rlm: string[];
  locam: string[];
  branches: string[];
  statuses: string[];
  store_formats: string[];
  store_types: string[];
  domains: string[];
}

interface StoreDirectoryResponse {
  total_count: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: StoreDirectoryItem[];
  filter_options: FilterOptions;
}

const formatCurrencyIDR = (val: number | null | undefined) => {
  if (val === null || val === undefined) return '-';
  return new Intl.NumberFormat('id-ID', {
    maximumFractionDigits: 0,
  }).format(val);
};

const formatDateShort = (isoDate: string | null | undefined) => {
  if (!isoDate) return '-';
  const d = new Date(`${isoDate.slice(0, 10)}T00:00:00`);
  return d.toLocaleDateString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
};

export const StoreOverviewPage: React.FC = () => {
  const { user, isLoading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [data, setData] = useState<StoreDirectoryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [q, setQ] = useState('');
  const [sm, setSm] = useState('');
  const [rlm, setRlm] = useState('');
  const [locam, setLocam] = useState('');
  const [branchId, setBranchId] = useState('');
  const [statusFilter, setStatusFilter] = useState('ACTIVE');
  const [storeFormat, setStoreFormat] = useState('');
  const [storeType, setStoreType] = useState('');
  const [domain, setDomain] = useState('');
  const [isCurrent, setIsCurrent] = useState('true');

  const [appliedFilters, setAppliedFilters] = useState({
    q: '',
    sm: '',
    rlm: '',
    locam: '',
    branch_id: '',
    status: 'ACTIVE',
    store_format: '',
    store_type: '',
    domain: '',
    is_current: 'true',
  });
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const fetchStores = useCallback(
    async (targetPage: number, filters: typeof appliedFilters) => {
      setLoading(true);
      setError(null);
      try {
        const params = new URLSearchParams();
        params.set('page', String(targetPage));
        params.set('page_size', String(pageSize));
        if (filters.q.trim()) params.set('q', filters.q.trim());
        if (filters.sm) params.set('sm', filters.sm);
        if (filters.rlm) params.set('rlm', filters.rlm);
        if (filters.locam) params.set('locam', filters.locam);
        if (filters.branch_id) params.set('branch_id', filters.branch_id);
        if (filters.status) params.set('status', filters.status);
        if (filters.store_format) params.set('store_format', filters.store_format);
        if (filters.store_type) params.set('store_type', filters.store_type);
        if (filters.domain) params.set('domain', filters.domain);
        if (filters.is_current) params.set('is_current', filters.is_current);

        const res = await apiClient.get<StoreDirectoryResponse>(
          `/stores/?${params.toString()}`
        );
        setData(res.data);
      } catch (err: any) {
        if (err?.response?.status === 401) {
          setError('Sesi login kedaluwarsa (401). Silakan login kembali.');
        } else {
          setError(err?.response?.data?.detail || 'Gagal memuat direktori toko.');
        }
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!authLoading && user) {
      fetchStores(page, appliedFilters);
    }
  }, [authLoading, user, page, appliedFilters, fetchStores]);

  const handleApplyFilter = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    setAppliedFilters({
      q,
      sm,
      rlm,
      locam,
      branch_id: branchId,
      status: statusFilter,
      store_format: storeFormat,
      store_type: storeType,
      domain,
      is_current: isCurrent,
    });
  };

  const handleResetFilter = () => {
    setQ('');
    setSm('');
    setRlm('');
    setLocam('');
    setBranchId('');
    setStatusFilter('ACTIVE');
    setStoreFormat('');
    setStoreType('');
    setDomain('');
    setIsCurrent('true');
    setPage(1);
    setAppliedFilters({
      q: '',
      sm: '',
      rlm: '',
      locam: '',
      branch_id: '',
      status: 'ACTIVE',
      store_format: '',
      store_type: '',
      domain: '',
      is_current: 'true',
    });
  };

  const opts = data?.filter_options;

  return (
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading || authLoading}
        title="Memuat Direktori Toko"
        subtitle="Mengambil profil toko & pencapaian SPD dalam cakupan hierarki Anda..."
      />

      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Store className="w-5 h-5 text-[#0066B3]" />
            <h1 className="text-lg md:text-xl font-bold text-slate-900">
              Store Overview — Direktori Toko
            </h1>
          </div>
          <p className="text-xs md:text-sm text-slate-500 mt-0.5">
            Pencarian master profil toko, hierarki wilayah, dan ringkasan performa SPD dalam cakupan akses Anda
          </p>
        </div>

        <div className="inline-flex items-center gap-2 rounded-lg bg-blue-50 border border-blue-200 px-3.5 py-2 text-xs font-bold text-[#0066B3]">
          <Building2 className="w-4 h-4" />
          <span>Total Toko Ditemukan: {(data?.total_count ?? 0).toLocaleString('id-ID')}</span>
        </div>
      </div>

      {/* Section 1: Filter & Pencarian Hierarki */}
      <form
        onSubmit={handleApplyFilter}
        className="bg-white rounded-xl border border-slate-200 shadow-sm p-4 md:p-5 space-y-4"
      >
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-5">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Cari KDTK / LOC ID / Nama Toko
            </label>
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Contoh: T87Y, LOC-..., SUDIRMAN..."
                className="w-full h-9 pl-9 pr-3 rounded-lg border border-slate-300 text-sm focus:border-[#0066B3] focus:outline-none"
              />
            </div>
          </div>

          <div className="md:col-span-2">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              SM
            </label>
            <select
              value={sm}
              onChange={(e) => {
                setSm(e.target.value);
                setRlm('');
                setLocam('');
                setBranchId('');
              }}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua SM</option>
              {(opts?.sm || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              RLM
            </label>
            <select
              value={rlm}
              onChange={(e) => {
                setRlm(e.target.value);
                setLocam('');
                setBranchId('');
              }}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua RLM</option>
              {(opts?.rlm || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-3">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              LOCAM
            </label>
            <select
              value={locam}
              onChange={(e) => {
                setLocam(e.target.value);
                setBranchId('');
              }}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua LOCAM</option>
              {(opts?.locam || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 items-end">
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Cabang
            </label>
            <select
              value={branchId}
              onChange={(e) => setBranchId(e.target.value)}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua Cabang</option>
              {(opts?.branches || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Status Lokasi
            </label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua Status</option>
              <option value="ACTIVE">ACTIVE</option>
              <option value="INACTIVE">INACTIVE</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Format Toko
            </label>
            <select
              value={storeFormat}
              onChange={(e) => setStoreFormat(e.target.value)}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua Format</option>
              {(opts?.store_formats || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Tipe Toko
            </label>
            <select
              value={storeType}
              onChange={(e) => setStoreType(e.target.value)}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua Tipe</option>
              {(opts?.store_types || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Domain
            </label>
            <select
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="">Semua Domain</option>
              {(opts?.domains || []).map((v) => (
                <option key={v} value={v}>
                  {v}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Profil KDTK
            </label>
            <select
              value={isCurrent}
              onChange={(e) => setIsCurrent(e.target.value)}
              className="w-full h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-sm font-medium text-slate-800 focus:border-[#0066B3] focus:outline-none"
            >
              <option value="true">Current (Aktif)</option>
              <option value="false">Historis (Non-Current)</option>
              <option value="">Semua Profil</option>
            </select>
          </div>
        </div>

        <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-100">
          <button
            type="button"
            onClick={handleResetFilter}
            className="h-9 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Reset
          </button>
          <button
            type="submit"
            className="h-9 inline-flex items-center gap-1.5 rounded-lg bg-[#0066B3] px-4 text-xs font-semibold text-white hover:bg-[#005291] shadow-xs cursor-pointer"
          >
            <Filter className="w-3.5 h-3.5" />
            Filter
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Section 2: Tabel Daftar Toko (Tanpa kolom LOC ID) */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs border-collapse whitespace-nowrap">
            <thead>
              <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                <th className="sticky left-0 z-10 bg-slate-100 px-3.5 py-2.5 text-left font-bold border-r border-slate-200">
                  KDTK
                </th>
                <th className="px-3.5 py-2.5 text-left font-bold border-r border-slate-200">
                  NAMA TOKO
                </th>
                <th className="px-3.5 py-2.5 text-left font-bold border-r border-slate-200">
                  CABANG (SM / RLM / LOCAM)
                </th>
                <th className="px-3.5 py-2.5 text-left font-bold border-r border-slate-200">
                  FORMAT / TIPE / DOMAIN
                </th>
                <th className="px-3.5 py-2.5 text-center font-bold border-r border-slate-200">
                  TGL GO
                </th>
                <th className="px-3.5 py-2.5 text-right font-bold border-r border-slate-200">
                  SPDRAB
                </th>
                <th className="px-3.5 py-2.5 text-right font-bold border-r border-slate-200">
                  SPD TERAKHIR
                </th>
                <th className="px-3.5 py-2.5 text-center font-bold border-r border-slate-200">
                  STATUS
                </th>
                <th className="px-3.5 py-2.5 text-center font-bold">
                  DETAIL
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {!data || data.items.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-4 py-8 text-center text-slate-400">
                    Tidak ditemukan toko yang sesuai dengan kriteria filter Anda.
                  </td>
                </tr>
              ) : (
                data.items.map((store) => (
                  <tr
                    key={store.kdtk}
                    onClick={() =>
                      navigate(`/store-analysis/overview/${encodeURIComponent(store.kdtk)}`)
                    }
                    className="hover:bg-blue-50/50 transition-colors cursor-pointer"
                  >
                    <td className="sticky left-0 z-10 bg-white px-3.5 py-2.5 font-mono font-bold text-[#0066B3] border-r border-slate-200">
                      <div className="flex items-center gap-1.5">
                        <span>{store.kdtk}</span>
                        {!store.is_current && (
                          <span className="px-1.5 py-0.5 text-[10px] rounded bg-slate-100 text-slate-500">
                            HIST
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-3.5 py-2.5 border-r border-slate-200">
                      <div className="font-bold text-slate-900">{store.store_name || '-'}</div>
                      <div className="text-[11px] text-slate-500">
                        {[store.regency, store.province].filter(Boolean).join(', ') || '-'}
                      </div>
                    </td>
                    <td className="px-3.5 py-2.5 border-r border-slate-200">
                      <div className="font-bold text-slate-800">
                        {store.branch_id} — {store.branch_name}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        SM: {store.sm} • RLM: {store.rlm} • LOCAM: {store.locam}
                      </div>
                    </td>
                    <td className="px-3.5 py-2.5 border-r border-slate-200">
                      <div className="font-semibold text-slate-800">
                        {[store.store_format, store.store_type].filter(Boolean).join(' / ') || '-'}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        {store.domain || '-'} {store.class ? `(${store.class})` : ''}
                      </div>
                    </td>
                    <td className="px-3.5 py-2.5 text-center text-slate-700 border-r border-slate-200">
                      {formatDateShort(store.tglbuka)}
                    </td>
                    <td className="px-3.5 py-2.5 text-right font-semibold text-slate-700 border-r border-slate-200">
                      {formatCurrencyIDR(store.spdrab)}
                    </td>
                    <td className="px-3.5 py-2.5 text-right border-r border-slate-200">
                      <div className="font-bold text-slate-900">
                        {formatCurrencyIDR(store.latest_spd)}
                      </div>
                      {store.spd_status && (
                        <span
                          className={`inline-block mt-0.5 px-1.5 py-0.5 rounded text-[10px] font-bold ${
                            store.spd_status === 'OVER'
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-red-100 text-red-700'
                          }`}
                        >
                          {store.spd_status} ({store.spd_ach_pct}%)
                        </span>
                      )}
                    </td>
                    <td className="px-3.5 py-2.5 text-center border-r border-slate-200">
                      <span
                        className={`inline-flex px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          store.location_status === 'ACTIVE'
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-slate-200 text-slate-600'
                        }`}
                      >
                        {store.location_status || '-'}
                      </span>
                    </td>
                    <td
                      className="px-3.5 py-2.5 text-center"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Link
                        to={`/store-analysis/overview/${encodeURIComponent(store.kdtk)}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-[#0066B3]/10 hover:bg-[#0066B3] text-[#0066B3] hover:text-white px-2.5 py-1.5 text-xs font-bold transition-colors"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        Detail
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        {data && data.total_pages > 0 && (
          <div className="px-4 py-3 bg-slate-50 border-t border-slate-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-slate-600">
            <div>
              Menampilkan halaman <span className="font-bold text-slate-900">{data.page}</span> dari{' '}
              <span className="font-bold text-slate-900">{data.total_pages}</span> (Total{' '}
              <span className="font-bold text-slate-900">
                {data.total_count.toLocaleString('id-ID')}
              </span>{' '}
              toko)
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
                Sebelumnya
              </button>
              <button
                type="button"
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 bg-white font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40 disabled:pointer-events-none cursor-pointer"
              >
                Berikutnya
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default StoreOverviewPage;