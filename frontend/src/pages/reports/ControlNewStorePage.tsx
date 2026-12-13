import React, { useCallback, useEffect, useState } from 'react';
import apiClient from '../../api/client';
import {
  type EvalPeriodOption,
  NsaSetupPublishCard,
} from '../../components/nsa/NsaSetupPublishCard';
import {
  type CategoryRecapItem,
  NsaArchiveAndRecapSection,
  type NsaSessionRow,
} from '../../components/nsa/NsaArchiveAndRecapSection';
import {
  NsaUnderCategoryMasterCard,
  type UnderCategoryItem,
} from '../../components/nsa/NsaUnderCategoryMasterCard';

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
  const [selectedRecapSessionId, setSelectedRecapSessionId] = useState<number | null>(null);
  const [recapItems, setRecapItems] = useState<CategoryRecapItem[]>([]);
  const [recapLoading, setRecapLoading] = useState(false);
  const [categories, setCategories] = useState<UnderCategoryItem[]>([]);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchCategoryRecap = useCallback(async (sessionId: number) => {
    setRecapLoading(true);
    try {
      const recapRes = await apiClient.get<{
        recap: Array<{ category_name: string; store_count: number; percentage: number }>;
      }>(`/reports/nsa/sessions/${sessionId}/category-recap/`);
      setRecapItems(
        (recapRes.data.recap || []).map((r) => ({
          category_name: r.category_name,
          store_count: r.store_count,
          pct_share: r.percentage,
        }))
      );
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal memuat rekap kategori under.');
    } finally {
      setRecapLoading(false);
    }
  }, []);

  const loadAll = useCallback(
    async (preferLatestSession = false) => {
      setErrorMsg(null);
      try {
        const [optRes, sessRes, catRes] = await Promise.all([
          apiClient.get<SetupOptionsResponse>('/reports/nsa/setup-options/'),
          apiClient.get<{ results: NsaSessionRow[] }>('/reports/nsa/sessions/'),
          apiClient.get<{ results: UnderCategoryItem[] }>('/reports/nsa/categories/', {
            params: { include_inactive: '1' },
          }),
        ]);
        setSetupOpts(optRes.data);
        const sessList = sessRes.data.results || [];
        setSessions(sessList);
        setCategories(catRes.data.results || []);

        if (sessList.length > 0) {
          setSelectedRecapSessionId((prevId) => {
            const targetId =
              !preferLatestSession && prevId && sessList.some((s) => s.id === prevId)
                ? prevId
                : sessList[0].id;
            void fetchCategoryRecap(targetId);
            return targetId;
          });
        } else {
          setSelectedRecapSessionId(null);
          setRecapItems([]);
        }
      } catch (err: any) {
        setErrorMsg(err?.response?.data?.detail || 'Gagal memuat data Control New Store Achievement.');
      }
    },
    [fetchCategoryRecap]
  );

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleSelectRecapSession = (sessionId: number) => {
    setSelectedRecapSessionId(sessionId);
    void fetchCategoryRecap(sessionId);
  };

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

  const handleCreateCategory = async (name: string) => {
    try {
      await apiClient.post('/reports/nsa/categories/', { name, is_active: true });
      await loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal menambahkan kategori.');
    }
  };

  const handleUpdateCategory = async (
    cat: UnderCategoryItem,
    payload: { name?: string; is_active?: boolean }
  ) => {
    try {
      await apiClient.patch(`/reports/nsa/categories/${cat.id}/`, payload);
      await loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal memperbarui kategori.');
    }
  };

  const handleDeleteCategory = async (cat: UnderCategoryItem) => {
    if (!window.confirm(`Hapus kategori "${cat.name}"?`)) return;
    try {
      await apiClient.delete(`/reports/nsa/categories/${cat.id}/`);
      await loadAll();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Gagal menghapus kategori.');
    }
  };

  return (
    <div className="space-y-5">
      <div className="bg-white rounded-xl border border-slate-200 px-5 py-4">
        <h1 className="text-lg font-extrabold text-slate-900">
          Control New Store Achievement
        </h1>
        <p className="text-xs text-slate-500">
          Setup periode evaluasi (bulanan/mingguan), pantau progress cabang, rekap kategori under, dan kelola master kategori.
        </p>
      </div>

      {errorMsg && (
        <div className="px-4 py-3 rounded-xl border border-red-200 bg-red-50 text-red-800 text-xs font-medium">
          {errorMsg}
        </div>
      )}

      {/* Setup & Publish Periode Evaluasi */}
      <NsaSetupPublishCard
        bulanGoOptions={setupOpts.bulan_go_options || []}
        spdMonthlyOptions={setupOpts.periode_spd_monthly_options || []}
        spdWeeklyOptions={setupOpts.periode_spd_weekly_options || []}
        pnlOptions={setupOpts.periode_pnl_options || []}
        evaluationOptions={setupOpts.periode_evaluasi_options || []}
        onPublished={() => void loadAll(true)}
      />

      {/* Archive Publish & Progress Cabang + Rekap Category Under */}
      <NsaArchiveAndRecapSection
        sessions={sessions}
        selectedRecapSessionId={selectedRecapSessionId}
        onSelectRecapSession={handleSelectRecapSession}
        recapItems={recapItems}
        recapLoading={recapLoading}
        onDownloadCsv={handleDownloadCsv}
        onDeleteSession={handleDeleteSession}
      />

      {/* Master Kategori Penyebab Under */}
      <NsaUnderCategoryMasterCard
        categories={categories}
        onCreate={handleCreateCategory}
        onUpdate={handleUpdateCategory}
        onDelete={handleDeleteCategory}
      />
    </div>
  );
};
