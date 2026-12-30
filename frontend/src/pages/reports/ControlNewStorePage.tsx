import React, { useCallback, useEffect, useState } from 'react';
import apiClient from '../../api/client';
import {
  type EvalPeriodOption,
  NsaSetupPublishCard,
} from '../../components/nsa/NsaSetupPublishCard';
import {
  NsaArchiveAndRecapSection,
  type NsaSessionRow,
} from '../../components/nsa/NsaArchiveAndRecapSection';

interface SetupOptionsResponse {
  bulan_go_options: string[];
  periode_spd_monthly_options: string[];
  periode_spd_weekly_options: string[];
  periode_pnl_options: string[];
  periode_evaluasi_options?: EvalPeriodOption[];
}

export const ControlNewStorePage: React.FC = () => {
  const [setupOpts, setSetupOpts] = useState<SetupOptionsResponse>({
    bulan_go_options: [],
    periode_spd_monthly_options: [],
    periode_spd_weekly_options: [],
    periode_pnl_options: [],
    periode_evaluasi_options: [],
  });
  const [sessions, setSessions] = useState<NsaSessionRow[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setErrorMsg(null);
    try {
      const [optRes, sessRes] = await Promise.all([
        apiClient.get<SetupOptionsResponse>('/reports/nsa/setup-options/'),
        apiClient.get<{ results: NsaSessionRow[] }>('/reports/nsa/sessions/'),
      ]);
      setSetupOpts(optRes.data);
      setSessions(sessRes.data.results || []);
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal memuat data Control New Store Achievement.');
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleDownloadCsv = async (session: NsaSessionRow) => {
    try {
      const res = await apiClient.get(`/reports/nsa/sessions/${session.id}/export-csv/`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(
        new Blob([res.data], { type: 'text/csv;charset=utf-8;' })
      );
      const a = document.createElement('a');
      a.href = url;
      a.download = `NSA_Session_${session.id}_${session.periode_evaluasi || session.periode_spd_monthly}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(url), 1000);
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal mengunduh CSV.');
    }
  };

  const handleDeleteSession = async (session: NsaSessionRow) => {
    if (!window.confirm(`Hapus sesi publish #${session.id}?`)) return;
    try {
      await apiClient.delete(`/reports/nsa/sessions/${session.id}/`);
      await loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal menghapus sesi.');
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4">
        <h1 className="text-lg font-extrabold text-slate-900">
          Control New Store Achievement
        </h1>
        <p className="text-xs text-slate-500">
          Setup periode evaluasi (bulanan/mingguan) dan pantau arsip publish serta progress cabang.
        </p>
      </div>

      {errorMsg && (
        <div className="px-4 py-3 rounded-xl border border-red-200 bg-red-50 text-red-800 text-xs font-medium">
          {errorMsg}
        </div>
      )}

      <NsaSetupPublishCard
        bulanGoOptions={setupOpts.bulan_go_options || []}
        spdMonthlyOptions={setupOpts.periode_spd_monthly_options || []}
        spdWeeklyOptions={setupOpts.periode_spd_weekly_options || []}
        pnlOptions={setupOpts.periode_pnl_options || []}
        evaluationOptions={setupOpts.periode_evaluasi_options || []}
        onPublished={() => void loadAll()}
      />

      <NsaArchiveAndRecapSection
        sessions={sessions}
        onDownloadCsv={handleDownloadCsv}
        onDeleteSession={handleDeleteSession}
      />
    </div>
  );
};
