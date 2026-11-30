import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { registerServerErrorHandler } from './api/client';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { MainLayout } from './components/layout/MainLayout';
import { AuthProvider } from './context/AuthContext';
import { SettingsPage } from './pages/accounts/SettingsPage';
import { UsersPage } from './pages/accounts/UsersPage';
import { LoginPage } from './pages/auth/LoginPage';
import { BreakdownPage } from './pages/dashboard/BreakdownPage';
import { DashboardPlaceholder } from './pages/dashboard/DashboardPlaceholder';
import { DashboardResumePage } from './pages/dashboard/DashboardResumePage';
import { OverviewPage } from './pages/dashboard/OverviewPage';
import { TrendPage } from './pages/dashboard/TrendPage';
import { ErrorPage } from './pages/errors/ErrorPage';
import { AdminMasterTokoPage } from './pages/master_toko/AdminMasterTokoPage';
import { StoreDetailPage } from './pages/master_toko/StoreDetailPage';
import { StoreOverviewPage } from './pages/master_toko/StoreOverviewPage';

function AxiosNavigationBridge() {
  const navigate = useNavigate();

  useEffect(() => {
    registerServerErrorHandler((fromPath) => {
      navigate('/500', { state: { from: fromPath }, replace: true });
    });
  }, [navigate]);

  return null;
}

export function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <AxiosNavigationBridge />
          <Routes>
            <Route path="/login" element={<LoginPage />} />

            {/* Rute Terproteksi di dalam MainLayout (otomatis redirect ke /login jika belum login) */}
            <Route element={<MainLayout />}>
              <Route path="/" element={<Navigate to="/dashboard/resume" replace />} />
              <Route path="/dashboard/resume" element={<DashboardResumePage />} />
              <Route path="/dashboard/overview" element={<OverviewPage />} />
              <Route path="/dashboard/breakdown" element={<BreakdownPage />} />
              <Route path="/dashboard/trend" element={<TrendPage />} />

              <Route path="/stores" element={<StoreOverviewPage />} />
              <Route path="/stores/:kdtk" element={<StoreDetailPage />} />
              <Route path="/store-overview" element={<StoreOverviewPage />} />
              <Route path="/master-toko/overview" element={<StoreOverviewPage />} />
              <Route path="/master-toko/admin" element={<AdminMasterTokoPage defaultSection="resume" />} />
              <Route path="/master-toko/admin/:tab" element={<AdminMasterTokoPage />} />

              <Route
                path="/master-buka-toko/edit"
                element={<DashboardPlaceholder title="Master Buka Toko — Edit Calon Toko" />}
              />
              <Route
                path="/master-buka-toko/update"
                element={<DashboardPlaceholder title="Master Buka Toko — Update & Sync" />}
              />

              <Route path="/accounts/users" element={<UsersPage />} />
              <Route path="/accounts/settings" element={<SettingsPage />} />

              {/* Halaman Error Terpadu di dalam Layout */}
              <Route path="/403" element={<ErrorPage code={403} />} />
              <Route path="/500" element={<ErrorPage code={500} />} />
              <Route path="*" element={<ErrorPage code={404} />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
