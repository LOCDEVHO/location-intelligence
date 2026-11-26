import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  BarChart3,
  ChevronRight,
  Database,
  FileSpreadsheet,
  LayoutDashboard,
  MapPinned,
  PanelLeft,
  Pencil,
  Settings,
  Store,
  Upload,
  Users,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export const Sidebar: React.FC = () => {
  const { user } = useAuth();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  const isDashboardActive = location.pathname.startsWith('/dashboard');
  const isMasterTokoActive = location.pathname.startsWith('/master-toko/admin');
  const isMasterBukaActive = location.pathname.startsWith('/master-buka-toko');

  const [openMenus, setOpenMenus] = useState<{ [key: string]: boolean }>({
    dashboard: isDashboardActive || true,
    masterToko: isMasterTokoActive,
    masterBuka: isMasterBukaActive,
  });

  const toggleSubmenu = (key: string) => {
    if (collapsed) {
      setCollapsed(false);
      setOpenMenus((prev) => ({ ...prev, [key]: true }));
      return;
    }
    setOpenMenus((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 px-3 py-2 rounded-md text-xs transition ${
      isActive
        ? 'bg-[#0066B3] text-white font-semibold'
        : 'text-slate-600 hover:bg-slate-100 hover:text-[#0066B3]'
    }`;

  const directLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-xs font-semibold transition ${
      isActive
        ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold border-l-4 border-[#0066B3]'
        : 'text-slate-700 hover:bg-slate-100'
    }`;

  return (
    <aside
      className={`${
        collapsed ? 'w-16' : 'w-64'
      } bg-white border-r border-slate-200 flex flex-col justify-between shrink-0 select-none transition-all duration-200 z-20`}
    >
      {/* Atas: Control Minimize / Expand */}
      <div className="flex-1 overflow-y-auto overflow-x-hidden">
        <div className="px-3 pt-3 pb-2 flex items-center justify-between border-b border-slate-100">
          {!collapsed && (
            <span className="px-2 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
              NAVIGATION
            </span>
          )}
          <button
            type="button"
            onClick={() => setCollapsed((prev) => !prev)}
            title="Minimize / Expand Sidebar"
            className={`p-2 rounded-lg text-slate-600 hover:bg-slate-100 hover:text-[#0066B3] transition cursor-pointer ${
              collapsed ? 'mx-auto' : ''
            }`}
          >
            <PanelLeft className="w-4 h-4" />
          </button>
        </div>

        <nav className="p-3 space-y-4">
          {/* SECTION 1: MENU */}
          <div className="space-y-1">
            {!collapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                MENU
              </p>
            )}

            {/* 1. DASHBOARD */}
            <div>
              <button
                type="button"
                onClick={() => toggleSubmenu('dashboard')}
                title="Dashboard"
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  isDashboardActive ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold' : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <LayoutDashboard className="w-4 h-4 shrink-0" />
                  {!collapsed && <span className="truncate">Dashboard</span>}
                </span>
                {!collapsed && (
                  <ChevronRight
                    className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                      openMenus.dashboard ? 'rotate-90' : ''
                    }`}
                  />
                )}
              </button>

              {!collapsed && openMenus.dashboard && (
                <div className="pl-8 pr-2 pt-1 space-y-1">
                  <NavLink to="/dashboard/resume" className={navLinkClass}>
                    <BarChart3 className="w-3.5 h-3.5 shrink-0" />
                    <span>Resume</span>
                  </NavLink>
                  <NavLink to="/dashboard/overview" className={navLinkClass}>
                    <BarChart3 className="w-3.5 h-3.5 shrink-0" />
                    <span>Overview</span>
                  </NavLink>
                  <NavLink to="/dashboard/breakdown" className={navLinkClass}>
                    <BarChart3 className="w-3.5 h-3.5 shrink-0" />
                    <span>Breakdown</span>
                  </NavLink>
                  <NavLink to="/dashboard/trend" className={navLinkClass}>
                    <BarChart3 className="w-3.5 h-3.5 shrink-0" />
                    <span>Trend</span>
                  </NavLink>
                </div>
              )}
            </div>

            {/* 2. STORE OVERVIEW (Semua Role) */}
            <NavLink to="/store-overview" title="Store Overview" className={directLinkClass}>
              <Store className="w-4 h-4 shrink-0" />
              {!collapsed && <span className="truncate">Store Overview</span>}
            </NavLink>

            {/* 3 & 4. MASTER TOKO & MASTER BUKA TOKO (Admin & Superadmin) */}
            {(user?.is_superadmin || user?.is_admin) && (
              <>
                <div>
                  <button
                    type="button"
                    onClick={() => toggleSubmenu('masterToko')}
                    title="Master Toko"
                    className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                      isMasterTokoActive
                        ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold'
                        : 'text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <span className="flex items-center gap-3 min-w-0">
                      <Database className="w-4 h-4 shrink-0" />
                      {!collapsed && <span className="truncate">Master Toko</span>}
                    </span>
                    {!collapsed && (
                      <ChevronRight
                        className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                          openMenus.masterToko ? 'rotate-90' : ''
                        }`}
                      />
                    )}
                  </button>

                  {!collapsed && openMenus.masterToko && (
                    <div className="pl-8 pr-2 pt-1 space-y-1">
                      <NavLink to="/master-toko/admin/resume" className={navLinkClass}>
                        <FileSpreadsheet className="w-3.5 h-3.5 shrink-0" />
                        <span>Resume Performance</span>
                      </NavLink>
                      <NavLink to="/master-toko/admin/store" className={navLinkClass}>
                        <Pencil className="w-3.5 h-3.5 shrink-0" />
                        <span>Edit Master Toko</span>
                      </NavLink>
                      <NavLink to="/master-toko/admin/spd" className={navLinkClass}>
                        <Upload className="w-3.5 h-3.5 shrink-0" />
                        <span>Upload CSV SPD</span>
                      </NavLink>
                    </div>
                  )}
                </div>

                <div>
                  <button
                    type="button"
                    onClick={() => toggleSubmenu('masterBuka')}
                    title="Master Buka Toko"
                    className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                      isMasterBukaActive
                        ? 'bg-[#0066B3]/10 text-[#0066B3] font-bold'
                        : 'text-slate-700 hover:bg-slate-100'
                    }`}
                  >
                    <span className="flex items-center gap-3 min-w-0">
                      <MapPinned className="w-4 h-4 shrink-0" />
                      {!collapsed && <span className="truncate">Master Buka Toko</span>}
                    </span>
                    {!collapsed && (
                      <ChevronRight
                        className={`w-3.5 h-3.5 shrink-0 transition-transform duration-200 ${
                          openMenus.masterBuka ? 'rotate-90' : ''
                        }`}
                      />
                    )}
                  </button>

                  {!collapsed && openMenus.masterBuka && (
                    <div className="pl-8 pr-2 pt-1 space-y-1">
                      <NavLink to="/master-buka-toko/edit" className={navLinkClass}>
                        <Pencil className="w-3.5 h-3.5 shrink-0" />
                        <span>Edit Calon Toko</span>
                      </NavLink>
                      <NavLink to="/master-buka-toko/update" className={navLinkClass}>
                        <Upload className="w-3.5 h-3.5 shrink-0" />
                        <span>Update &amp; Sync</span>
                      </NavLink>
                    </div>
                  )}
                </div>
              </>
            )}
          </div>

          {/* SECTION 2: ACCOUNT & SETTINGS */}
          <div className="pt-3 border-t border-slate-100 space-y-1">
            {!collapsed && (
              <p className="px-3 pb-1 text-[10px] font-bold tracking-[0.18em] text-slate-500 uppercase">
                ACCOUNT &amp; SETTINGS
              </p>
            )}

            {user?.is_superadmin && (
              <NavLink to="/accounts/users" title="Master Akun" className={directLinkClass}>
                <Users className="w-4 h-4 shrink-0" />
                {!collapsed && <span className="truncate">Master Akun</span>}
              </NavLink>
            )}

            <NavLink to="/accounts/settings" title="Settings" className={directLinkClass}>
              <Settings className="w-4 h-4 shrink-0" />
              {!collapsed && <span className="truncate">Settings</span>}
            </NavLink>
          </div>
        </nav>
      </div>

      {/* Footer Sidebar */}
      <div className="px-4 py-3 border-t border-slate-100 flex items-center justify-between">
        {!collapsed && (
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
