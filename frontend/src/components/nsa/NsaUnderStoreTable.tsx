import React from 'react';

export interface UnderStoreRow {
  id: number;
  tgl_publish: string;
  periode_evaluasi: string;
  cabang: string;
  kdtk: string;
  nama_toko: string;
  tgl_go: string;
  usia_toko: number | null;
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

export const NsaUnderStoreTable: React.FC<Props> = ({
  rows,
  categoryOptions,
  onChangeCategory,
  onChangePlan,
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      <div className="max-h-[540px] overflow-auto">
        <table className="w-full min-w-[1440px] text-xs border-collapse">
          <thead className="sticky top-0 z-20 bg-slate-900 text-white text-[10px] font-bold uppercase tracking-wider">
            <tr>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Tgl Publish
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Periode Evaluasi
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Cabang
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                KDTK
              </th>
              <th className="min-w-[210px] border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Nama Toko
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Tgl GO
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-center whitespace-nowrap">
                Usia Toko
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-right whitespace-nowrap">
                SPDRAB
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-right whitespace-nowrap">
                SPD
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-right whitespace-nowrap">
                %Perf
              </th>
              <th className="border-b border-r border-slate-700 px-3 py-3 text-center whitespace-nowrap">
                Range
              </th>
              <th className="min-w-[200px] border-b border-r border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Kategori Under
              </th>
              <th className="min-w-[280px] border-b border-slate-700 px-3 py-3 text-left whitespace-nowrap">
                Penjelasan dan Action Plan
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {rows.length === 0 ? (
              <tr>
                <td colSpan={13} className="px-4 py-10 text-center text-slate-400">
                  Tidak ada toko under pada sesi ini.
                </td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50 align-top">
                  <td className="border-r border-slate-200 px-3 py-2.5 font-mono text-slate-700 whitespace-nowrap">
                    {r.tgl_publish}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 font-mono text-slate-800 whitespace-nowrap">
                    {r.periode_evaluasi}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 font-semibold text-slate-800 whitespace-nowrap">
                    {r.cabang}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 font-mono text-slate-800 whitespace-nowrap">
                    {r.kdtk}
                  </td>
                  <td className="min-w-[210px] border-r border-slate-200 px-3 py-2.5 font-medium text-slate-900">
                    {r.nama_toko}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 font-mono text-slate-700 whitespace-nowrap">
                    {r.tgl_go || '-'}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 text-center font-mono font-semibold text-slate-800 whitespace-nowrap">
                    {r.usia_toko !== null && r.usia_toko !== undefined ? r.usia_toko : '-'}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 text-right font-mono text-slate-700 whitespace-nowrap">
                    {fmtCurrency(r.spdrab)}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 text-right font-mono text-slate-800 whitespace-nowrap">
                    {fmtCurrency(r.spd)}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 text-right font-mono font-semibold text-slate-800 whitespace-nowrap">
                    {r.perf_pct.toFixed(2)}%
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2.5 text-center font-bold text-slate-800 whitespace-nowrap">
                    {r.range_bucket}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-2">
                    <select
                      value={r.kategori_under || ''}
                      onChange={(e) => onChangeCategory(r, e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="">-- Pilih Kategori --</option>
                      {categoryOptions.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-3 py-2">
                    <textarea
                      rows={2}
                      value={r.penjelasan_action_plan || ''}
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
