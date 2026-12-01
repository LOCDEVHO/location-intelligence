import React, { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  BarChart3,
  Building2,
  ChevronRight,
  ClipboardCheck,
  FileEdit,
  FolderKanban,
  LineChart,
  MapPin,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Store,
  UploadCloud,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ mobileOpen, onCloseMobile }) => {
  const { user } = useAuth();
  const location = useLocation();
  const pathname = location.pathname;

  const [minimized, setMinimized] = useState<boolean>(() => {
    return localStorage.getItem('locintel_sidebar_minimized') === '1';
  });

  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    dashboard: pathname.startsWith('/dashboard'),
    masterToko: pathname.startsWith('/master-toko'),
    masterBukaToko: pathname.startsWith('/master-buka-toko'),
  });

  useEffect(() => {
    setOpenGroups((prev) => ({
      ...prev,
      dashboard: prev.dashboard || pathname.startsWith('/dashboard'),
      masterToko: prev.masterToko || pathname.startsWith('/master-toko'),
      masterBukaToko: prev.masterBukaToko || pathname.startsWith('/master-buka-toko'),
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
        ? 'bg-[#0066B3] text-white font-semibold'
        : 'text-slate-600 hover:bg-slate-100 hover:text-[#0066B3]'
    }`;

  const directLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition ${
      isActive
        ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold border-l-4 border-[#0066B3]'
        : 'text-slate-700 hover:bg-slate-100'
    }`;

  return (
    <aside
      className={`${
        mobileOpen
          ? 'fixed inset-0 z-50 w-full h-dvh flex'
          : 'hidden md:flex shrink-0'
      } ${
        isCollapsed ? 'md:w-[72px]' : 'md:w-64'
      } bg-white border-r border-slate-200 flex-col justify-between select-none transition-all duration-200`}
    >
      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        {mobileOpen ? (
          <div className="px-5 py-4 bg-[#0066B3] text-white flex items-center justify-between border-b-4 border-[#FFCC00]">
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
              className="p-2 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-[#0066B3] transition cursor-pointer mx-auto"
            >
              {isCollapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
            </button>
          </div>
        )}

        <nav className="p-4 md:p-3 space-y-4">
          {/* SECTION 1: MENU */}
          <div className="space-y-1">
            {!isCollapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                MENU
              </p>
            )}

            {/* 1. DASHBOARD */}
            <div>
              <button
                type="button"
                onClick={() => toggleGroup('dashboard')}
                title="Dashboard"
                className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  pathname.startsWith('/dashboard')
                    ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold'
                    : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <BarChart3 className="w-4 h-4 shrink-0 text-[#0066B3]" />
                  {!isCollapsed && <span className="truncate">Dashboard</span>}
                </span>
                {!isCollapsed && (
                  <ChevronRight
                    className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                      openGroups.dashboard ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>

              {!isCollapsed && openGroups.dashboard && (
                <div className="pl-8 pr-2 pt-1 space-y-1">
                  <NavLink to="/dashboard/resume" onClick={onCloseMobile} className={subLinkClass}>
                    <LineChart className="w-3.5 h-3.5 shrink-0" />
                    <span>Resume</span>
                  </NavLink>
                  <NavLink to="/dashboard/overview" onClick={onCloseMobile} className={subLinkClass}>
                    <LineChart className="w-3.5 h-3.5 shrink-0" />
                    <span>Overview</span>
                  </NavLink>
                  <NavLink to="/dashboard/breakdown" onClick={onCloseMobile} className={subLinkClass}>
                    <LineChart className="w-3.5 h-3.5 shrink-0" />
                    <span>Breakdown</span>
                  </NavLink>
                  <NavLink to="/dashboard/trend" onClick={onCloseMobile} className={subLinkClass}>
                    <LineChart className="w-3.5 h-3.5 shrink-0" />
                    <span>Trend</span>
                  </NavLink>
                </div>
              )}
            </div>

            {/* 2. STORE OVERVIEW */}
            <NavLink
              to="/store-overview"
              onClick={onCloseMobile}
              title="Store Overview"
              className={directLinkClass}
            >
              <Store className="w-4 h-4 shrink-0 text-[#0066B3]" />
              {!isCollapsed && <span className="truncate">Store Overview</span>}
            </NavLink>

            {/* 3. MASTER TOKO (Admin & Superadmin) */}
            {(user?.is_superadmin || user?.is_admin) && (
              <div>
                <button
                  type="button"
                  onClick={() => toggleGroup('masterToko')}
                  title="Master Toko"
                  className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                    pathname.startsWith('/master-toko')
                      ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <Building2 className="w-4 h-4 shrink-0 text-[#0066B3]" />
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
                    <NavLink to="/master-toko/admin/resume" onClick={onCloseMobile} className={subLinkClass}>
                      <LineChart className="w-3.5 h-3.5 shrink-0" />
                      <span>Resume Performance</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/store" onClick={onCloseMobile} className={subLinkClass}>
                      <FileEdit className="w-3.5 h-3.5 shrink-0" />
                      <span>Edit Master Toko</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/spd" onClick={onCloseMobile} className={subLinkClass}>
                      <UploadCloud className="w-3.5 h-3.5 shrink-0" />
                      <span>Upload CSV SPD</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/pnl" onClick={onCloseMobile} className={subLinkClass}>
                      <UploadCloud className="w-3.5 h-3.5 shrink-0" />
                      <span>Upload CSV P&amp;L</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/toko-baru" onClick={onCloseMobile} className={subLinkClass}>
                      <Store className="w-3.5 h-3.5 shrink-0" />
                      <span>Upload Toko Baru</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/toko-tutup" onClick={onCloseMobile} className={subLinkClass}>
                      <X className="w-3.5 h-3.5 shrink-0" />
                      <span>Upload Toko Tutup</span>
                    </NavLink>
                    <NavLink to="/master-toko/admin/mutasi-toko" onClick={onCloseMobile} className={subLinkClass}>
                      <FileEdit className="w-3.5 h-3.5 shrink-0" />
                      <span>Upload Mutasi KDTK</span>
                    </NavLink>
                  </div>
                )}
              </div>
            )}

            {/* 4. MASTER BUKA TOKO (Khusus SUPERADMIN) */}
            {user?.is_superadmin && (
              <div>
                <button
                  type="button"
                  onClick={() => toggleGroup('masterBukaToko')}
                  title="Master Buka Toko"
                  className={`w-full flex items-center justify-between px-3 py-3 md:py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                    pathname.startsWith('/master-buka-toko')
                      ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold'
                      : 'text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <Store className="w-4 h-4 shrink-0 text-[#E31E24]" />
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
                      <MapPin className="w-3.5 h-3.5 shrink-0" />
                      <span>Grand Map (GM)</span>
                    </NavLink>
                    <NavLink to="/master-buka-toko/bank-ulok" onClick={onCloseMobile} className={subLinkClass}>
                      <FolderKanban className="w-3.5 h-3.5 shrink-0" />
                      <span>Bank ULOK</span>
                    </NavLink>
                    <NavLink to="/master-buka-toko/ebt" onClick={onCloseMobile} className={subLinkClass}>
                      <ClipboardCheck className="w-3.5 h-3.5 shrink-0" />
                      <span>Evaluasi Buka Toko</span>
                    </NavLink>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* SECTION 2: ACCOUNT & SETTINGS */}
          <div className="pt-3 border-t border-slate-100 space-y-1">
            {!isCollapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                ACCOUNT &amp; SETTINGS
              </p>
            )}

            {user?.is_superadmin && (
              <NavLink
                to="/accounts/users"
                onClick={onCloseMobile}
                title="Master Akun"
                className={directLinkClass}
              >
                <Users className="w-4 h-4 shrink-0 text-[#0066B3]" />
                {!isCollapsed && <span className="truncate">Master Akun</span>}
              </NavLink>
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
          </div>
        </nav>
      </div>

      <div className="px-4 py-3 border-t border-slate-100 flex items-center justify-between">
        {!isCollapsed && (
          <span className="text-[11px] font-semibold text-slate-500 truncate">{user?.role_display}</span>
        )}
        <div className="flex items-center gap-1.5 mx-auto">
          <span className="w-2 h-2 rounded-full bg-[#0066B3]" />
          <span className="w-2 h-2 rounded-full bg-[#FFCC00]" />
          <span className="w-2 h-2 rounded-full bg-[#E31E24]" />
        </div>
      </div>
    </aside>
  );
};
