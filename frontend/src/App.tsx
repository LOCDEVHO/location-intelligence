import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { MainLayout } from './components/layout/MainLayout';
import { LoginPage } from './pages/auth/LoginPage';
import { DashboardPlaceholder } from './pages/dashboard/DashboardPlaceholder';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route element={<MainLayout />}>
            <Route path="/" element={<Navigate to="/dashboard/resume" replace />} />
            <Route path="/dashboard/resume" element={<DashboardPlaceholder title="Dashboard — Resume" />} />
            <Route path="/dashboard/overview" element={<DashboardPlaceholder title="Dashboard — Overview" />} />
            <Route path="/dashboard/breakdown" element={<DashboardPlaceholder title="Dashboard — Breakdown" />} />
            <Route path="/dashboard/trend" element={<DashboardPlaceholder title="Dashboard — Trend" />} />
            <Route path="/store-overview" element={<DashboardPlaceholder title="Store Overview" />} />
            <Route path="/master-toko/admin/resume" element={<DashboardPlaceholder title="Admin — Resume Performance" />} />
            <Route path="/master-toko/admin/store" element={<DashboardPlaceholder title="Admin — Edit Master Toko" />} />
            <Route path="/master-toko/admin/spd" element={<DashboardPlaceholder title="Admin — Upload CSV SPD" />} />
            <Route path="/master-buka-toko/edit" element={<DashboardPlaceholder title="Master Buka Toko — Edit Calon Toko" />} />
            <Route path="/master-buka-toko/update" element={<DashboardPlaceholder title="Master Buka Toko — Update & Sync" />} />
            <Route path="/accounts/users" element={<DashboardPlaceholder title="Master Akun (Superadmin)" />} />
            <Route path="/accounts/settings" element={<DashboardPlaceholder title="Account Settings" />} />
          </Route>

          <Route path="*" element={<Navigate to="/dashboard/resume" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
