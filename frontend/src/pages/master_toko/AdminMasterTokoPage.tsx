import React from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { ResumePerformanceTab } from './admin/ResumePerformanceTab';
import { EditMasterTokoTab } from './admin/EditMasterTokoTab';
import { UploadSpdCsvTab } from './admin/UploadSpdCsvTab';
import { UploadSpdWeeklyCsvTab } from './admin/UploadSpdWeeklyCsvTab';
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
  | 'spd-weekly'
  | 'pnl'
  | 'toko-baru'
  | 'toko-tutup'
  | 'mutasi-toko';

const VALID_SECTIONS: AdminSectionKey[] = [
  'resume',
  'store',
  'spd',
  'spd-weekly',
  'pnl',
  'toko-baru',
  'toko-tutup',
  'mutasi-toko',
];

export const AdminMasterTokoPage: React.FC<{ defaultSection?: AdminSectionKey }> = ({
  defaultSection = 'resume',
}) => {
  const { user, isLoading } = useAuth();
  const { tab } = useParams<{ tab?: string }>();

  if (isLoading) {
    return null;
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (!user.is_superadmin && !user.is_admin) {
    return <Navigate to="/403" replace />;
  }

  const activeSection = (tab || defaultSection) as AdminSectionKey;
  if (!VALID_SECTIONS.includes(activeSection)) {
    return <Navigate to="/master-toko/admin/resume" replace />;
  }

  return (
    <div className="space-y-6">
      {activeSection === 'resume' && <ResumePerformanceTab />}
      {activeSection === 'store' && <EditMasterTokoTab />}
      {activeSection === 'spd' && <UploadSpdCsvTab />}
      {activeSection === 'spd-weekly' && <UploadSpdWeeklyCsvTab />}
      {activeSection === 'pnl' && <UploadPnlCsvTab />}
      {activeSection === 'toko-baru' && <UploadTokoBaruTab />}
      {activeSection === 'toko-tutup' && <UploadTokoTutupTab />}
      {activeSection === 'mutasi-toko' && <UploadMutasiTokoTab />}
    </div>
  );
};

export default AdminMasterTokoPage;
