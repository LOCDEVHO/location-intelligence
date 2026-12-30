import { ApprovalEditDetailReviewPage } from './pages/master_toko/admin/ApprovalEditDetailReviewPage';
import { ApprovalEditTokoPage } from './pages/master_toko/admin/ApprovalEditTokoPage';
import { StoreEditDetailPage } from './pages/master_toko/admin/StoreEditDetailPage';
import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import { registerServerErrorHandler } from './api/client';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { MainLayout } from './components/layout/MainLayout';
import { AuthProvider, useAuth } from './context/AuthContext';
import { SettingsPage } from './pages/accounts/SettingsPage';
import { UsersPage } from './pages/accounts/UsersPage';
import { LoginPage } from './pages/auth/LoginPage';
import { BukaTokoGrandMapPage } from './pages/buka_toko/BukaTokoGrandMapPage';
import { EbtPivotPage } from './pages/buka_toko/EbtPivotPage';
import { EbtMonthlyPivotPage } from './pages/buka_toko/EbtMonthlyPivotPage';
import { UnderMaintenancePage } from './pages/common/UnderMaintenancePage';
import { BreakdownPage } from './pages/dashboard/BreakdownPage';
import { DrilldownStoreListPage } from './pages/dashboard/DrilldownStoreListPage';
import { DashboardResumePage } from './pages/dashboard/DashboardResumePage';
import { OverviewPage } from './pages/dashboard/OverviewPage';
import { TrendPage } from './pages/dashboard/TrendPage';
import { ErrorPage } from './pages/errors/ErrorPage';
import { BankUlokPage } from './pages/master_buka_toko/BankUlokPage';
import { EbtPage } from './pages/master_buka_toko/EbtPage';
import { GrandMapPage } from './pages/master_buka_toko/GrandMapPage';
import { AdminMasterTokoPage } from './pages/master_toko/AdminMasterTokoPage';
import { StoreDetailPage } from './pages/master_toko/StoreDetailPage';
import { StoreOverviewPage } from './pages/master_toko/StoreOverviewPage';
import { ControlNewStorePage } from './pages/reports/ControlNewStorePage';
import { ControlUnderStoresPage } from './pages/reports/ControlUnderStoresPage';
import { NewStoreReportPage } from './pages/reports/NewStoreReportPage';
import { DetailReportPage } from './pages/reports/DetailReportPage';
import { UnderPerformanceStoreListPage } from './pages/reports/UnderPerformanceStoreListPage';
import { WarRoomControlPage } from './pages/reports/WarRoomControlPage';
import { WarRoomReportsPage } from './pages/reports/WarRoomReportsPage';
import { WarRoomStoreListPage } from './pages/reports/WarRoomStoreListPage';
import { WarRoomStoreUploadPage } from './pages/reports/WarRoomStoreUploadPage';

function AxiosNavigationBridge() {
  const navigate = useNavigate();

  useEffect(() => {
    registerServerErrorHandler((fromPath) => {
      navigate('/500', { state: { from: fromPath }, replace: true });
    });
  }, [navigate]);

  return null;
}

function LegacyStoreDetailRedirect() {
  const { kdtk } = useParams<{ kdtk: string }>();
  return <Navigate to={`/store-analysis/overview/${encodeURIComponent(kdtk || '')}`} replace />;
}

function ServerErrorRoute() {
  const { user } = useAuth();
  const location = useLocation();
  const hasToken = Boolean(localStorage.getItem('access_token'));

  if (!user && !hasToken) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (user) {
    return <ErrorPage code={500} />;
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <ErrorPage code={500} />
    </div>
  );
}

function NewStoreAchievementDefaultRedirect() {
  const { user } = useAuth();
  const target =
    user?.is_superadmin || user?.is_admin
      ? '/reports/new-store-achievement/control'
      : '/reports/new-store-achievement/under-stores';
  return <Navigate to={target} replace />;
}

function WarRoomDefaultRedirect() {
  const { user } = useAuth();
  const target =
    user?.is_superadmin || user?.is_admin
      ? '/reports/war-room/control'
      : '/reports/war-room/stores';
  return <Navigate to={target} replace />;
}

export function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <AxiosNavigationBridge />
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/500" element={<ServerErrorRoute />} />

            {/* Rute Terproteksi di dalam MainLayout */}
            <Route element={<MainLayout />}>
              {/* Section 1: MENU */}
              <Route path="/" element={<Navigate to="/dashboard/resume" replace />} />
              <Route path="/dashboard/resume" element={<DashboardResumePage />} />
              <Route path="/dashboard/overview" element={<OverviewPage />} />
              <Route path="/dashboard/breakdown" element={<BreakdownPage />} />
              <Route path="/dashboard/trend" element={<TrendPage />} />
              <Route path="/dashboard/drilldown" element={<DrilldownStoreListPage />} />
              <Route path="/dashboard/drilldown-stores" element={<DrilldownStoreListPage />} />

              {/* Menu / Buka Toko (Visibility: All — Scope Hierarki) */}
              <Route path="/buka-toko" element={<Navigate to="/buka-toko/ebt" replace />} />
              <Route path="/buka-toko/ebt" element={<EbtPivotPage />} />
              <Route path="/buka-toko/pivot-ebt" element={<EbtMonthlyPivotPage />} />
              <Route
                path="/buka-toko/bank-ulok"
                element={
                  <UnderMaintenancePage
                    section="MENU — BUKA TOKO"
                    title="Bank Ulok"
                  />
                }
              />
              <Route path="/buka-toko/grand-map" element={<BukaTokoGrandMapPage />} />

              {/* Section 2: STORE ANALYSIS */}
              <Route path="/store-analysis/overview" element={<StoreOverviewPage />} />
              <Route path="/store-analysis/overview/:kdtk" element={<StoreDetailPage />} />
              <Route
                path="/store-analysis/ppac"
                element={
                  <UnderMaintenancePage
                    section="STORE ANALYSIS"
                    title="PPAC (Potential & Performance Area Classification)"
                  />
                }
              />
              <Route
                path="/store-analysis/area-coverage"
                element={
                  <UnderMaintenancePage
                    section="STORE ANALYSIS"
                    title="Area Coverage & Catchment Analysis"
                  />
                }
              />
              <Route
                path="/store-analysis/traffic-counter"
                element={
                  <UnderMaintenancePage
                    section="STORE ANALYSIS"
                    title="Traffic Counter & Footfall Analytics"
                  />
                }
              />

              {/* Backward-Compatible Redirects untuk Path Store Lama */}
              <Route path="/stores" element={<Navigate to="/store-analysis/overview" replace />} />
              <Route path="/stores/:kdtk" element={<LegacyStoreDetailRedirect />} />
              <Route path="/store-overview" element={<Navigate to="/store-analysis/overview" replace />} />
              <Route path="/master-toko/overview" element={<Navigate to="/store-analysis/overview" replace />} />

              {/* Section 3: ADMINISTRATOR */}
              <Route path="/master-toko/admin" element={<AdminMasterTokoPage defaultSection="store" />} />
              <Route
                path="/master-toko/admin/resume"
                element={<Navigate to="/master-toko/admin/trend-new-store" replace />}
              />
              <Route
                path="/master-toko/admin/trend-new-store"
                element={<AdminMasterTokoPage defaultSection="resume" />}
              />
              <Route path="/master-toko/admin/approval" element={<ApprovalEditTokoPage />} />
            <Route path="/master-toko/admin/approval/:requestId" element={<ApprovalEditDetailReviewPage />} />
            <Route path="/master-toko/admin/store/:kdtk/edit" element={<StoreEditDetailPage />} />
            <Route path="/master-toko/admin/:tab" element={<AdminMasterTokoPage />} />

              <Route path="/master-buka-toko" element={<Navigate to="/master-buka-toko/gm" replace />} />
              <Route path="/master-buka-toko/gm" element={<GrandMapPage />} />
              <Route path="/master-buka-toko/bank-ulok" element={<BankUlokPage />} />
              <Route path="/master-buka-toko/ebt" element={<EbtPage />} />
              <Route
                path="/master-buka-toko/budget"
                element={
                  <UnderMaintenancePage
                    section="ADMINISTRATOR — MASTER BUKA TOKO"
                    title="Master Budget Buka Toko"
                  />
                }
              />

              <Route
                path="/admin/perpanjangan-tutup"
                element={
                  <UnderMaintenancePage
                    section="ADMINISTRATOR"
                    title="Master Perpanjangan & Tutup Toko"
                  />
                }
              />

              {/* Section 4: REPORT */}
              <Route
                path="/reports/new-store-achievement"
                element={<NewStoreAchievementDefaultRedirect />}
              />
              <Route
                path="/reports/new-store-achievement/control"
                element={<ControlNewStorePage />}
              />
              <Route
                path="/reports/new-store-achievement/control-under-stores"
                element={<ControlUnderStoresPage />}
              />
              <Route
                path="/reports/new-store-achievement/under-stores"
                element={<UnderPerformanceStoreListPage />}
              />
              <Route
                path="/reports/new-store-achievement/report"
                element={<NewStoreReportPage />}
              />
              <Route
                path="/reports/new-store-achievement/detail-report/:sessionId"
                element={<DetailReportPage />}
              />
              <Route
                path="/reports/new-store-achievement/ppt-builder"
                element={
                  <UnderMaintenancePage
                    section="REPORT — NEW STORE ACHIEVEMENT"
                    title="PPT Builder"
                  />
                }
              />
              <Route path="/reports/war-room" element={<WarRoomDefaultRedirect />} />
              <Route path="/reports/war-room/control" element={<WarRoomControlPage />} />
              <Route path="/reports/war-room/stores" element={<WarRoomStoreListPage />} />
              <Route path="/reports/war-room/stores/:storeId/upload" element={<WarRoomStoreUploadPage />} />
              <Route path="/reports/war-room/reports" element={<WarRoomReportsPage />} />
              <Route
                path="/reports/kpi"
                element={
                  <UnderMaintenancePage
                    section="REPORT"
                    title="Report — Key Performance Indicator (KPI)"
                  />
                }
              />

              {/* Section 5: SETTINGS & PRIVACY */}
              <Route path="/accounts/settings" element={<SettingsPage />} />
              <Route path="/accounts/users" element={<UsersPage />} />

              {/* Halaman Error Terpadu */}
              <Route path="/403" element={<ErrorPage code={403} />} />
              <Route path="*" element={<ErrorPage code={404} />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
