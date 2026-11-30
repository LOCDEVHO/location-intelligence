import React from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { ResumePerformanceTab } from './admin/ResumePerformanceTab';
import { EditMasterTokoTab } from './admin/EditMasterTokoTab';
import { UploadSpdCsvTab } from './admin/UploadSpdCsvTab';
import { UploadPnlCsvTab } from './admin/UploadPnlCsvTab';
import {
  UploadMutasiTokoTab,
  UploadTokoBaruTab,
  UploadTokoTutupTab,
} from './admin/StoreLifecycleUploadTabs';

type AdminSectionKey =
  | 'resume'
  | 'store'
  | 'spd'
  | 'pnl'
  | 'toko-baru'
  | 'toko-tutup'
  | 'mutasi-toko';

const VALID_SECTIONS: AdminSectionKey[] = [
  'resume',
  'store',
  'spd',
  'pnl',
  'toko-baru',
  'toko-tutup',
  'mutasi-toko',
];

export const AdminMasterTokoPage: React.FC<{ defaultSection?: AdminSectionKey }> = ({
  defaultSection = 'resume',
}) => {
  const { user, isLoading } = useAuth();
  const { section } = useParams<{ section?: string }>();

  if (isLoading) {
    return null;
  }

  if (!user || (!user.is_superadmin && !user.is_admin)) {
    return (
      <div className="bg-white rounded-xl border border-red-200 shadow-sm p-8 text-center space-y-2">
        <ShieldAlert className="w-10 h-10 text-red-600 mx-auto" />
        <h2 className="text-lg font-bold text-slate-900">Akses Ditolak (403 Forbidden)</h2>
        <p className="text-sm text-slate-500">
          Halaman Admin Master Toko hanya dapat diakses oleh role SUPERADMIN dan ADMIN.
        </p>
      </div>
    );
  }

  const activeSection = (section || defaultSection) as AdminSectionKey;
  if (!VALID_SECTIONS.includes(activeSection)) {
    return <Navigate to="/master-toko/admin/resume" replace />;
  }

  return (
    <div className="space-y-6">
      {activeSection === 'resume' && <ResumePerformanceTab />}
      {activeSection === 'store' && <EditMasterTokoTab />}
      {activeSection === 'spd' && <UploadSpdCsvTab />}
      {activeSection === 'pnl' && <UploadPnlCsvTab />}
      {activeSection === 'toko-baru' && <UploadTokoBaruTab />}
      {activeSection === 'toko-tutup' && <UploadTokoTutupTab />}
      {activeSection === 'mutasi-toko' && <UploadMutasiTokoTab />}
    </div>
  );
};

export default AdminMasterTokoPage;
