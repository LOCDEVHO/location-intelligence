import React from 'react';
import { Navigate, useNavigate, useParams } from 'react-router-dom';
import { Database, FileSpreadsheet, Pencil, ShieldAlert, Upload } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { EditMasterTokoTab } from './admin/EditMasterTokoTab';
import { ResumePerformanceTab } from './admin/ResumePerformanceTab';
import { UploadPnlCsvTab } from './admin/UploadPnlCsvTab';
import { UploadSpdCsvTab } from './admin/UploadSpdCsvTab';

type AdminTabKey = 'resume' | 'store' | 'spd' | 'pnl';

const TABS: { key: AdminTabKey; label: string; subLabel: string; icon: React.ReactNode }[] = [
  {
    key: 'resume',
    label: '1. Resume Performance',
    subLabel: 'SQLite (default)',
    icon: <FileSpreadsheet className="w-4 h-4" />,
  },
  {
    key: 'store',
    label: '2. Edit Master Toko',
    subLabel: 'Lokasi, Profil, SPDRAB & Aset',
    icon: <Pencil className="w-4 h-4" />,
  },
  {
    key: 'spd',
    label: '3. Upload CSV SPD',
    subLabel: 'fact_spd_monthly (COALESCE)',
    icon: <Upload className="w-4 h-4" />,
  },
  {
    key: 'pnl',
    label: '4. Upload CSV P&L',
    subLabel: 'fact_pnl (COALESCE)',
    icon: <Upload className="w-4 h-4" />,
  },
];

export const AdminMasterTokoPage: React.FC<{ defaultTab?: AdminTabKey }> = ({
  defaultTab = 'resume',
}) => {
  const { user } = useAuth();
  const { tab } = useParams<{ tab?: string }>();
  const navigate = useNavigate();

  // Proteksi RBAC: Hanya SUPERADMIN & ADMIN
  const isAllowed = Boolean(
    user && (user.is_superadmin || user.is_admin || user.role === 'SUPERADMIN' || user.role === 'ADMIN')
  );

  if (!isAllowed) {
    return (
      <div className="max-w-xl mx-auto mt-12 bg-white rounded-2xl border border-red-200 p-8 text-center shadow-2xs">
        <div className="w-12 h-12 rounded-full bg-red-50 text-[#E31E24] flex items-center justify-center mx-auto mb-4">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <h2 className="text-base font-extrabold text-slate-900">403 — Akses Ditolak</h2>
        <p className="text-xs text-slate-500 mt-1.5">
          Modul <strong>Admin Master Toko</strong> hanya dapat diakses oleh akun dengan role{' '}
          <span className="font-bold text-slate-700">SUPERADMIN</span> atau{' '}
          <span className="font-bold text-slate-700">ADMIN</span>.
        </p>
      </div>
    );
  }

  const activeTab: AdminTabKey =
    tab && ['resume', 'store', 'spd', 'pnl'].includes(tab) ? (tab as AdminTabKey) : defaultTab;

  if (tab && !['resume', 'store', 'spd', 'pnl'].includes(tab)) {
    return <Navigate to="/master-toko/admin/resume" replace />;
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header Halaman */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#0066B3] text-white flex items-center justify-center shadow-xs">
            <Database className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-slate-900 tracking-tight">
              Admin Master Toko
            </h1>
            <p className="text-xs text-slate-500">
              Pusat pengelolaan Resume Performance, Master Profil Toko, dan Bulk Upload CSV SPD / P&amp;L
            </p>
          </div>
        </div>

        <span className="px-3 py-1 rounded-full text-[11px] font-bold bg-[#0066B3]/10 text-[#0066B3] border border-[#0066B3]/20">
          Audit NIK: {user?.nik} ({user?.role})
        </span>
      </div>

      {/* Navigasi 4 Tab */}
      <div className="bg-white rounded-xl border border-slate-200 p-1.5 shadow-2xs grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-1.5">
        {TABS.map((t) => {
          const isActive = activeTab === t.key;
          return (
            <button
              key={t.key}
              type="button"
              onClick={() => navigate(`/master-toko/admin/${t.key}`)}
              className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-left transition cursor-pointer ${
                isActive
                  ? 'bg-[#0066B3] text-white shadow-xs'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              <div
                className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${
                  isActive ? 'bg-white/15 text-white' : 'bg-slate-100 text-[#0066B3]'
                }`}
              >
                {t.icon}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-extrabold truncate">{t.label}</p>
                <p
                  className={`text-[10px] truncate ${
                    isActive ? 'text-sky-100' : 'text-slate-400'
                  }`}
                >
                  {t.subLabel}
                </p>
              </div>
            </button>
          );
        })}
      </div>

      {/* Konten Tab Aktif */}
      <div>
        {activeTab === 'resume' && <ResumePerformanceTab />}
        {activeTab === 'store' && <EditMasterTokoTab />}
        {activeTab === 'spd' && <UploadSpdCsvTab />}
        {activeTab === 'pnl' && <UploadPnlCsvTab />}
      </div>
    </div>
  );
};
