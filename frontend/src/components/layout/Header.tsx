import React from 'react';
import { LogOut, MapPin, User as UserIcon } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export const Header: React.FC = () => {
  const { user, logout } = useAuth();

  return (
    <header className="h-14 bg-white border-b border-slate-200 px-5 flex items-center justify-between shrink-0 z-30">
      {/* Kiri: Brand Indomaret Location Intelligence */}
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-lg bg-[#0066B3] flex items-center justify-center text-white shadow-xs">
          <MapPin className="w-4 h-4" />
        </div>
        <div className="leading-tight">
          <div className="flex items-center gap-2">
            <span className="text-sm font-extrabold tracking-tight text-slate-900">
              LOCATION <span className="text-[#0066B3]">INTELLIGENCE</span>
            </span>
            <span className="hidden sm:inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold bg-[#FFCC00]/25 text-slate-800">
              IDM
            </span>
          </div>
          <p className="text-[10px] text-slate-500 font-medium">Spatial &amp; Store Performance Analytics</p>
        </div>
      </div>

      {/* Kanan: Profil User & Tombol Logout */}
      {user && (
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2.5 text-right">
            <div className="hidden md:block leading-tight">
              <p className="text-xs font-bold text-slate-800">{user.full_name || user.username}</p>
              <p className="text-[10px] font-semibold text-slate-500">
                NIK: {user.nik} •{' '}
                <span className="text-[#0066B3] font-bold">
                  {user.role}
                  {user.kode_cabang ? ` (${user.kode_cabang})` : ''}
                </span>
              </p>
            </div>
            <div className="w-8 h-8 rounded-full bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-600">
              <UserIcon className="w-4 h-4" />
            </div>
          </div>

          <button
            type="button"
            onClick={logout}
            title="Logout"
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-[#E31E24] hover:bg-red-50 border border-slate-200 transition cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      )}
    </header>
  );
};
