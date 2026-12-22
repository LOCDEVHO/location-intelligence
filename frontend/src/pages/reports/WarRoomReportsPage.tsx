import React, { useEffect, useMemo, useState } from 'react';
import { Download, Eye, FileSpreadsheet, FileText } from 'lucide-react';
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
  const [busyKey, setBusyKey] = useState<string | null>(null);
  const [regionFilter, setRegionFilter] = useState<string>('');
  const [monthFilter, setMonthFilter] = useState<string>('');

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

  const regionOptions = useMemo(
    () => Array.from(new Set(sessions.map((s) => s.region))).sort(),
    [sessions]
  );

  const monthOptions = useMemo(
    () =>
      Array.from(new Set(sessions.map((s) => s.publish_date.slice(0, 7))))
        .sort()
        .reverse(),
    [sessions]
  );

  const filteredSessions = useMemo(() => {
    return sessions.filter((s) => {
      if (regionFilter && s.region !== regionFilter) return false;
      if (monthFilter && !s.publish_date.startsWith(monthFilter)) return false;
      return true;
    });
  }, [sessions, regionFilter, monthFilter]);

  const handlePreviewPdf = async (branchId: number) => {
    const key = `${branchId}-preview`;
    setBusyKey(key);
    try {
      const { data } = await apiClient.get(`/war-room/branches/${branchId}/export/pdf/`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([data], { type: 'application/pdf' }));
      window.open(url, '_blank', 'noopener,noreferrer');
      setTimeout(() => window.URL.revokeObjectURL(url), 60000);
    } finally {
      setBusyKey(null);
    }
  };

  const handleDownload = async (branchId: number, type: 'pdf' | 'xlsx', label: string) => {
    const key = `${branchId}-${type}`;
    setBusyKey(key);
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
      setBusyKey(null);
    }
  };

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs flex items-start gap-3">
        <div className="p-2.5 rounded-xl bg-brand-blue/10 text-brand-blue shrink-0">
          <FileText className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-lg md:text-xl font-extrabold text-slate-900 tracking-tight">
            War Room Reports
          </h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Histori laporan mingguan War Room per Region. Preview atau unduh dokumen PDF (A4 Landscape) dan raw data XLSX per cabang.
          </p>
        </div>
      </div>

      {/* Tabel Histori Report War Room */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-bold text-slate-800">Histori Report War Room</h2>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              value={regionFilter}
              onChange={(e) => setRegionFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 focus:border-brand-blue focus:outline-hidden"
            >
              <option value="">Semua Region</option>
              {regionOptions.map((reg) => (
                <option key={reg} value={reg}>
                  {reg}
                </option>
              ))}
            </select>
            <select
              value={monthFilter}
              onChange={(e) => setMonthFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-medium text-slate-700 focus:border-brand-blue focus:outline-hidden"
            >
              <option value="">Semua Bulan</option>
              {monthOptions.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>
        </div>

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
                    Memuat histori laporan War Room...
                  </td>
                </tr>
              ) : filteredSessions.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-3 py-6 text-center text-slate-400">
                    Belum ada arsip laporan War Room yang sesuai filter.
                  </td>
                </tr>
              ) : (
                filteredSessions.map((s) => (
                  <tr key={s.id} className="hover:bg-slate-50 align-top">
                    <td className="px-3 py-3 font-bold text-slate-900">{s.publish_date}</td>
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
                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => handlePreviewPdf(b.id)}
                                disabled={busyKey === `${b.id}-preview`}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-slate-300 bg-white text-slate-700 text-[11px] font-bold hover:bg-slate-100 disabled:opacity-50 cursor-pointer"
                              >
                                <Eye className="w-3 h-3" />
                                Preview
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDownload(b.id, 'pdf', baseLabel)}
                                disabled={busyKey === `${b.id}-pdf`}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-red-600 text-white text-[11px] font-bold hover:bg-red-700 disabled:opacity-50 cursor-pointer"
                              >
                                <Download className="w-3 h-3" />
                                PDF
                              </button>
                              <button
                                type="button"
                                onClick={() => handleDownload(b.id, 'xlsx', baseLabel)}
                                disabled={busyKey === `${b.id}-xlsx`}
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
