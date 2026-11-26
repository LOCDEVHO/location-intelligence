import React from 'react';
import { Link } from 'react-router-dom';
import { Menu } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

interface HeaderProps {
  onOpenMobileMenu: () => void;
}

export const Header: React.FC<HeaderProps> = ({ onOpenMobileMenu }) => {
  const { user, logout } = useAuth();

  return (
    <header className="bg-white shadow-xs z-30 shrink-0">
      <div className="h-16 px-4 sm:px-6 flex items-center justify-between gap-2">
        {/* Kiri: Tombol Hamburger (Layar <= M) + Logo Brand Indomaret */}
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label="Buka Menu Navigasi"
            className="md:hidden p-2 rounded-lg text-[#0066B3] hover:bg-sky-50 border border-slate-200 transition cursor-pointer"
          >
            <Menu className="w-5 h-5" />
          </button>

          <Link to="/dashboard/resume" className="flex items-center">
            <img
              src="/img/logo-indomaret.png"
              alt="Indomaret"
              className="h-8 sm:h-9 w-auto object-contain"
              onError={(e) => {
                (e.currentTarget as HTMLImageElement).style.display = 'none';
                const fallback = e.currentTarget.nextElementSibling as HTMLElement | null;
                if (fallback) fallback.style.display = 'inline-flex';
              }}
            />
            <span
              style={{ display: 'none' }}
              className="inline-flex items-center px-3 py-1 rounded bg-[#0066B3] text-white font-extrabold tracking-tight text-sm border-b-4 border-[#FFCC00]"
            >
              INDOMARET
            </span>
          </Link>
        </div>

        {/* Tengah: Judul Aplikasi */}
        <div className="hidden md:block">
          <h1 className="text-lg font-extrabold tracking-wide text-[#0066B3] uppercase">
            LOCATION INTELLIGENCE
          </h1>
        </div>

        {/* Kanan: Info User & Tombol Log Out */}
        <div className="flex items-center gap-2.5 sm:gap-4 min-w-0">
          <div className="text-right min-w-0">
            <span className="block text-[11px] sm:text-xs font-bold tracking-wider text-[#0066B3] uppercase truncate max-w-[110px] sm:max-w-[200px]">
              {user?.full_name || user?.username}
            </span>
            <span className="block text-[9px] sm:text-[10px] font-semibold text-slate-600 uppercase truncate">
              {user?.role_display}
              {user?.kode_cabang ? ` • ${user.kode_cabang}` : ''}
            </span>
          </div>

          <button
            type="button"
            onClick={logout}
            className="px-3 sm:px-4 py-2 rounded-md bg-[#0066B3] hover:bg-[#005291] text-white text-[11px] sm:text-xs font-bold tracking-wider uppercase transition cursor-pointer shadow-xs shrink-0"
          >
            LOG OUT
          </button>
        </div>
      </div>

      {/* Bottom Accent Bar 3 Warna (Kuning - Biru - Merah) */}
      <div className="h-1.5 w-full flex">
        <div className="w-20 sm:w-28 bg-[#FFCC00]" />
        <div className="flex-1 bg-[#0066B3]" />
        <div className="w-12 sm:w-16 bg-[#E31E24]" />
      </div>
    </header>
  );
};
