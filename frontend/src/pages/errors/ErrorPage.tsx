import React from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  FileQuestion,
  LayoutDashboard,
  RefreshCw,
  ShieldX,
} from 'lucide-react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

export type ErrorCode = 403 | 404 | 500;

interface ErrorPageProps {
  code: ErrorCode;
  customMessage?: string;
}

interface ErrorConfig {
  code: ErrorCode;
  badge: string;
  title: string;
  description: string;
  badgeBg: string;
  iconBg: string;
  Icon: React.ElementType;
}

const ERROR_CONFIGS: Record<ErrorCode, ErrorConfig> = {
  403: {
    code: 403,
    badge: '403 FORBIDDEN',
    title: 'Akses Halaman Ditolak',
    description:
      'Akun Anda tidak memiliki otorisasi role yang sesuai untuk membuka halaman atau modul operasional ini. Silakan hubungi Superadmin jika Anda memerlukan perubahan hak akses.',
    badgeBg: 'bg-red-50 text-[#E31E24] border-red-200',
    iconBg: 'bg-red-50 text-[#E31E24]',
    Icon: ShieldX,
  },
  404: {
    code: 404,
    badge: '404 NOT FOUND',
    title: 'Halaman Tidak Ditemukan',
    description:
      'URL yang Anda tuju tidak terdaftar, telah dipindahkan, atau sudah tidak tersedia di sistem Location Intelligence.',
    badgeBg: 'bg-sky-50 text-[#0066B3] border-sky-200',
    iconBg: 'bg-sky-50 text-[#0066B3]',
    Icon: FileQuestion,
  },
  500: {
    code: 500,
    badge: '500 SERVER ERROR',
    title: 'Terjadi Gangguan pada Server',
    description:
      'Sistem mengalami kendala internal atau batas waktu koneksi ke server database berakhir (500/502/504). Silakan muat ulang halaman beberapa saat lagi.',
    badgeBg: 'bg-amber-50 text-amber-800 border-amber-200',
    iconBg: 'bg-amber-50 text-amber-600',
    Icon: AlertTriangle,
  },
};

export const ErrorPage: React.FC<ErrorPageProps> = ({ code, customMessage }) => {
  const { user, isLoading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  if (isLoading) {
    return (
      <LoadingModal
        isOpen={true}
        title="Memverifikasi sesi"
        subtitle="Mohon tunggu sebentar..."
      />
    );
  }

  // Jika user BELUM login, redirect otomatis ke /login sambil menyimpan tujuan asal
  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  const config = ERROR_CONFIGS[code];
  const { Icon } = config;
  const fromPath = (location.state as { from?: string } | null)?.from;

  const handleGoBack = () => {
    const hasHistory =
      typeof window !== 'undefined' &&
      window.history.state &&
      typeof window.history.state.idx === 'number' &&
      window.history.state.idx > 0;

    if (hasHistory) {
      navigate(-1);
    } else {
      navigate('/dashboard/resume', { replace: true });
    }
  };

  const handleReload = () => {
    if (fromPath && fromPath !== '/500') {
      window.location.assign(fromPath);
    } else {
      window.location.reload();
    }
  };

  return (
    <div className="min-h-[calc(100vh-7rem)] flex items-center justify-center p-4">
      <div className="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-lg overflow-hidden">
        {/* Accent Bar 3 Warna Korporat */}
        <div className="h-1.5 w-full flex">
          <div className="w-1/3 bg-[#0066B3]" />
          <div className="w-1/3 bg-[#FFCC00]" />
          <div className="w-1/3 bg-[#E31E24]" />
        </div>

        <div className="p-8 text-center">
          <div
            className={`w-16 h-16 rounded-2xl ${config.iconBg} flex items-center justify-center mx-auto mb-5 shadow-2xs`}
          >
            <Icon className="w-8 h-8" />
          </div>

          <span
            className={`inline-flex items-center px-3 py-1 rounded-full text-[11px] font-extrabold tracking-widest uppercase border ${config.badgeBg}`}
          >
            {config.badge}
          </span>

          <h1 className="text-xl sm:text-2xl font-extrabold text-slate-900 tracking-tight mt-3">
            {config.title}
          </h1>

          <p className="text-xs sm:text-sm text-slate-500 leading-relaxed mt-2.5 max-w-md mx-auto">
            {customMessage || config.description}
          </p>

          <div className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-[11px] font-mono text-slate-500 max-w-full truncate">
            <span>Path:</span>
            <span className="font-semibold text-slate-700 truncate">
              {fromPath || location.pathname}
            </span>
          </div>

          <div className="mt-7 flex flex-col sm:flex-row items-center justify-center gap-3">
            {code === 500 && (
              <button
                type="button"
                onClick={handleReload}
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] text-white text-xs font-bold uppercase tracking-wider shadow-xs transition cursor-pointer"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Muat Ulang Halaman</span>
              </button>
            )}

            <button
              type="button"
              onClick={handleGoBack}
              className={`w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider transition cursor-pointer ${
                code === 500
                  ? 'border border-slate-300 bg-white hover:bg-slate-50 text-slate-700'
                  : 'bg-[#0066B3] hover:bg-[#005291] text-white shadow-xs'
              }`}
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Kembali ke Halaman Sebelumnya</span>
            </button>

            {code !== 500 && (
              <button
                type="button"
                onClick={() => navigate('/dashboard/resume', { replace: true })}
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-bold uppercase tracking-wider transition cursor-pointer"
              >
                <LayoutDashboard className="w-3.5 h-3.5 text-[#0066B3]" />
                <span>Ke Dashboard Utama</span>
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ErrorPage;
