// import React, { useEffect, useState } from 'react';
// import { Link, useParams } from 'react-router-dom';
// import {
//   ArrowLeft,
//   ExternalLink,
//   History,
//   LineChart as LineChartIcon,
//   MapPin,
//   Ruler,
//   Store,
//   TrendingUp,
// } from 'lucide-react';
// import {
//   Chart as ChartJS,
//   CategoryScale,
//   LinearScale,
//   PointElement,
//   LineElement,
//   BarElement,
//   Tooltip,
//   Legend,
//   Filler,
// } from 'chart.js';
// import { Line, Bar } from 'react-chartjs-2';
// import apiClient from '../../api/client';
// import { useAuth } from '../../context/AuthContext';
// import { LoadingModal } from '../../components/layout/LoadingModal';

// ChartJS.register(
//   CategoryScale,
//   LinearScale,
//   PointElement,
//   LineElement,
//   BarElement,
//   Tooltip,
//   Legend,
//   Filler
// );

// interface SpdHistoryItem {
//   periode: string;
//   spd: number | null;
//   spd_dry: number | null;
//   spd_coffee: number | null;
//   spd_noncoffee: number | null;
//   std: number | null;
//   apc: number | null;
//   gm: number | null;
//   spdrab: number | null;
//   ach_pct: number | null;
//   status: 'OVER' | 'UNDER' | null;
// }

// interface PnlHistoryItem {
//   periode: string;
//   pnl: number | null;
//   ebit: number | null;
//   ebitda: number | null;
// }

// interface StoreDetailResponse {
//   profile: Record<string, any>;
//   predecessor_info: Record<string, any> | null;
//   sibling_profiles: Record<string, any>[];
//   spd_history: SpdHistoryItem[];
//   pnl_history: PnlHistoryItem[];
// }

// const fmtNum = (v: number | null | undefined, digits = 0) => {
//   if (v === null || v === undefined) return '-';
//   return new Intl.NumberFormat('en-US', {
//     minimumFractionDigits: digits,
//     maximumFractionDigits: digits,
//   }).format(v);
// };

// const fmtDate = (iso: string | null | undefined) => {
//   if (!iso) return '-';
//   const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
//   return d.toLocaleDateString('id-ID', {
//     day: '2-digit',
//     month: 'short',
//     year: 'numeric',
//   });
// };

// const fmtMonth = (iso: string | null | undefined) => {
//   if (!iso) return '-';
//   const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
//   return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
// };

// const InfoItem: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
//   <div className="border-b border-slate-100 pb-2">
//     <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-400">
//       {label}
//     </span>
//     <span className="block text-xs md:text-sm font-semibold text-slate-800 mt-0.5">
//       {value ?? '-'}
//     </span>
//   </div>
// );

// export const StoreDetailPage: React.FC = () => {
//   const { kdtk } = useParams<{ kdtk: string }>();
//   const { user, isLoading: authLoading } = useAuth();

//   const [data, setData] = useState<StoreDetailResponse | null>(null);
//   const [loading, setLoading] = useState(true);
//   const [error, setError] = useState<string | null>(null);

//   useEffect(() => {
//     if (authLoading || !user || !kdtk) return;
//     let active = true;
//     setLoading(true);
//     setError(null);

//     apiClient
//       .get<StoreDetailResponse>(`/stores/${encodeURIComponent(kdtk)}/`)
//       .then((res) => {
//         if (active) setData(res.data);
//       })
//       .catch((err) => {
//         if (!active) return;
//         if (err?.response?.status === 404) {
//           setError(err?.response?.data?.detail || 'Data toko tidak ditemukan.');
//         } else if (err?.response?.status === 401) {
//           setError('Sesi login tidak valid (401). Silakan login ulang.');
//         } else {
//           setError('Gagal memuat detail toko.');
//         }
//       })
//       .finally(() => {
//         if (active) setLoading(false);
//       });

//     return () => {
//       active = false;
//     };
//   }, [authLoading, user, kdtk]);

//   const p = data?.profile;
//   const hasCoords =
//     p?.latitude !== null &&
//     p?.latitude !== undefined &&
//     p?.longitude !== null &&
//     p?.longitude !== undefined;
//   const googleMapsUrl = hasCoords
//     ? `https://www.google.com/maps?q=${p.latitude},${p.longitude}`
//     : null;

//   const spdLabels = (data?.spd_history || []).map((s) => fmtMonth(s.periode));
//   const spdChartData = {
//     labels: spdLabels,
//     datasets: [
//       {
//         label: 'SPD Aktual',
//         data: (data?.spd_history || []).map((s) => s.spd ?? 0),
//         borderColor: '#0066B3',
//         backgroundColor: 'rgba(0, 102, 179, 0.12)',
//         borderWidth: 2.5,
//         pointRadius: 4,
//         tension: 0.25,
//         fill: true,
//       },
//       {
//         label: 'Target SPDRAB',
//         data: (data?.spd_history || []).map((s) => s.spdrab ?? 0),
//         borderColor: '#E31E24',
//         backgroundColor: 'transparent',
//         borderDash: [6, 4],
//         borderWidth: 2,
//         pointRadius: 0,
//         tension: 0,
//       },
//     ],
//   };

//   const pnlLabels = (data?.pnl_history || []).map((x) => fmtMonth(x.periode));
//   const pnlChartData = {
//     labels: pnlLabels,
//     datasets: [
//       {
//         label: 'Net P&L',
//         data: (data?.pnl_history || []).map((x) => x.pnl ?? 0),
//         backgroundColor: (data?.pnl_history || []).map((x) =>
//           (x.pnl ?? 0) >= 0 ? 'rgba(16, 185, 129, 0.78)' : 'rgba(225, 29, 72, 0.78)'
//         ),
//         borderRadius: 4,
//       },
//       {
//         label: 'EBITDA',
//         data: (data?.pnl_history || []).map((x) => x.ebitda ?? 0),
//         backgroundColor: 'rgba(0, 102, 179, 0.75)',
//         borderRadius: 4,
//       },
//     ],
//   };

//   return (
//     <div className="space-y-6">
//       <LoadingModal
//         isOpen={loading || authLoading}
//         title={`Memuat Profil Toko ${kdtk || ''}`}
//         subtitle="Mengambil atribut master toko, koordinat lokasi, dan riwayat SPD & P&L..."
//       />

//       <div>
//         <Link
//           to="/store-analysis/overview"
//           className="inline-flex items-center gap-1.5 text-xs font-bold text-[#0066B3] hover:underline"
//         >
//           <ArrowLeft className="w-4 h-4" />
//           Kembali ke Direktori Toko
//         </Link>
//       </div>

//       {error && (
//         <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
//           {error}
//         </div>
//       )}

//       {p && (
//         <>
//           <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
//             <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 border-b border-slate-100 pb-4">
//               <div>
//                 <div className="flex flex-wrap items-center gap-2">
//                   <span className="px-2.5 py-1 rounded-md bg-[#0066B3] text-white font-mono text-sm font-extrabold">
//                     {p.kdtk}
//                   </span>
//                   <span className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-mono text-xs font-bold">
//                     LOC ID: {p.loc_id}
//                   </span>
//                   <span
//                     className={`px-2.5 py-1 rounded-full text-xs font-bold ${
//                       p.location_status === 'ACTIVE'
//                         ? 'bg-emerald-100 text-emerald-800'
//                         : 'bg-slate-200 text-slate-700'
//                     }`}
//                   >
//                     {p.location_status || 'UNKNOWN'}
//                   </span>
//                   <span
//                     className={`px-2.5 py-1 rounded-full text-xs font-bold ${
//                       p.is_current
//                         ? 'bg-blue-100 text-[#0066B3]'
//                         : 'bg-amber-100 text-amber-800'
//                     }`}
//                   >
//                     {p.is_current ? 'PROFIL AKTIF (CURRENT)' : 'PROFIL HISTORIS'}
//                   </span>
//                 </div>
//                 <h1 className="text-xl md:text-2xl font-extrabold text-slate-900 mt-2">
//                   {p.store_name || '-'}
//                 </h1>
//                 <p className="text-xs text-slate-500 mt-0.5">
//                   Cabang{' '}
//                   <span className="font-bold text-slate-700">
//                     {p.branch_id} — {p.branch_full_name || '-'}
//                   </span>{' '}
//                   • Region{' '}
//                   <span className="font-bold text-slate-700">
//                     {p.hierarchy?.region || '-'}
//                   </span>{' '}
//                   • DC <span className="font-bold text-slate-700">{p.dc || '-'}</span>
//                 </p>
//               </div>

//               <div className="grid grid-cols-4 gap-2 bg-slate-50 border border-slate-200 rounded-xl p-3 text-center">
//                 <div>
//                   <span className="block text-[10px] font-bold text-slate-400">SM</span>
//                   <span className="text-xs font-extrabold text-slate-800">
//                     {p.hierarchy?.sm}
//                   </span>
//                 </div>
//                 <div>
//                   <span className="block text-[10px] font-bold text-slate-400">RLM</span>
//                   <span className="text-xs font-extrabold text-slate-800">
//                     {p.hierarchy?.rlm}
//                   </span>
//                 </div>
//                 <div>
//                   <span className="block text-[10px] font-bold text-slate-400">LOCAM</span>
//                   <span className="text-xs font-extrabold text-slate-800">
//                     {p.hierarchy?.locam}
//                   </span>
//                 </div>
//                 <div>
//                   <span className="block text-[10px] font-bold text-slate-400">CABANG</span>
//                   <span className="text-xs font-extrabold text-[#0066B3]">
//                     {p.branch_id}
//                   </span>
//                 </div>
//               </div>
//             </div>

//             {(p.predecessor ||
//               (data?.sibling_profiles && data.sibling_profiles.length > 1)) && (
//               <div className="bg-amber-50/70 border border-amber-200 rounded-lg p-3 text-xs flex flex-wrap items-center justify-between gap-2">
//                 <div className="flex items-center gap-2 text-amber-900">
//                   <History className="w-4 h-4 shrink-0" />
//                   <span>
//                     <strong>Riwayat Relasi KDTK:</strong>{' '}
//                     {p.predecessor ? (
//                       <>
//                         Predecessor toko ini adalah{' '}
//                         <Link
//                           to={`/store-analysis/overview/${encodeURIComponent(p.predecessor)}`}
//                           className="font-mono font-bold underline text-[#0066B3]"
//                         >
//                           {p.predecessor}
//                         </Link>
//                         {data?.predecessor_info?.store_name
//                           ? ` (${data.predecessor_info.store_name})`
//                           : ''}
//                         .
//                       </>
//                     ) : (
//                       'Terdapat lebih dari satu KDTK terdaftar pada LOC ID ini.'
//                     )}
//                   </span>
//                 </div>

//                 {data?.sibling_profiles && data.sibling_profiles.length > 1 && (
//                   <div className="flex flex-wrap items-center gap-1.5">
//                     <span className="text-slate-600 font-semibold">KDTK di LOC ID ini:</span>
//                     {data.sibling_profiles.map((sib) => (
//                       <Link
//                         key={sib.kdtk}
//                         to={`/store-analysis/overview/${encodeURIComponent(sib.kdtk)}`}
//                         className={`px-2 py-0.5 rounded font-mono font-bold ${
//                           sib.kdtk === p.kdtk
//                             ? 'bg-[#0066B3] text-white'
//                             : 'bg-white border border-slate-300 text-slate-700 hover:bg-slate-100'
//                         }`}
//                       >
//                         {sib.kdtk}
//                       </Link>
//                     ))}
//                   </div>
//                 )}
//               </div>
//             )}
//           </div>

//           <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
//             <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
//               <Store className="w-4 h-4 text-[#0066B3]" />
//               <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
//                 Section 2 — Profil Bisnis, Klasifikasi &amp; Target RAB
//               </h2>
//             </div>

//             <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-4">
//               <InfoItem label="Store Format" value={p.store_format} />
//               <InfoItem label="Store Type" value={p.store_type} />
//               <InfoItem label="Class" value={p.class} />
//               <InfoItem label="Subclass" value={p.subclass} />
//               <InfoItem label="Domain" value={p.domain} />
//               <InfoItem label="Subdomain" value={p.subdomain} />
//               <InfoItem label="Socioclass" value={p.socioclass} />
//             </div>

//             <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-4 pt-1">
//               <InfoItem label="Tanggal GO (Buka)" value={fmtDate(p.tglbuka)} />
//               <InfoItem label="Tanggal PKM" value={fmtDate(p.tglpkm)} />
//               <InfoItem label="Tanggal Tutup" value={fmtDate(p.tgltutup)} />
//               <InfoItem label="Toko Baru" value={fmtDate(p.tokobaru)} />
//               <InfoItem label="Toko Tutup" value={fmtDate(p.tokotutup)} />
//               <InfoItem label="Mutasi In" value={fmtDate(p.mutasiin)} />
//               <InfoItem label="Mutasi Out" value={fmtDate(p.mutasiout)} />
//             </div>

//             <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 bg-blue-50/50 border border-blue-100 rounded-xl p-4">
//               <InfoItem label="Jumlah Modis" value={fmtNum(p.modis)} />
//               <InfoItem label="Jumlah Cooler" value={fmtNum(p.cooler)} />
//               <InfoItem label="SPDRAB Total" value={`Rp ${fmtNum(p.spdrab)}`} />
//               <InfoItem label="SPDRAB Dry" value={`Rp ${fmtNum(p.spdrab_dry)}`} />
//               <InfoItem label="SPDRAB Coffee" value={`Rp ${fmtNum(p.spdrab_coffee)}`} />
//               <InfoItem
//                 label="SPDRAB Non-Coffee"
//                 value={`Rp ${fmtNum(p.spdrab_noncoffee)}`}
//               />
//             </div>
//           </div>

//           <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
//             <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
//               <div className="flex items-center justify-between border-b border-slate-200 pb-3">
//                 <div className="flex items-center gap-2">
//                   <MapPin className="w-4 h-4 text-[#0066B3]" />
//                   <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
//                     Lokasi &amp; Koordinat
//                   </h2>
//                 </div>
//                 {googleMapsUrl && (
//                   <a
//                     href={googleMapsUrl}
//                     target="_blank"
//                     rel="noopener noreferrer"
//                     className="inline-flex items-center gap-1 rounded-lg bg-[#0066B3] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#005291]"
//                   >
//                     <span>Google Maps</span>
//                     <ExternalLink className="w-3 h-3" />
//                   </a>
//                 )}
//               </div>

//               <div className="grid grid-cols-2 gap-4">
//                 <InfoItem label="Provinsi" value={p.province} />
//                 <InfoItem label="Kabupaten / Kota" value={p.regency} />
//                 <InfoItem label="Kecamatan" value={p.district} />
//                 <InfoItem label="Kelurahan / Desa" value={p.village} />
//                 <InfoItem
//                   label="Latitude (PostGIS)"
//                   value={hasCoords ? String(p.latitude) : 'Belum tersedia'}
//                 />
//                 <InfoItem
//                   label="Longitude (PostGIS)"
//                   value={hasCoords ? String(p.longitude) : 'Belum tersedia'}
//                 />
//               </div>

//               <div className="pt-2 border-t border-slate-100 grid grid-cols-2 gap-4">
//                 <InfoItem label="Bentuk Bangunan" value={p.bentuk_bangunan} />
//                 <InfoItem label="Area Digunakan" value={p.area_digunakan} />
//                 <InfoItem label="Jumlah Lantai" value={p.jumlah_lantai} />
//                 <InfoItem
//                   label="Daya Listrik"
//                   value={p.daya_listrik_watt ? `${fmtNum(p.daya_listrik_watt)} Watt` : '-'}
//                 />
//               </div>
//             </div>

//             <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
//               <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
//                 <Ruler className="w-4 h-4 text-[#0066B3]" />
//                 <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
//                   Dimensi Fisik Tanah, Bangunan &amp; Area Operasional
//                 </h2>
//               </div>

//               <div className="overflow-x-auto">
//                 <table className="w-full text-xs border-collapse">
//                   <thead>
//                     <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
//                       <th className="px-3.5 py-2 text-left font-bold">OBJEK FISIK</th>
//                       <th className="px-3.5 py-2 text-right font-bold">LEBAR (m)</th>
//                       <th className="px-3.5 py-2 text-right font-bold">PANJANG (m)</th>
//                       <th className="px-3.5 py-2 text-right font-bold">LUAS (m²)</th>
//                     </tr>
//                   </thead>
//                   <tbody className="divide-y divide-slate-200">
//                     <tr>
//                       <td className="px-3.5 py-2.5 font-bold text-slate-800">Tanah</td>
//                       <td className="px-3.5 py-2.5 text-right">{fmtNum(p.lebar_tanah_m, 2)}</td>
//                       <td className="px-3.5 py-2.5 text-right">{fmtNum(p.panjang_tanah_m, 2)}</td>
//                       <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
//                         {fmtNum(p.luas_tanah_m2, 2)}
//                       </td>
//                     </tr>
//                     <tr>
//                       <td className="px-3.5 py-2.5 font-bold text-slate-800">Bangunan</td>
//                       <td className="px-3.5 py-2.5 text-right">{fmtNum(p.lebar_bangunan_m, 2)}</td>
//                       <td className="px-3.5 py-2.5 text-right">{fmtNum(p.panjang_bangunan_m, 2)}</td>
//                       <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
//                         {fmtNum(p.luas_bangunan_m2, 2)}
//                       </td>
//                     </tr>
//                     <tr>
//                       <td className="px-3.5 py-2.5 font-bold text-slate-800">Sales Area</td>
//                       <td className="px-3.5 py-2.5 text-right">{fmtNum(p.lebar_sales_area_m, 2)}</td>
//                       <td className="px-3.5 py-2.5 text-right">{fmtNum(p.panjang_sales_area_m, 2)}</td>
//                       <td className="px-3.5 py-2.5 text-right font-bold text-[#0066B3]">
//                         {fmtNum(p.luas_sales_area_m2, 2)}
//                       </td>
//                     </tr>
//                     <tr>
//                       <td className="px-3.5 py-2.5 font-bold text-slate-800">Gudang</td>
//                       <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
//                       <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
//                       <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
//                         {fmtNum(p.luas_gudang_m2, 2)}
//                       </td>
//                     </tr>
//                     <tr>
//                       <td className="px-3.5 py-2.5 font-bold text-slate-800">Area Parkir</td>
//                       <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
//                       <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
//                       <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
//                         {fmtNum(p.luas_parkir_m2, 2)}
//                       </td>
//                     </tr>
//                   </tbody>
//                 </table>
//               </div>
//             </div>
//           </div>

//           <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
//             <div className="flex items-center justify-between border-b border-slate-200 pb-3">
//               <div className="flex items-center gap-2">
//                 <LineChartIcon className="w-4 h-4 text-[#0066B3]" />
//                 <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
//                   Section 4 — Trend Performa SPD (12 Bulan Terakhir)
//                 </h2>
//               </div>
//               <span className="text-xs text-slate-500">
//                 {data?.spd_history?.length || 0} Periode Tercatat
//               </span>
//             </div>

//             {data?.spd_history && data.spd_history.length > 0 ? (
//               <>
//                 <div className="h-64 w-full">
//                   <Line
//                     data={spdChartData}
//                     options={{
//                       responsive: true,
//                       maintainAspectRatio: false,
//                       plugins: {
//                         legend: { position: 'top' },
//                       },
//                       scales: {
//                         y: { beginAtZero: true },
//                       },
//                     }}
//                   />
//                 </div>

//                 <div className="overflow-x-auto">
//                   <table className="w-full text-xs border-collapse whitespace-nowrap">
//                     <thead>
//                       <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
//                         <th className="px-3 py-2 text-left font-bold">PERIODE</th>
//                         <th className="px-3 py-2 text-right font-bold">SPD</th>
//                         <th className="px-3 py-2 text-right font-bold">SPDRAB</th>
//                         <th className="px-3 py-2 text-center font-bold">STATUS</th>
//                         <th className="px-3 py-2 text-right font-bold">SPD DRY</th>
//                         <th className="px-3 py-2 text-right font-bold">SPD COFFEE</th>
//                         <th className="px-3 py-2 text-right font-bold">SPD NON-COFFEE</th>
//                         <th className="px-3 py-2 text-right font-bold">STD</th>
//                         <th className="px-3 py-2 text-right font-bold">APC</th>
//                         <th className="px-3 py-2 text-right font-bold">GM</th>
//                       </tr>
//                     </thead>
//                     <tbody className="divide-y divide-slate-200">
//                       {data.spd_history.map((s) => (
//                         <tr key={s.periode} className="hover:bg-slate-50">
//                           <td className="px-3 py-2 font-bold text-slate-800">
//                             {fmtMonth(s.periode)}
//                           </td>
//                           <td className="px-3 py-2 text-right font-bold text-[#0066B3]">
//                             {fmtNum(s.spd)}
//                           </td>
//                           <td className="px-3 py-2 text-right text-slate-600">
//                             {fmtNum(s.spdrab)}
//                           </td>
//                           <td className="px-3 py-2 text-center">
//                             {s.status ? (
//                               <span
//                                 className={`px-2 py-0.5 rounded text-[10px] font-bold ${
//                                   s.status === 'OVER'
//                                     ? 'bg-emerald-100 text-emerald-800'
//                                     : 'bg-red-100 text-red-700'
//                                 }`}
//                               >
//                                 {s.status} ({s.ach_pct}%)
//                               </span>
//                             ) : (
//                               '-'
//                             )}
//                           </td>
//                           <td className="px-3 py-2 text-right">{fmtNum(s.spd_dry)}</td>
//                           <td className="px-3 py-2 text-right">{fmtNum(s.spd_coffee)}</td>
//                           <td className="px-3 py-2 text-right">{fmtNum(s.spd_noncoffee)}</td>
//                           <td className="px-3 py-2 text-right">{fmtNum(s.std, 1)}</td>
//                           <td className="px-3 py-2 text-right">{fmtNum(s.apc)}</td>
//                           <td className="px-3 py-2 text-right">{fmtNum(s.gm, 2)}</td>
//                         </tr>
//                       ))}
//                     </tbody>
//                   </table>
//                 </div>
//               </>
//             ) : (
//               <p className="text-xs text-slate-400 py-4 text-center">
//                 Belum ada riwayat data SPD bulanan untuk toko ini.
//               </p>
//             )}
//           </div>

//           <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
//             <div className="flex items-center justify-between border-b border-slate-200 pb-3">
//               <div className="flex items-center gap-2">
//                 <TrendingUp className="w-4 h-4 text-[#0066B3]" />
//                 <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
//                   Section 5 — Trend Performa P&amp;L (12 Bulan Terakhir)
//                 </h2>
//               </div>
//               <span className="text-xs text-slate-500">
//                 {data?.pnl_history?.length || 0} Periode Tercatat
//               </span>
//             </div>

//             {data?.pnl_history && data.pnl_history.length > 0 ? (
//               <>
//                 <div className="h-64 w-full">
//                   <Bar
//                     data={pnlChartData}
//                     options={{
//                       responsive: true,
//                       maintainAspectRatio: false,
//                       plugins: {
//                         legend: { position: 'top' },
//                       },
//                     }}
//                   />
//                 </div>

//                 <div className="overflow-x-auto">
//                   <table className="w-full text-xs border-collapse whitespace-nowrap">
//                     <thead>
//                       <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
//                         <th className="px-3.5 py-2 text-left font-bold">PERIODE</th>
//                         <th className="px-3.5 py-2 text-right font-bold">NET P&amp;L</th>
//                         <th className="px-3.5 py-2 text-right font-bold">EBIT</th>
//                         <th className="px-3.5 py-2 text-right font-bold">EBITDA</th>
//                         <th className="px-3.5 py-2 text-center font-bold">STATUS P&amp;L</th>
//                       </tr>
//                     </thead>
//                     <tbody className="divide-y divide-slate-200">
//                       {data.pnl_history.map((item) => {
//                         const isProfit = (item.pnl ?? 0) >= 0;
//                         return (
//                           <tr key={item.periode} className="hover:bg-slate-50">
//                             <td className="px-3.5 py-2 font-bold text-slate-800">
//                               {fmtMonth(item.periode)}
//                             </td>
//                             <td
//                               className={`px-3.5 py-2 text-right font-bold ${
//                                 isProfit ? 'text-emerald-700' : 'text-red-600'
//                               }`}
//                             >
//                               {fmtNum(item.pnl)}
//                             </td>
//                             <td className="px-3.5 py-2 text-right">{fmtNum(item.ebit)}</td>
//                             <td className="px-3.5 py-2 text-right">{fmtNum(item.ebitda)}</td>
//                             <td className="px-3.5 py-2 text-center">
//                               <span
//                                 className={`px-2 py-0.5 rounded text-[10px] font-bold ${
//                                   isProfit
//                                     ? 'bg-emerald-100 text-emerald-800'
//                                     : 'bg-red-100 text-red-700'
//                                 }`}
//                               >
//                                 {isProfit ? 'PROFIT' : 'LOSS'}
//                               </span>
//                             </td>
//                           </tr>
//                         );
//                       })}
//                     </tbody>
//                   </table>
//                 </div>
//               </>
//             ) : (
//               <p className="text-xs text-slate-400 py-4 text-center">
//                 Belum ada riwayat data P&amp;L untuk toko ini.
//               </p>
//             )}
//           </div>
//         </>
//       )}
//     </div>
//   );
// };

// export default StoreDetailPage;

import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  Building2,
  CalendarClock,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  FileSpreadsheet,
  History,
  LineChart as LineChartIcon,
  MapPin,
  Ruler,
  Store,
  TrendingUp,
} from 'lucide-react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend,
  Filler,
} from 'chart.js';
import { Line, Bar } from 'react-chartjs-2';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend,
  Filler
);

interface SpdHistoryItem {
  periode: string;
  spd: number | null;
  spd_dry: number | null;
  spd_coffee: number | null;
  spd_noncoffee: number | null;
  std: number | null;
  apc: number | null;
  gm: number | null;
  spdrab: number | null;
  ach_pct: number | null;
  status: 'OVER' | 'UNDER' | null;
}

interface PnlHistoryItem {
  periode: string;
  pnl: number | null;
  ebit: number | null;
  ebitda: number | null;
}

type PnlMetricKey = 'pnl' | 'ebit' | 'ebitda';

const PNL_METRIC_CONFIG: Record<
  PnlMetricKey,
  { label: string; positiveColor: string; negativeColor: string }
> = {
  pnl: {
    label: 'Net P&L',
    positiveColor: 'rgba(16, 185, 129, 0.82)',
    negativeColor: 'rgba(225, 29, 72, 0.82)',
  },
  ebit: {
    label: 'EBIT',
    positiveColor: 'rgba(245, 158, 11, 0.82)',
    negativeColor: 'rgba(225, 29, 72, 0.82)',
  },
  ebitda: {
    label: 'EBITDA',
    positiveColor: 'rgba(0, 102, 179, 0.82)',
    negativeColor: 'rgba(225, 29, 72, 0.82)',
  },
};

interface LeaseRecordItem {
  kdtk: string;
  periode_sewa: string | null;
  is_current: boolean;
  status_sewa: string | null;
  type_sewa: string | null;
  mulai_sewa: string | null;
  akhir_sewa: string | null;
  durasi_sewa: number | null;
  tahun_opsi: number | null;
  estimasi_jatuh_tempo_opsi: string | null;
  grace_period_bulan: number | null;
  total_sewa: number | null;
  sewa_per_tahun: number | null;
  nilai_sipil: number | null;
  total_investasi_pph_ppn: number | null;
  ebitda_investasi: number | null;
  payback_investasi_tahun: number | null;
  status_pajak: string | null;
  days_to_expiry?: number | null;
  expiry_status?: 'EXPIRED' | 'EXPIRING_SOON' | 'ACTIVE' | 'NO_EXPIRY';
  avg_actual_ebitda_12m?: number | null;
  ebitda_ach_pct?: number | null;
}

interface StoreDetailResponse {
  profile: Record<string, any>;
  predecessor_info: Record<string, any> | null;
  sibling_profiles: Record<string, any>[];
  spd_history: SpdHistoryItem[];
  pnl_history: PnlHistoryItem[];
  active_lease: LeaseRecordItem | null;
  lease_history: LeaseRecordItem[];
}

const fmtNum = (v: number | null | undefined, digits = 0) => {
  if (v === null || v === undefined) return '-';
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(v);
};

const fmtDate = (iso: string | null | undefined) => {
  if (!iso) return '-';
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
  return d.toLocaleDateString('id-ID', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
};

const fmtMonth = (iso: string | null | undefined) => {
  if (!iso) return '-';
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

const InfoItem: React.FC<{ label: string; value: React.ReactNode }> = ({ label, value }) => (
  <div className="border-b border-slate-100 pb-2">
    <span className="block text-[10px] font-bold uppercase tracking-wider text-slate-400">
      {label}
    </span>
    <span className="block text-xs md:text-sm font-semibold text-slate-800 mt-0.5">
      {value ?? '-'}
    </span>
  </div>
);

export const StoreDetailPage: React.FC = () => {
  const { kdtk } = useParams<{ kdtk: string }>();
  const { user, isLoading: authLoading } = useAuth();

  const [data, setData] = useState<StoreDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedPnlMetric, setSelectedPnlMetric] = useState<PnlMetricKey>('pnl');
  const [showLeaseHistory, setShowLeaseHistory] = useState(false);

  useEffect(() => {
    if (authLoading || !user || !kdtk) return;
    let active = true;
    setLoading(true);
    setError(null);

    apiClient
      .get<StoreDetailResponse>(`/stores/${encodeURIComponent(kdtk)}/`)
      .then((res) => {
        if (active) setData(res.data);
      })
      .catch((err) => {
        if (!active) return;
        if (err?.response?.status === 404) {
          setError(err?.response?.data?.detail || 'Data toko tidak ditemukan.');
        } else if (err?.response?.status === 401) {
          setError('Sesi login tidak valid (401). Silakan login ulang.');
        } else {
          setError('Gagal memuat detail toko.');
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [authLoading, user, kdtk]);

  const p = data?.profile;
  const hasCoords =
    p?.latitude !== null &&
    p?.latitude !== undefined &&
    p?.longitude !== null &&
    p?.longitude !== undefined;
  const googleMapsUrl = hasCoords
    ? `https://www.google.com/maps?q=${p.latitude},${p.longitude}`
    : null;

  const spdLabels = (data?.spd_history || []).map((s) => fmtMonth(s.periode));
  const spdChartData = {
    labels: spdLabels,
    datasets: [
      {
        label: 'SPD Aktual',
        data: (data?.spd_history || []).map((s) => s.spd ?? 0),
        borderColor: '#0066B3',
        backgroundColor: 'rgba(0, 102, 179, 0.12)',
        borderWidth: 2.5,
        pointRadius: 4,
        tension: 0.25,
        fill: true,
      },
      {
        label: 'Target SPDRAB',
        data: (data?.spd_history || []).map((s) => s.spdrab ?? 0),
        borderColor: '#E31E24',
        backgroundColor: 'transparent',
        borderDash: [6, 4],
        borderWidth: 2,
        pointRadius: 0,
        tension: 0,
      },
    ],
  };

  const pnlLabels = (data?.pnl_history || []).map((x) => fmtMonth(x.periode));
  const activeMetricCfg = PNL_METRIC_CONFIG[selectedPnlMetric];
  const pnlValues = (data?.pnl_history || []).map((x) => x[selectedPnlMetric] ?? 0);

  const pnlChartData = {
    labels: pnlLabels,
    datasets: [
      {
        label: activeMetricCfg.label,
        data: pnlValues,
        backgroundColor: pnlValues.map((val) =>
          val >= 0 ? activeMetricCfg.positiveColor : activeMetricCfg.negativeColor
        ),
        borderRadius: 4,
      },
    ],
  };

  return (
    <div className="space-y-6">
      <LoadingModal
        isOpen={loading || authLoading}
        title={`Memuat Profil Toko ${kdtk || ''}`}
        subtitle="Mengambil atribut master toko, koordinat lokasi, dan riwayat SPD & P&L..."
      />

      <div>
        <Link
          to="/store-analysis/overview"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-[#0066B3] hover:underline"
        >
          <ArrowLeft className="w-4 h-4" />
          Kembali ke Direktori Toko
        </Link>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {p && (
        <>
          {/* SECTION 1: Header & Ringkasan Status Toko */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
            <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2.5 py-1 rounded-md bg-[#0066B3] text-white font-mono text-sm font-extrabold">
                    {p.kdtk}
                  </span>
                  <span className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-mono text-xs font-bold">
                    LOC ID: {p.loc_id}
                  </span>
                  <span
                    className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                      p.location_status === 'ACTIVE'
                        ? 'bg-emerald-100 text-emerald-800'
                        : 'bg-slate-200 text-slate-700'
                    }`}
                  >
                    {p.location_status || 'UNKNOWN'}
                  </span>
                  <span
                    className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                      p.is_current
                        ? 'bg-blue-100 text-[#0066B3]'
                        : 'bg-amber-100 text-amber-800'
                    }`}
                  >
                    {p.is_current ? 'PROFIL AKTIF (CURRENT)' : 'PROFIL HISTORIS'}
                  </span>
                </div>
                <h1 className="text-xl md:text-2xl font-extrabold text-slate-900 mt-2">
                  {p.store_name || '-'}
                </h1>
                <p className="text-xs text-slate-500 mt-0.5">
                  Cabang{' '}
                  <span className="font-bold text-slate-700">
                    {p.branch_id} — {p.branch_full_name || '-'}
                  </span>{' '}
                  • Region{' '}
                  <span className="font-bold text-slate-700">
                    {p.hierarchy?.region || '-'}
                  </span>{' '}
                  • DC <span className="font-bold text-slate-700">{p.dc || '-'}</span>
                </p>
              </div>

              <div className="grid grid-cols-4 gap-2 bg-slate-50 border border-slate-200 rounded-xl p-3 text-center">
                <div>
                  <span className="block text-[10px] font-bold text-slate-400">SM</span>
                  <span className="text-xs font-extrabold text-slate-800">
                    {p.hierarchy?.sm}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] font-bold text-slate-400">RLM</span>
                  <span className="text-xs font-extrabold text-slate-800">
                    {p.hierarchy?.rlm}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] font-bold text-slate-400">LOCAM</span>
                  <span className="text-xs font-extrabold text-slate-800">
                    {p.hierarchy?.locam}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] font-bold text-slate-400">CABANG</span>
                  <span className="text-xs font-extrabold text-[#0066B3]">
                    {p.branch_id}
                  </span>
                </div>
              </div>
            </div>

            {(p.predecessor ||
              (data?.sibling_profiles && data.sibling_profiles.length > 1)) && (
              <div className="bg-amber-50/70 border border-amber-200 rounded-lg p-3 text-xs flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-amber-900">
                  <History className="w-4 h-4 shrink-0" />
                  <span>
                    <strong>Riwayat Relasi KDTK:</strong>{' '}
                    {p.predecessor ? (
                      <>
                        Predecessor toko ini adalah{' '}
                        <Link
                          to={`/store-analysis/overview/${encodeURIComponent(p.predecessor)}`}
                          className="font-mono font-bold underline text-[#0066B3]"
                        >
                          {p.predecessor}
                        </Link>
                        {data?.predecessor_info?.store_name
                          ? ` (${data.predecessor_info.store_name})`
                          : ''}
                        .
                      </>
                    ) : (
                      'Terdapat lebih dari satu KDTK terdaftar pada LOC ID ini.'
                    )}
                  </span>
                </div>

                {data?.sibling_profiles && data.sibling_profiles.length > 1 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-slate-600 font-semibold">KDTK di LOC ID ini:</span>
                    {data.sibling_profiles.map((sib) => (
                      <Link
                        key={sib.kdtk}
                        to={`/store-analysis/overview/${encodeURIComponent(sib.kdtk)}`}
                        className={`px-2 py-0.5 rounded font-mono font-bold ${
                          sib.kdtk === p.kdtk
                            ? 'bg-[#0066B3] text-white'
                            : 'bg-white border border-slate-300 text-slate-700 hover:bg-slate-100'
                        }`}
                      >
                        {sib.kdtk}
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* SECTION 2: Profil Bisnis, Klasifikasi & Target RAB */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
            <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
              <Store className="w-4 h-4 text-[#0066B3]" />
              <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                Profil Bisnis, Klasifikasi &amp; Target RAB
              </h2>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-4">
              <InfoItem label="Store Format" value={p.store_format} />
              <InfoItem label="Store Type" value={p.store_type} />
              <InfoItem label="Class" value={p.class} />
              <InfoItem label="Subclass" value={p.subclass} />
              <InfoItem label="Domain" value={p.domain} />
              <InfoItem label="Subdomain" value={p.subdomain} />
              <InfoItem label="Socioclass" value={p.socioclass} />
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-4 pt-1">
              <InfoItem label="Tanggal GO (Buka)" value={fmtDate(p.tglbuka)} />
              <InfoItem label="Tanggal PKM" value={fmtDate(p.tglpkm)} />
              <InfoItem label="Tanggal Tutup" value={fmtDate(p.tgltutup)} />
              <InfoItem label="Toko Baru" value={fmtDate(p.tokobaru)} />
              <InfoItem label="Toko Tutup" value={fmtDate(p.tokotutup)} />
              <InfoItem label="Mutasi In" value={fmtDate(p.mutasiin)} />
              <InfoItem label="Mutasi Out" value={fmtDate(p.mutasiout)} />
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 bg-blue-50/50 border border-blue-100 rounded-xl p-4">
              <InfoItem label="Jumlah Modis" value={fmtNum(p.modis)} />
              <InfoItem label="Jumlah Cooler" value={fmtNum(p.cooler)} />
              <InfoItem label="SPDRAB Total" value={`Rp ${fmtNum(p.spdrab)}`} />
              <InfoItem label="SPDRAB Dry" value={`Rp ${fmtNum(p.spdrab_dry)}`} />
              <InfoItem label="SPDRAB Coffee" value={`Rp ${fmtNum(p.spdrab_coffee)}`} />
              <InfoItem
                label="SPDRAB Non-Coffee"
                value={`Rp ${fmtNum(p.spdrab_noncoffee)}`}
              />
            </div>
          </div>

          {/* SECTION 2B: Kontrak Sewa & Investasi Aktif (fact_lease is_current=TRUE) */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-200 pb-3">
              <div className="flex items-center gap-2">
                <Building2 className="w-4 h-4 text-[#0066B3]" />
                <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                  Kontrak Sewa &amp; Investasi Aktif
                </h2>
                {data?.active_lease && (
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-indigo-100 text-indigo-800">
                    PERIODE {fmtMonth(data.active_lease.periode_sewa)}
                  </span>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {data?.active_lease?.expiry_status === 'EXPIRED' && (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-red-100 text-red-800">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    Lewat Jatuh Tempo ({Math.abs(data.active_lease.days_to_expiry ?? 0)} hari)
                  </span>
                )}
                {data?.active_lease?.expiry_status === 'EXPIRING_SOON' && (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-amber-100 text-amber-800">
                    <CalendarClock className="w-3.5 h-3.5" />
                    Jatuh Tempo dalam {data.active_lease.days_to_expiry} Hari
                  </span>
                )}
                {data?.active_lease?.expiry_status === 'ACTIVE' && (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Kontrak Aktif ({fmtNum(data.active_lease.days_to_expiry)} hari tersisa)
                  </span>
                )}
                {data?.lease_history && data.lease_history.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setShowLeaseHistory((prev) => !prev)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-300 bg-slate-50 hover:bg-slate-100 text-xs font-bold text-slate-700"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5 text-[#0066B3]" />
                    <span>Riwayat Sewa ({data.lease_history.length})</span>
                    {showLeaseHistory ? (
                      <ChevronUp className="w-3.5 h-3.5" />
                    ) : (
                      <ChevronDown className="w-3.5 h-3.5" />
                    )}
                  </button>
                )}
              </div>
            </div>

            {data?.active_lease ? (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-4">
                  <InfoItem label="Status Sewa" value={data.active_lease.status_sewa} />
                  <InfoItem label="Tipe Sewa" value={data.active_lease.type_sewa} />
                  <InfoItem label="Mulai Sewa" value={fmtDate(data.active_lease.mulai_sewa)} />
                  <InfoItem label="Akhir Sewa" value={fmtDate(data.active_lease.akhir_sewa)} />
                  <InfoItem
                    label="Durasi &amp; Tahun Opsi"
                    value={`${fmtNum(data.active_lease.durasi_sewa)} Thn${
                      data.active_lease.tahun_opsi
                        ? ` (+${fmtNum(data.active_lease.tahun_opsi)} Thn Opsi)`
                        : ''
                    }`}
                  />
                  <InfoItem
                    label="Est. Jatuh Tempo Opsi"
                    value={fmtDate(data.active_lease.estimasi_jatuh_tempo_opsi)}
                  />
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 bg-indigo-50/50 border border-indigo-100 rounded-xl p-4">
                  <InfoItem
                    label="Total Investasi (PPh/PPN)"
                    value={`Rp ${fmtNum(data.active_lease.total_investasi_pph_ppn)}`}
                  />
                  <InfoItem
                    label="Total Sewa"
                    value={`Rp ${fmtNum(data.active_lease.total_sewa)}`}
                  />
                  <InfoItem
                    label="Sewa / Tahun"
                    value={`Rp ${fmtNum(data.active_lease.sewa_per_tahun)}`}
                  />
                  <InfoItem
                    label="Nilai Sipil"
                    value={`Rp ${fmtNum(data.active_lease.nilai_sipil)}`}
                  />
                  <InfoItem
                    label="Target EBITDA Investasi"
                    value={`Rp ${fmtNum(data.active_lease.ebitda_investasi)}`}
                  />
                  <InfoItem
                    label="Payback &amp; Pajak"
                    value={`${fmtNum(data.active_lease.payback_investasi_tahun, 2)} Thn • ${
                      data.active_lease.status_pajak || '-'
                    }`}
                  />
                </div>

                {data.active_lease.avg_actual_ebitda_12m !== null &&
                  data.active_lease.avg_actual_ebitda_12m !== undefined && (
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 border border-slate-200 px-3.5 py-2 text-xs">
                      <span className="text-slate-600">
                        Rata-rata EBITDA Aktual (12 Bln Terakhir):{' '}
                        <strong className="text-slate-900">
                          Rp {fmtNum(data.active_lease.avg_actual_ebitda_12m)}
                        </strong>
                        {data.active_lease.grace_period_bulan
                          ? ` • Grace Period: ${fmtNum(data.active_lease.grace_period_bulan)} Bulan`
                          : ''}
                      </span>
                      {data.active_lease.ebitda_ach_pct !== null &&
                        data.active_lease.ebitda_ach_pct !== undefined && (
                          <span
                            className={`px-2 py-0.5 rounded font-bold ${
                              data.active_lease.ebitda_ach_pct >= 100
                                ? 'bg-emerald-100 text-emerald-800'
                                : 'bg-amber-100 text-amber-800'
                            }`}
                          >
                            Capaian EBITDA vs Investasi: {fmtNum(data.active_lease.ebitda_ach_pct, 1)}%
                          </span>
                        )}
                    </div>
                  )}
              </>
            ) : (
              <p className="text-xs text-slate-500 italic">
                Belum ada catatan kontrak sewa &amp; investasi aktif (is_current = TRUE) untuk toko ini.
              </p>
            )}

            {showLeaseHistory && data?.lease_history && data.lease_history.length > 0 && (
              <div className="overflow-x-auto pt-2 border-t border-slate-200">
                <table className="w-full text-xs border-collapse whitespace-nowrap">
                  <thead>
                    <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                      <th className="px-3 py-2 text-left font-bold">PERIODE SEWA</th>
                      <th className="px-3 py-2 text-center font-bold">STATUS</th>
                      <th className="px-3 py-2 text-left font-bold">TYPE</th>
                      <th className="px-3 py-2 text-left font-bold">MULAI - AKHIR</th>
                      <th className="px-3 py-2 text-right font-bold">DURASI</th>
                      <th className="px-3 py-2 text-right font-bold">SEWA / THN</th>
                      <th className="px-3 py-2 text-right font-bold">NILAI SIPIL</th>
                      <th className="px-3 py-2 text-right font-bold">TOTAL INVESTASI</th>
                      <th className="px-3 py-2 text-right font-bold">EBITDA INV</th>
                      <th className="px-3 py-2 text-right font-bold">PAYBACK (THN)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {data.lease_history.map((lh, idx) => (
                      <tr
                        key={`${lh.kdtk}-${lh.periode_sewa || idx}`}
                        className={lh.is_current ? 'bg-indigo-50/40 font-semibold' : 'hover:bg-slate-50'}
                      >
                        <td className="px-3 py-2 text-slate-800">
                          {fmtMonth(lh.periode_sewa)}{' '}
                          {lh.is_current && (
                            <span className="ml-1 px-1.5 py-0.5 rounded bg-indigo-600 text-white text-[10px]">
                              AKTIF
                            </span>
                          )}
                        </td>
                        <td className="px-3 py-2 text-center">{lh.status_sewa || '-'}</td>
                        <td className="px-3 py-2">{lh.type_sewa || '-'}</td>
                        <td className="px-3 py-2">
                          {fmtDate(lh.mulai_sewa)} – {fmtDate(lh.akhir_sewa)}
                        </td>
                        <td className="px-3 py-2 text-right">
                          {fmtNum(lh.durasi_sewa)} Thn
                        </td>
                        <td className="px-3 py-2 text-right font-mono">
                          {fmtNum(lh.sewa_per_tahun)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono">
                          {fmtNum(lh.nilai_sipil)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono font-bold text-slate-900">
                          {fmtNum(lh.total_investasi_pph_ppn)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono">
                          {fmtNum(lh.ebitda_investasi)}
                        </td>
                        <td className="px-3 py-2 text-right font-mono">
                          {fmtNum(lh.payback_investasi_tahun, 2)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* SECTION 3: Lokasi Administratif, Koordinat & Dimensi Fisik */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 pb-3">
                <div className="flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-[#0066B3]" />
                  <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                    Lokasi &amp; Koordinat
                  </h2>
                </div>
                {googleMapsUrl && (
                  <a
                    href={googleMapsUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg bg-[#0066B3] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#005291]"
                  >
                    <span>Google Maps</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>

              <div className="grid grid-cols-2 gap-4">
                <InfoItem label="Provinsi" value={p.province} />
                <InfoItem label="Kabupaten / Kota" value={p.regency} />
                <InfoItem label="Kecamatan" value={p.district} />
                <InfoItem label="Kelurahan / Desa" value={p.village} />
                <InfoItem
                  label="Latitude (PostGIS)"
                  value={hasCoords ? String(p.latitude) : 'Belum tersedia'}
                />
                <InfoItem
                  label="Longitude (PostGIS)"
                  value={hasCoords ? String(p.longitude) : 'Belum tersedia'}
                />
              </div>

              <div className="pt-2 border-t border-slate-100 grid grid-cols-2 gap-4">
                <InfoItem label="Bentuk Bangunan" value={p.bentuk_bangunan} />
                <InfoItem label="Area Digunakan" value={p.area_digunakan} />
                <InfoItem label="Jumlah Lantai" value={p.jumlah_lantai} />
                <InfoItem
                  label="Daya Listrik"
                  value={p.daya_listrik_watt ? `${fmtNum(p.daya_listrik_watt)} Watt` : '-'}
                />
              </div>
            </div>

            <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4">
              <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
                <Ruler className="w-4 h-4 text-[#0066B3]" />
                <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                  Dimensi Fisik Tanah, Bangunan &amp; Area Operasional
                </h2>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-xs border-collapse">
                  <thead>
                    <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                      <th className="px-3.5 py-2 text-left font-bold">OBJEK FISIK</th>
                      <th className="px-3.5 py-2 text-right font-bold">LEBAR (m)</th>
                      <th className="px-3.5 py-2 text-right font-bold">PANJANG (m)</th>
                      <th className="px-3.5 py-2 text-right font-bold">LUAS (m²)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-slate-800">Tanah</td>
                      <td className="px-3.5 py-2.5 text-right">{fmtNum(p.lebar_tanah_m, 2)}</td>
                      <td className="px-3.5 py-2.5 text-right">{fmtNum(p.panjang_tanah_m, 2)}</td>
                      <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
                        {fmtNum(p.luas_tanah_m2, 2)}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-slate-800">Bangunan</td>
                      <td className="px-3.5 py-2.5 text-right">{fmtNum(p.lebar_bangunan_m, 2)}</td>
                      <td className="px-3.5 py-2.5 text-right">{fmtNum(p.panjang_bangunan_m, 2)}</td>
                      <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
                        {fmtNum(p.luas_bangunan_m2, 2)}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-slate-800">Sales Area</td>
                      <td className="px-3.5 py-2.5 text-right">{fmtNum(p.lebar_sales_area_m, 2)}</td>
                      <td className="px-3.5 py-2.5 text-right">{fmtNum(p.panjang_sales_area_m, 2)}</td>
                      <td className="px-3.5 py-2.5 text-right font-bold text-[#0066B3]">
                        {fmtNum(p.luas_sales_area_m2, 2)}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-slate-800">Gudang</td>
                      <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
                      <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
                      <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
                        {fmtNum(p.luas_gudang_m2, 2)}
                      </td>
                    </tr>
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-slate-800">Area Parkir</td>
                      <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
                      <td className="px-3.5 py-2.5 text-right text-slate-400">-</td>
                      <td className="px-3.5 py-2.5 text-right font-bold text-slate-900">
                        {fmtNum(p.luas_parkir_m2, 2)}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* SECTION 4: Trend Performa SPD (12 Bulan Terakhir) */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div className="flex items-center gap-2">
                <LineChartIcon className="w-4 h-4 text-[#0066B3]" />
                <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                  Trend Performa SPD (12 Bulan Terakhir)
                </h2>
              </div>
              <span className="text-xs text-slate-500">
                {data?.spd_history?.length || 0} Periode Tercatat
              </span>
            </div>

            {data?.spd_history && data.spd_history.length > 0 ? (
              <>
                <div className="h-64 w-full">
                  <Line
                    data={spdChartData}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: {
                        legend: { position: 'top' },
                      },
                      scales: {
                        y: { beginAtZero: true },
                      },
                    }}
                  />
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs border-collapse whitespace-nowrap">
                    <thead>
                      <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                        <th className="px-3 py-2 text-left font-bold">PERIODE</th>
                        <th className="px-3 py-2 text-right font-bold">SPD</th>
                        <th className="px-3 py-2 text-right font-bold">SPDRAB</th>
                        <th className="px-3 py-2 text-center font-bold">STATUS</th>
                        <th className="px-3 py-2 text-right font-bold">SPD DRY</th>
                        <th className="px-3 py-2 text-right font-bold">SPD COFFEE</th>
                        <th className="px-3 py-2 text-right font-bold">SPD NON-COFFEE</th>
                        <th className="px-3 py-2 text-right font-bold">STD</th>
                        <th className="px-3 py-2 text-right font-bold">APC</th>
                        <th className="px-3 py-2 text-right font-bold">GM</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {data.spd_history.map((s) => (
                        <tr key={s.periode} className="hover:bg-slate-50">
                          <td className="px-3 py-2 font-bold text-slate-800">
                            {fmtMonth(s.periode)}
                          </td>
                          <td className="px-3 py-2 text-right font-bold text-[#0066B3]">
                            {fmtNum(s.spd)}
                          </td>
                          <td className="px-3 py-2 text-right text-slate-600">
                            {fmtNum(s.spdrab)}
                          </td>
                          <td className="px-3 py-2 text-center">
                            {s.status ? (
                              <span
                                className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                  s.status === 'OVER'
                                    ? 'bg-emerald-100 text-emerald-800'
                                    : 'bg-red-100 text-red-700'
                                }`}
                              >
                                {s.status} ({s.ach_pct}%)
                              </span>
                            ) : (
                              '-'
                            )}
                          </td>
                          <td className="px-3 py-2 text-right">{fmtNum(s.spd_dry)}</td>
                          <td className="px-3 py-2 text-right">{fmtNum(s.spd_coffee)}</td>
                          <td className="px-3 py-2 text-right">{fmtNum(s.spd_noncoffee)}</td>
                          <td className="px-3 py-2 text-right">{fmtNum(s.std, 1)}</td>
                          <td className="px-3 py-2 text-right">{fmtNum(s.apc)}</td>
                          <td className="px-3 py-2 text-right">{fmtNum(s.gm, 2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-400 py-4 text-center">
                Belum ada riwayat data SPD bulanan untuk toko ini.
              </p>
            )}
          </div>

          {/* SECTION 5: Trend Performa P&L (12 Bulan Terakhir) + Dropdown Selector Chart */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
              <div className="flex items-center gap-2">
                <TrendingUp className="w-4 h-4 text-[#0066B3]" />
                <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wide">
                  Trend Performa P&amp;L (12 Bulan Terakhir)
                </h2>
              </div>

              <div className="flex items-center gap-3">
                <div className="flex items-center gap-2">
                  <label
                    htmlFor="pnl-metric-selector"
                    className="text-[11px] font-semibold uppercase tracking-wider text-slate-500"
                  >
                    Metrik Grafik:
                  </label>
                  <select
                    id="pnl-metric-selector"
                    value={selectedPnlMetric}
                    onChange={(e) => setSelectedPnlMetric(e.target.value as PnlMetricKey)}
                    className="h-8 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-bold text-slate-800 focus:border-[#0066B3] focus:outline-none cursor-pointer"
                  >
                    <option value="pnl">PNL (Net P&amp;L)</option>
                    <option value="ebit">EBIT</option>
                    <option value="ebitda">EBITDA</option>
                  </select>
                </div>

                <span className="text-xs text-slate-500 hidden sm:inline">
                  {data?.pnl_history?.length || 0} Periode Tercatat
                </span>
              </div>
            </div>

            {data?.pnl_history && data.pnl_history.length > 0 ? (
              <>
                <div className="h-64 w-full">
                  <Bar
                    data={pnlChartData}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: {
                        legend: { position: 'top' },
                      },
                    }}
                  />
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs border-collapse whitespace-nowrap">
                    <thead>
                      <tr className="bg-slate-100 text-slate-700 border-b border-slate-300">
                        <th className="px-3.5 py-2 text-left font-bold">PERIODE</th>
                        <th className="px-3.5 py-2 text-right font-bold">NET P&amp;L</th>
                        <th className="px-3.5 py-2 text-right font-bold">EBIT</th>
                        <th className="px-3.5 py-2 text-right font-bold">EBITDA</th>
                        <th className="px-3.5 py-2 text-center font-bold">STATUS P&amp;L</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {data.pnl_history.map((item) => {
                        const isProfit = (item.pnl ?? 0) >= 0;
                        return (
                          <tr key={item.periode} className="hover:bg-slate-50">
                            <td className="px-3.5 py-2 font-bold text-slate-800">
                              {fmtMonth(item.periode)}
                            </td>
                            <td
                              className={`px-3.5 py-2 text-right font-bold ${
                                isProfit ? 'text-emerald-700' : 'text-red-600'
                              }`}
                            >
                              {fmtNum(item.pnl)}
                            </td>
                            <td className="px-3.5 py-2 text-right">{fmtNum(item.ebit)}</td>
                            <td className="px-3.5 py-2 text-right">{fmtNum(item.ebitda)}</td>
                            <td className="px-3.5 py-2 text-center">
                              <span
                                className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                  isProfit
                                    ? 'bg-emerald-100 text-emerald-800'
                                    : 'bg-red-100 text-red-700'
                                }`}
                              >
                                {isProfit ? 'PROFIT' : 'LOSS'}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-400 py-4 text-center">
                Belum ada riwayat data P&amp;L untuk toko ini.
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
};

export default StoreDetailPage;