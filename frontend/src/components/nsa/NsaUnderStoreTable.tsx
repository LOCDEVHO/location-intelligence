import React from 'react';

export interface UnderStoreRow {
  id: number;
  tgl_publish: string;
  periode_evaluasi: string;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string;
  spdrab: number;
  spd: number;
  perf_pct: number;
  range_bucket: string;
  kategori_under: string;
  penjelasan_action_plan: string;
}

interface Props {
  rows: UnderStoreRow[];
  categoryOptions: string[];
  onChangeCategory: (row: UnderStoreRow, nextCat: string) => void;
  onChangePlan: (row: UnderStoreRow, nextPlan: string) => void;
}

const fmtCurrency = (v: number) =>
  new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(v || 0);

/**
 * Lebar kolom sticky (tanpa celah transparan saat horizontal scroll):
 * 1. Tgl Publish      : 125px -> left-[0px]
 * 2. Periode Evaluasi : 140px -> left-[125px]
 * 3. Cabang           : 85px  -> left-[265px]
 * 4. KDTK             : 85px  -> left-[350px]
 * 5. Nama Toko        : 220px -> left-[435px]
 */
export const NsaUnderStoreTable: React.FC<Props> = ({
  rows,
  categoryOptions,
  onChangeCategory,
  onChangePlan,
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      <div className="max-h-[540px] overflow-auto relative">
        <table className="w-full min-w-[1440px] text-xs border-separate border-spacing-0">
          <thead>
            <tr className="text-white text-[10px] font-bold uppercase tracking-wider">
              <th className="sticky top-0 left-[0px] z-40 w-[125px] min-w-[125px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Tgl Publish
              </th>
              <th className="sticky top-0 left-[125px] z-40 w-[140px] min-w-[140px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Periode Evaluasi
              </th>
              <th className="sticky top-0 left-[265px] z-40 w-[85px] min-w-[85px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Cabang
              </th>
              <th className="sticky top-0 left-[350px] z-40 w-[85px] min-w-[85px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                KDTK
              </th>
              <th className="sticky top-0 left-[435px] z-40 w-[220px] min-w-[220px] bg-slate-900 border-b border-r-2 border-slate-600 px-3 py-3 text-left whitespace-nowrap shadow-[4px_0_8px_-2px_rgba(0,0,0,0.28)]">
                Nama Toko
              </th>

              <th className="sticky top-0 z-30 w-[110px] min-w-[110px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Tgl GO
              </th>
              <th className="sticky top-0 z-30 w-[115px] min-w-[115px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-right whitespace-nowrap">
                SPDRAB
              </th>
              <th className="sticky top-0 z-30 w-[115px] min-w-[115px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-right whitespace-nowrap">
                SPD
              </th>
              <th className="sticky top-0 z-30 w-[85px] min-w-[85px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-right whitespace-nowrap">
                %Perf
              </th>
              <th className="sticky top-0 z-30 w-[75px] min-w-[75px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-center whitespace-nowrap">
                Range
              </th>
              <th className="sticky top-0 z-30 w-[200px] min-w-[200px] bg-slate-900 border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Kategori Under
              </th>
              <th className="sticky top-0 z-30 min-w-[280px] bg-slate-900 border-b border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Penjelasan dan Action Plan
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={12} className="px-4 py-10 text-center text-slate-400 bg-white">
                  Tidak ada toko under pada sesi ini.
                </td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={r.id} className="group align-top">
                  <td className="sticky left-[0px] z-20 w-[125px] min-w-[125px] bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 font-mono text-slate-700 whitespace-nowrap">
                    {r.tgl_publish}
                  </td>
                  <td className="sticky left-[125px] z-20 w-[140px] min-w-[140px] bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 font-mono text-slate-800 whitespace-nowrap">
                    {r.periode_evaluasi}
                  </td>
                  <td className="sticky left-[265px] z-20 w-[85px] min-w-[85px] bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 font-semibold text-slate-800 whitespace-nowrap">
                    {r.cabang}
                  </td>
                  <td className="sticky left-[350px] z-20 w-[85px] min-w-[85px] bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 font-mono text-slate-800 whitespace-nowrap">
                    {r.kdtk}
                  </td>
                  <td className="sticky left-[435px] z-20 w-[220px] min-w-[220px] bg-white group-hover:bg-slate-50 border-b border-r-2 border-slate-300 px-3 py-2.5 font-medium text-slate-900 shadow-[4px_0_8px_-2px_rgba(15,23,42,0.08)]">
                    {r.nama_toko}
                  </td>

                  <td className="bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 font-mono text-slate-700 whitespace-nowrap">
                    {r.tgl_go}
                  </td>
                  <td className="bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 text-right font-mono text-slate-700 whitespace-nowrap">
                    {fmtCurrency(r.spdrab)}
                  </td>
                  <td className="bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 text-right font-mono text-slate-800 whitespace-nowrap">
                    {fmtCurrency(r.spd)}
                  </td>
                  <td className="bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 text-right font-mono font-semibold text-slate-800 whitespace-nowrap">
                    {r.perf_pct.toFixed(2)}%
                  </td>
                  <td className="bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2.5 text-center font-bold text-slate-800 whitespace-nowrap">
                    {r.range_bucket}
                  </td>
                  <td className="bg-white group-hover:bg-slate-50 border-b border-r border-slate-200 px-3 py-2">
                    <select
                      value={r.kategori_under}
                      onChange={(e) => onChangeCategory(r, e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="">-- Pilih Kategori --</option>
                      {categoryOptions.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="bg-white group-hover:bg-slate-50 border-b border-slate-200 px-3 py-2">
                    <textarea
                      rows={2}
                      value={r.penjelasan_action_plan}
                      onChange={(e) => onChangePlan(r, e.target.value)}
                      placeholder="Tulis penjelasan penyebab under & action plan..."
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs resize-y"
                    />
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
