import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import apiClient from '../../api/client';

interface BranchArchive {
  id: number;
  cabang: string;
  status: string;
  released_at: string | null;
}

interface SessionArchive {
  id: number;
  publish_date: string;
  region: string;
  periode_spd_monthly: string;
  periode_pnl: string;
  branches: BranchArchive[];
}

export const WarRoomReportsPage: React.FC = () => {
  const [sessions, setSessions] = useState<SessionArchive[]>([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);

  useEffect(() => {
    const loadSessions = async () => {
      try {
        const { data } = await apiClient.get('/war-room/sessions/');
        setSessions(data.results || []);
      } finally {
        setLoading(false);
      }
    };
    loadSessions();
  }, []);

  const handleDownload = async (branchId: number, type: 'pdf' | 'xlsx', label: string) => {
    const key = `${branchId}-${type}`;
    setDownloadingId(key);
    try {
      const { data } = await apiClient.get(`/war-room/branches/${branchId}/export/${type}/`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${label}.${type}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex items-start gap-3">
        <div className="p-2.5 rounded-xl bg-brand-blue/10 text-brand-blue shrink-0">
          <FileText className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">
            War Room Reports
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Arsip laporan mingguan War Room per Region. Unduh dokumen PDF (A4 Landscape) atau raw data XLSX per cabang.
          </p>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs">
        <div className="overflow-x-auto border border-slate-200 rounded-lg">
          <table className="w-full text-xs border-collapse">
            <thead className="bg-slate-50">
              <tr className="text-left text-slate-600 border-b border-slate-200">
                <th className="px-3 py-2 font-bold">TANGGAL WAR ROOM</th>
                <th className="px-3 py-2 font-bold">REGION</th>
                <th className="px-3 py-2 font-bold">PERIODE SPD</th>
                <th className="px-3 py-2 font-bold">PERIODE PNL</th>
                <th className="px-3 py-2 font-bold">CABANG &amp; UNDUHAN</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-3 py-6 text-center text-slate-400">
                    Memuat arsip laporan War Room...
                  </td>
                </tr>
              ) : sessions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-6 text-center text-slate-400">
                    Belum ada arsip laporan War Room.
                  </td>
                </tr>
              ) : (
                sessions.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50 align-top">
                    <td className="px-3 py-3 font-bold">{s.publish_date}</td>
                    <td className="px-3 py-3">
                      <span className="px-2 py-0.5 rounded-full bg-blue-50 text-brand-blue font-bold text-[10px]">
                        {s.region}
                      </span>
                    </td>
                    <td className="px-3 py-3 text-slate-600">{s.periode_spd_monthly}</td>
                    <td className="px-3 py-3 text-slate-600">{s.periode_pnl}</td>
                    <td className="px-3 py-3 space-y-2">
                      {s.branches.map((b) => {
                        const baseLabel = `WarRoom_${s.region}_${b.cabang}_${s.publish_date}`;
                        return (
                          <div
                            key={b.id}
                            className="flex flex-wrap items-center justify-between gap-2 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2"
                          >
                            <div className="font-bold text-slate-800">
                              {b.cabang}{' '}
                              <span className="ml-1.5 text-[10px] font-semibold text-slate-500">
                                ({b.status})
                              </span>
                            </div>
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() => handleDownload(b.id, 'pdf', baseLabel)}
                                disabled={downloadingId === `${b.id}-pdf`}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-red-600 text-white text-[11px] font-bold hover:bg-red-700 disabled:opacity-50 cursor-pointer"
                              >
                                <Download className="w-3 h-3" />
                                PDF
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDownload(b.id, 'xlsx', baseLabel)}
                                disabled={downloadingId === `${b.id}-xlsx`}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-emerald-600 text-white text-[11px] font-bold hover:bg-emerald-700 disabled:opacity-50 cursor-pointer"
                              >
                                <FileSpreadsheet className="w-3 h-3" />
                                XLSX
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
