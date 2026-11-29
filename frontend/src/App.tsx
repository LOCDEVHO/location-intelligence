import { StoreOverviewPage } from './pages/master_toko/StoreOverviewPage';
import { StoreDetailPage } from './pages/master_toko/StoreDetailPage';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { MainLayout } from './components/layout/MainLayout';
import { LoginPage } from './pages/auth/LoginPage';
import { UsersPage } from './pages/accounts/UsersPage';
import { SettingsPage } from './pages/accounts/SettingsPage';
import { DashboardResumePage } from './pages/dashboard/DashboardResumePage';
import { DashboardPlaceholder } from './pages/dashboard/DashboardPlaceholder';
import { OverviewPage } from './pages/dashboard/OverviewPage';
import { TrendPage } from './pages/dashboard/TrendPage';
import { BreakdownPage } from './pages/dashboard/BreakdownPage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route element={<MainLayout />}>
            <Route path="/" element={<Navigate to="/dashboard/resume" replace />} />
            <Route path="/dashboard/resume" element={<DashboardResumePage />} />
            <Route path="/dashboard/overview" element={<OverviewPage />} />
            <Route path="/stores" element={<StoreOverviewPage />} />
          <Route path="/stores/:kdtk" element={<StoreDetailPage />} />
          <Route path="/master-toko/overview" element={<StoreOverviewPage />} />
          <Route path="/dashboard/breakdown" element={<BreakdownPage />} />
            <Route path="/dashboard/trend" element={<TrendPage />} />
            <Route path="/store-overview" element={<StoreOverviewPage />} />
            <Route path="/master-toko/admin/resume" element={<DashboardPlaceholder title="Admin — Resume Performance" />} />
            <Route path="/master-toko/admin/store" element={<DashboardPlaceholder title="Admin — Edit Master Toko" />} />
            <Route path="/master-toko/admin/spd" element={<DashboardPlaceholder title="Admin — Upload CSV SPD" />} />
            <Route path="/master-buka-toko/edit" element={<DashboardPlaceholder title="Master Buka Toko — Edit Calon Toko" />} />
            <Route path="/master-buka-toko/update" element={<DashboardPlaceholder title="Master Buka Toko — Update & Sync" />} />
            <Route path="/accounts/users" element={<UsersPage />} />
            <Route path="/accounts/settings" element={<SettingsPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/dashboard/resume" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
