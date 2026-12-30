import React, { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  Award,
  BarChart3,
  Building2,
  CalendarClock,
  Car,
  CheckSquare,
  ChevronRight,
  ClipboardList,
  Compass,
  FileEdit,
  FileSpreadsheet,
  FilePlus2,
  FolderKanban,
  FolderSync,
  Gauge,
  Home,
  LineChart,
  LocateFixed,
  MapPin,
  PanelLeftClose,
  PanelLeftOpen,
  PieChart,
  Presentation,
  Radar,
  Settings,
  ShieldAlert,
  Store,
  StoreIcon,
  CalendarRange,
  Table2,
  TrendingUp,
  UploadCloud,
  Users,
  Wallet,
  X,
  XCircle,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const MASTER_TOKO_SUB_PATHS = [
  '/master-toko/admin/store',
  '/master-toko/admin/approval',
  '/master-toko/admin/toko-baru',
  '/master-toko/admin/toko-tutup',
  '/master-toko/admin/mutasi-toko',
  '/master-toko/admin/trend-new-store',
];

const MASTER_SPD_SUB_PATHS = [
  '/master-toko/admin/spd',
  '/master-toko/admin/spd-weekly',
];

export const Sidebar: React.FC<SidebarProps> = ({ mobileOpen, onCloseMobile }) => {
  const { user } = useAuth();
  const location = useLocation();
  const pathname = location.pathname;

  const isTokoBaruActive =
    pathname.startsWith('/dashboard/overview') ||
    pathname.startsWith('/dashboard/breakdown') ||
    pathname.startsWith('/dashboard/trend');

  const isBukaTokoActive = pathname.startsWith('/buka-toko');
  const isNewStoreAchievementActive = pathname.startsWith('/reports/new-store-achievement');
  const isWarRoomActive = pathname.startsWith('/reports/war-room');
  const isMasterTokoGroupActive = MASTER_TOKO_SUB_PATHS.some((p) => pathname.startsWith(p));
  const isMasterBukaTokoActive = pathname.startsWith('/master-buka-toko');
  const isMasterSpdActive = MASTER_SPD_SUB_PATHS.some(
    (p) => pathname === p || pathname.startsWith(p + '/')
  );

  const [minimized, setMinimized] = useState<boolean>(() => {
    return localStorage.getItem('locintel_sidebar_minimized') === '1';
  });

  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    tokoBaru: isTokoBaruActive,
    bukaToko: isBukaTokoActive,
    newStoreAchievement: isNewStoreAchievementActive,
    warRoom: isWarRoomActive,
    masterToko: isMasterTokoGroupActive,
    masterBukaToko: isMasterBukaTokoActive,
    masterSpd: isMasterSpdActive,
  });

  useEffect(() => {
    setOpenGroups((prev) => ({
      ...prev,
      tokoBaru: prev.tokoBaru || isTokoBaruActive,
      bukaToko: prev.bukaToko || isBukaTokoActive,
      newStoreAchievement: prev.newStoreAchievement || isNewStoreAchievementActive,
      warRoom: prev.warRoom || isWarRoomActive,
      masterToko: prev.masterToko || isMasterTokoGroupActive,
      masterBukaToko: prev.masterBukaToko || isMasterBukaTokoActive,
      masterSpd: prev.masterSpd || isMasterSpdActive,
    }));
    onCloseMobile();
  }, [pathname]);

  const toggleMinimize = () => {
    const next = !minimized;
    setMinimized(next);
    localStorage.setItem('locintel_sidebar_minimized', next ? '1' : '0');
  };

  const toggleGroup = (key: string) => {
    if (minimized && !mobileOpen) {
      setMinimized(false);
      localStorage.setItem('locintel_sidebar_minimized', '0');
      setOpenGroups((prev) => ({ ...prev, [key]: true }));
      return;
    }
    setOpenGroups((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const isCollapsed = minimized && !mobileOpen;

  const subLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 px-3 py-2.5 md:py-2 rounded-md text-xs transition ${
      isActive
        ? 'bg-brand-blue text-white font-semibold'
        : 'text-slate-600 hover:bg-slate-100 hover:text-brand-blue'
    }`;

  const directLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition ${
      isActive
        ? 'bg-brand-blue/10 text-brand-blue font-bold border-l-4 border-[#0066B3]'
        : 'text-slate-700 hover:bg-slate-100'
    }`;

  const canManageAdmin = Boolean(user?.is_superadmin || user?.is_admin);
  const isCabangRole = user?.role === 'CABANG';
  const canApproveEditToko = Boolean(user?.is_superadmin || user?.role === 'LOCAM');

  return (
    <aside
      className={`${
        mobileOpen
          ? 'fixed inset-0 z-50 w-full h-dvh flex'
          : 'hidden md:flex shrink-0'
      } ${
        isCollapsed ? 'md:w-18' : 'md:w-64'
      } bg-white border-r border-slate-200 flex-col justify-between select-none transition-all duration-200`}
    >
      {/* Top Controls */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        {mobileOpen ? (
          <div className="px-5 py-4 bg-brand-blue text-white flex items-center justify-between border-b-4 border-brand-yellow">
            <div>
              <p className="text-[10px] font-bold tracking-[0.2em] uppercase text-sky-100">
                LOCATION INTELLIGENCE
              </p>
              <h2 className="text-base font-extrabold tracking-tight">Navigation Menu</h2>
            </div>
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Tutup Menu"
              className="p-2 rounded-lg bg-white/15 hover:bg-white/25 text-white transition cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        ) : (
          <div className="px-3 pt-3 pb-2 flex items-center justify-between border-b border-slate-100">
            {!isCollapsed && (
              <span className="px-2 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                NAVIGATION
              </span>
            )}
            <button
              type="button"
              onClick={toggleMinimize}
              title={isCollapsed ? 'Expand Sidebar' : 'Minimize Sidebar'}
              className="p-2 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-brand-blue transition cursor-pointer mx-auto"
            >
              {isCollapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
            </button>
          </div>
        )}

        <nav className="p-4 md:p-3 space-y-4">
          {/* =============================================================== */}
          {/* SECTION 1: MENU (VISIBILITY: ALL)                               */}
          {/* =============================================================== */}
          <div className="space-y-1">
            {!isCollapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                MENU
              </p>
            )}

            {/* 1. Home (Resume Nasional) */}
            <NavLink
              to="/dashboard/resume"
              onClick={onCloseMobile}
              title="Home"
              className={directLinkClass}
            >
              <Home className="w-4 h-4 shrink-0 text-brand-blue" />
              {!isCollapsed && <span className="truncate">Home</span>}
            </NavLink>

            {/* 2. Toko Baru (Dropdown: Overview, Breakdown, Trend) */}
            <div>
              <button
                type="button"
                onClick={() => toggleGroup('tokoBaru')}
                title="Toko Baru"
                className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  isTokoBaruActive
                    ? 'bg-brand-blue/10 text-brand-blue font-bold'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <BarChart3 className="w-4 h-4 shrink-0 text-brand-blue" />
                  {!isCollapsed && <span className="truncate">Toko Baru</span>}
                </span>
                {!isCollapsed && (
                  <ChevronRight
                    className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                      openGroups.tokoBaru ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>

              {!isCollapsed && openGroups.tokoBaru && (
                <div className="pl-8 pr-2 pt-1 space-y-1">
                  <NavLink to="/dashboard/overview" onClick={onCloseMobile} className={subLinkClass}>
                    <PieChart className="w-3.5 h-3.5 shrink-0" />
                    <span>Overview</span>
                  </NavLink>
                  <NavLink to="/dashboard/breakdown" onClick={onCloseMobile} className={subLinkClass}>
                    <BarChart3 className="w-3.5 h-3.5 shrink-0" />
                    <span>Breakdown</span>
                  </NavLink>
                  <NavLink to="/dashboard/trend" onClick={onCloseMobile} className={subLinkClass}>
                    <TrendingUp className="w-3.5 h-3.5 shrink-0" />
                    <span>Trend</span>
                  </NavLink>
                </div>
              )}
            </div>

            {/* 3. Buka Toko (Dropdown: EBT, Bank Ulok, Grand Map) */}
            <div>
              <button
                type="button"
                onClick={() => toggleGroup('bukaToko')}
                title="Buka Toko"
                className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  isBukaTokoActive
                    ? 'bg-brand-blue/10 text-brand-blue font-bold'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <StoreIcon className="w-4 h-4 shrink-0 text-brand-yellow" />
                  {!isCollapsed && <span className="truncate">Buka Toko</span>}
                </span>
                {!isCollapsed && (
                  <ChevronRight
                    className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                      openGroups.bukaToko ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>

              {!isCollapsed && openGroups.bukaToko && (
                <div className="pl-8 pr-2 pt-1 space-y-1">
                  <NavLink to="/buka-toko/ebt" onClick={onCloseMobile} className={subLinkClass}>
                    <Table2 className="w-3.5 h-3.5 shrink-0" />
                    <span>EBT</span>
                  </NavLink>
                  <NavLink to="/buka-toko/pivot-ebt" onClick={onCloseMobile} className={subLinkClass}>
                    <CalendarRange className="w-3.5 h-3.5 shrink-0" />
                    <span>Pivot EBT</span>
                  </NavLink>
                  <NavLink to="/buka-toko/bank-ulok" onClick={onCloseMobile} className={subLinkClass}>
                    <MapPin className="w-3.5 h-3.5 shrink-0" />
                    <span>Bank Ulok</span>
                  </NavLink>
                  <NavLink to="/buka-toko/grand-map" onClick={onCloseMobile} className={subLinkClass}>
                    <LocateFixed className="w-3.5 h-3.5 shrink-0" />
                    <span>Grand Map</span>
                  </NavLink>
                </div>
              )}
            </div>
          </div>

          {/* =============================================================== */}
          {/* SECTION 2: STORE ANALYSIS (VISIBILITY: ALL)                     */}
          {/* =============================================================== */}
          <div className="pt-3 border-t border-slate-100 space-y-1">
            {!isCollapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                STORE ANALYSIS
              </p>
            )}

            <NavLink
              to="/store-analysis/overview"
              onClick={onCloseMobile}
              title="Store Overview"
              className={directLinkClass}
            >
              <Store className="w-4 h-4 shrink-0 text-brand-blue" />
              {!isCollapsed && <span className="truncate">Store Overview</span>}
            </NavLink>

            <NavLink
              to="/store-analysis/ppac"
              onClick={onCloseMobile}
              title="PPAC"
              className={directLinkClass}
            >
              <Compass className="w-4 h-4 shrink-0 text-slate-500" />
              {!isCollapsed && <span className="truncate">PPAC</span>}
            </NavLink>

            <NavLink
              to="/store-analysis/area-coverage"
              onClick={onCloseMobile}
              title="Area Coverage"
              className={directLinkClass}
            >
              <Radar className="w-4 h-4 shrink-0 text-slate-500" />
              {!isCollapsed && <span className="truncate">Area Coverage</span>}
            </NavLink>

            <NavLink
              to="/store-analysis/traffic-counter"
              onClick={onCloseMobile}
              title="Traffic Counter"
              className={directLinkClass}
            >
              <Car className="w-4 h-4 shrink-0 text-slate-500" />
              {!isCollapsed && <span className="truncate">Traffic Counter</span>}
            </NavLink>
          </div>

          {/* =============================================================== */}
          {/* SECTION 3: ADMINISTRATOR (ADMIN+ FULL | CABANG: EDIT MASTER TOKO) */}
          {/* =============================================================== */}
          {(canManageAdmin || isCabangRole || canApproveEditToko) && (
            <div className="pt-3 border-t border-slate-100 space-y-1">
              {!isCollapsed && (
                <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                  {canManageAdmin ? 'ADMINISTRATOR' : 'MASTER TOKO CABANG'}
                </p>
              )}

              {/* 1. Master Toko (Dropdown: 5 sub-menu untuk Admin+, 1 sub-menu untuk Cabang) */}
              <div>
                <button
                  type="button"
                  onClick={() => toggleGroup('masterToko')}
                  title="Master Toko"
                  className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                    isMasterTokoGroupActive
                      ? 'bg-brand-blue/10 text-brand-blue font-bold'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <Building2 className="w-4 h-4 shrink-0 text-brand-blue" />
                    {!isCollapsed && <span className="truncate">Master Toko</span>}
                  </span>
                  {!isCollapsed && (
                    <ChevronRight
                      className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                        openGroups.masterToko ? 'rotate-90' : ''
                      }`}
                    />
                  )}
                </button>

                {!isCollapsed && openGroups.masterToko && (
                  <div className="pl-8 pr-2 pt-1 space-y-1">
                    {(canManageAdmin || isCabangRole) && (
                      <NavLink to="/master-toko/admin/store" onClick={onCloseMobile} className={subLinkClass}>
                        <FileEdit className="w-3.5 h-3.5 shrink-0" />
                        <span>Edit Master Toko</span>
                      </NavLink>
                    )}
                    {canApproveEditToko && (
                      <NavLink to="/master-toko/admin/approval" onClick={onCloseMobile} className={subLinkClass}>
                        <CheckSquare className="w-3.5 h-3.5 shrink-0" />
                        <span>Approval Edit Toko</span>
                      </NavLink>
                    )}

                    {canManageAdmin && (
                      <>
                        <NavLink to="/master-toko/admin/toko-baru" onClick={onCloseMobile} className={subLinkClass}>
                          <FilePlus2 className="w-3.5 h-3.5 shrink-0" />
                          <span>Upload Toko Baru</span>
                        </NavLink>
                        <NavLink to="/master-toko/admin/toko-tutup" onClick={onCloseMobile} className={subLinkClass}>
                          <XCircle className="w-3.5 h-3.5 shrink-0" />
                          <span>Upload Toko Tutup</span>
                        </NavLink>
                        <NavLink to="/master-toko/admin/mutasi-toko" onClick={onCloseMobile} className={subLinkClass}>
                          <FolderSync className="w-3.5 h-3.5 shrink-0" />
                          <span>Upload Mutasi KDTK</span>
                        </NavLink>
                        <NavLink
                          to="/master-toko/admin/trend-new-store"
                          onClick={onCloseMobile}
                          className={subLinkClass}
                        >
                          <TrendingUp className="w-3.5 h-3.5 shrink-0" />
                          <span>Trend New Store</span>
                        </NavLink>
                      </>
                    )}
                  </div>
                )}
              </div>

              {canManageAdmin && (
                <>
              {/* 2. Master Buka Toko (Dropdown: 4 sub-menu) */}
              <div>
                <button
                  type="button"
                  onClick={() => toggleGroup('masterBukaToko')}
                  title="Master Buka Toko"
                  className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                    isMasterBukaTokoActive
                      ? 'bg-brand-blue/10 text-brand-blue font-bold'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <StoreIcon className="w-4 h-4 shrink-0 text-brand-yellow" />
                    {!isCollapsed && <span className="truncate">Master Buka Toko</span>}
                  </span>
                  {!isCollapsed && (
                    <ChevronRight
                      className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                        openGroups.masterBukaToko ? 'rotate-90' : ''
                      }`}
                    />
                  )}
                </button>

                {!isCollapsed && openGroups.masterBukaToko && (
                  <div className="pl-8 pr-2 pt-1 space-y-1">
                    <NavLink to="/master-buka-toko/gm" onClick={onCloseMobile} className={subLinkClass}>
                      <LocateFixed className="w-3.5 h-3.5 shrink-0" />
                      <span>Grand Map</span>
                    </NavLink>
                    <NavLink to="/master-buka-toko/bank-ulok" onClick={onCloseMobile} className={subLinkClass}>
                      <MapPin className="w-3.5 h-3.5 shrink-0" />
                      <span>Bank ULOK</span>
                    </NavLink>
                    <NavLink to="/master-buka-toko/ebt" onClick={onCloseMobile} className={subLinkClass}>
                      <LineChart className="w-3.5 h-3.5 shrink-0" />
                      <span>Estimasi Buka Toko</span>
                    </NavLink>
                    <NavLink to="/master-buka-toko/budget" onClick={onCloseMobile} className={subLinkClass}>
                      <Wallet className="w-3.5 h-3.5 shrink-0" />
                      <span>Budget</span>
                    </NavLink>
                  </div>
                )}
              </div>

              {/* 3. Master Perpanjangan & Tutup (Under Maintenance) */}
              <NavLink
                to="/admin/perpanjangan-tutup"
                onClick={onCloseMobile}
                title="Master Perpanjangan & Tutup"
                className={directLinkClass}
              >
                <CalendarClock className="w-4 h-4 shrink-0 text-slate-500" />
                {!isCollapsed && <span className="truncate">Master Perpanjangan &amp; Tutup</span>}
              </NavLink>

              {/* 4. Master SPD (Dropdown: SPD Monthly & SPD Weekly) */}
              <div>
                <button
                  type="button"
                  onClick={() => toggleGroup('masterSpd')}
                  title="Master SPD"
                  className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                    isMasterSpdActive
                      ? 'bg-brand-blue/10 text-brand-blue font-bold'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <UploadCloud className="w-4 h-4 shrink-0 text-brand-blue" />
                    {!isCollapsed && <span className="truncate">Master SPD</span>}
                  </span>
                  {!isCollapsed && (
                    <ChevronRight
                      className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                        openGroups.masterSpd ? 'rotate-90' : ''
                      }`}
                    />
                  )}
                </button>

                {!isCollapsed && openGroups.masterSpd && (
                  <div className="pl-8 pr-2 pt-1 space-y-1">
                    <NavLink to="/master-toko/admin/spd" end onClick={onCloseMobile} className={subLinkClass}>
                      <UploadCloud className="w-3.5 h-3.5 shrink-0" />
                      <span>SPD Monthly</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/spd-weekly" onClick={onCloseMobile} className={subLinkClass}>
                      <UploadCloud className="w-3.5 h-3.5 shrink-0" />
                      <span>SPD Weekly</span>
                    </NavLink>
                  </div>
                )}
              </div>

              {/* 5. Master PNL */}
              <NavLink
                to="/master-toko/admin/pnl"
                onClick={onCloseMobile}
                title="Master PNL"
                className={directLinkClass}
              >
                <FileSpreadsheet className="w-4 h-4 shrink-0 text-brand-blue" />
                {!isCollapsed && <span className="truncate">Master PNL</span>}
              </NavLink>
                </>
              )}
            </div>
          )}

          {/* =============================================================== */}
          {/* SECTION 4: REPORT (NSA: ALL ROLE | WAR ROOM & KPI: ADMIN+)      */}
          {/* =============================================================== */}
          <div className="pt-3 border-t border-slate-100 space-y-1">
            {!isCollapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                REPORT
              </p>
            )}

            {/* New Store Achievement (Dropdown: Control, Under Store List, Progress, PPT Builder) */}
            <div>
              <button
                type="button"
                onClick={() => toggleGroup('newStoreAchievement')}
                title="New Store Achievement"
                className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  isNewStoreAchievementActive
                    ? 'bg-brand-blue/10 text-brand-blue font-bold'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <Award className="w-4 h-4 shrink-0 text-brand-blue" />
                  {!isCollapsed && <span className="truncate">New Store Achievement</span>}
                </span>
                {!isCollapsed && (
                  <ChevronRight
                    className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                      openGroups.newStoreAchievement ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>

              {!isCollapsed && openGroups.newStoreAchievement && (
                <div className="pl-8 pr-2 pt-1 space-y-1">
                  {canManageAdmin && (
                    <NavLink
                      to="/reports/new-store-achievement/control"
                      onClick={onCloseMobile}
                      className={subLinkClass}
                    >
                      <FolderKanban className="w-3.5 h-3.5 shrink-0" />
                      <span>Control New Store Performance</span>
                    </NavLink>
                  )}
                  {canManageAdmin && (
                    <NavLink
                      to="/reports/new-store-achievement/control-under-stores"
                      onClick={onCloseMobile}
                      className={subLinkClass}
                    >
                      <ClipboardList className="w-3.5 h-3.5 shrink-0" />
                      <span>Control Under-Stores</span>
                    </NavLink>
                  )}
                  <NavLink
                    to="/reports/new-store-achievement/under-stores"
                    onClick={onCloseMobile}
                    className={subLinkClass}
                  >
                    <ClipboardList className="w-3.5 h-3.5 shrink-0" />
                    <span>Under Performance Store List</span>
                  </NavLink>
                  <NavLink
                    to="/reports/new-store-achievement/ppt-builder"
                    onClick={onCloseMobile}
                    className={subLinkClass}
                  >
                    <Presentation className="w-3.5 h-3.5 shrink-0" />
                    <span>PPT Builder</span>
                  </NavLink>
                  <NavLink
                    to="/reports/new-store-achievement/report"
                    onClick={onCloseMobile}
                    className={subLinkClass}
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5 shrink-0" />
                    <span>Report</span>
                  </NavLink>
                </div>
              )}
            </div>

            {/* War Room (Dropdown: Control [Admin+], Store List [All], Reports [All]) */}
            <div>
              <button
                type="button"
                onClick={() => toggleGroup('warRoom')}
                title="War Room"
                className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  isWarRoomActive
                    ? 'bg-brand-blue/10 text-brand-blue font-bold'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <ShieldAlert className="w-4 h-4 shrink-0 text-brand-blue" />
                  {!isCollapsed && <span className="truncate">War Room</span>}
                </span>
                {!isCollapsed && (
                  <ChevronRight
                    className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                      openGroups.warRoom ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>

              {!isCollapsed && openGroups.warRoom && (
                <div className="pl-8 pr-2 pt-1 space-y-1">
                  {canManageAdmin && (
                    <NavLink
                      to="/reports/war-room/control"
                      onClick={onCloseMobile}
                      className={subLinkClass}
                    >
                      <FolderKanban className="w-3.5 h-3.5 shrink-0" />
                      <span>Control War Room Store List</span>
                    </NavLink>
                  )}
                  <NavLink
                    to="/reports/war-room/stores"
                    onClick={onCloseMobile}
                    className={subLinkClass}
                  >
                    <ClipboardList className="w-3.5 h-3.5 shrink-0" />
                    <span>War Room Store List</span>
                  </NavLink>
                  <NavLink
                    to="/reports/war-room/reports"
                    onClick={onCloseMobile}
                    className={subLinkClass}
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5 shrink-0" />
                    <span>War Room Reports</span>
                  </NavLink>
                </div>
              )}
            </div>

            {canManageAdmin && (
              <NavLink
                to="/reports/kpi"
                onClick={onCloseMobile}
                title="KPI"
                className={directLinkClass}
              >
                <Gauge className="w-4 h-4 shrink-0 text-slate-500" />
                {!isCollapsed && <span className="truncate">KPI</span>}
              </NavLink>
            )}
          </div>

          {/* =============================================================== */}
          {/* SECTION 5: SETTINGS & PRIVACY                                   */}
          {/* =============================================================== */}
          <div className="pt-3 border-t border-slate-100 space-y-1">
            {!isCollapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                SETTINGS &amp; PRIVACY
              </p>
            )}

            <NavLink
              to="/accounts/settings"
              onClick={onCloseMobile}
              title="Settings"
              className={directLinkClass}
            >
              <Settings className="w-4 h-4 shrink-0 text-slate-600" />
              {!isCollapsed && <span className="truncate">Settings</span>}
            </NavLink>

            {user?.is_superadmin && (
              <NavLink
                to="/accounts/users"
                onClick={onCloseMobile}
                title="Master Akun"
                className={directLinkClass}
              >
                <Users className="w-4 h-4 shrink-0 text-brand-blue" />
                {!isCollapsed && <span className="truncate">Master Akun</span>}
              </NavLink>
            )}
          </div>
        </nav>
      </div>

      {/* Footer Sidebar */}
      <div className="px-4 py-3 border-t border-slate-100 flex items-center justify-between">
        {!isCollapsed && (
          <span className="text-[11px] font-semibold text-slate-500 truncate">{user?.role_display}</span>
        )}
        <div className="flex items-center gap-1.5 mx-auto">
          <span className="w-2 h-2 rounded-full bg-brand-blue" />
          <span className="w-2 h-2 rounded-full bg-brand-yellow" />
          <span className="w-2 h-2 rounded-full bg-brand-red" />
        </div>
      </div>
    </aside>
  );
};
