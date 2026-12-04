import React, { useState } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { LoadingModal } from '../../components/layout/LoadingModal';

export const LoginPage: React.FC = () => {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const fromLocation = (location.state as { from?: { pathname?: string; search?: string } } | null)?.from;
  const redirectTarget = fromLocation?.pathname && !['/login', '/403', '/500'].includes(fromLocation.pathname)
    ? `${fromLocation.pathname}${fromLocation.search || ''}`
    : '/dashboard/resume';

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  if (user) {
    return <Navigate to={redirectTarget} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSubmitting(true);
    try {
      await login(username.trim(), password);
      navigate(redirectTarget, { replace: true });
    } catch {
      setErrorMsg('Username / NIK atau password tidak valid, atau akun Anda sedang dinonaktifkan.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-dvh flex flex-col lg:flex-row bg-white text-slate-800">
      {/* MOBILE / TABLET TOP BRAND BAR (< lg) */}
      <div className="lg:hidden bg-[#0066B3] text-white px-6 py-5 border-b-4 border-[#FFCC00] flex items-center justify-between gap-3">
        <img
          src="/img/logo-indomaret.png"
          alt="Indomaret"
          className="h-9 w-auto object-contain bg-white px-2.5 py-1 rounded shadow-xs"
          onError={(e) => {
            (e.currentTarget as HTMLImageElement).style.display = 'none';
            const fallback = e.currentTarget.nextElementSibling as HTMLElement | null;
            if (fallback) fallback.style.display = 'inline-flex';
          }}
        />
        <span
          style={{ display: 'none' }}
          className="inline-flex items-center px-3 py-1 rounded bg-white text-[#0066B3] font-black tracking-tight text-sm border-b-2 border-[#FFCC00]"
        >
          INDOMARET
        </span>
        <span className="text-[11px] font-extrabold tracking-wider uppercase text-sky-100 text-right">
          LOCATION INTELLIGENCE
        </span>
      </div>

      {/* PANEL KIRI DESKTOP: BIRU INDOMARET (>= lg) */}
      <div className="hidden lg:flex lg:w-[42%] bg-[#0066B3] text-white flex-col justify-between p-12">
        <div>
          <img
            src="/img/logo-indomaret.png"
            alt="Indomaret"
            className="h-12 w-auto object-contain bg-white px-3 py-1.5 rounded-md shadow-xs"
            onError={(e) => {
              (e.currentTarget as HTMLImageElement).style.display = 'none';
              const fallback = e.currentTarget.nextElementSibling as HTMLElement | null;
              if (fallback) fallback.style.display = 'inline-flex';
            }}
          />
          <span
            style={{ display: 'none' }}
            className="inline-flex items-center px-4 py-2 rounded bg-white text-[#0066B3] font-black tracking-tight text-lg border-b-4 border-[#FFCC00]"
          >
            INDOMARET
          </span>
        </div>

        <div>
          <h1 className="text-3xl font-bold tracking-wide uppercase">LOCATION INTELLIGENCE</h1>
          <p className="text-sky-100 text-sm mt-2 max-w-sm leading-relaxed">
            Sistem Informasi Geografis &amp; Analitik Ekspansi Jaringan Toko.
          </p>
        </div>

        <div className="w-full h-[2px] bg-[#FFCC00]/80" />
      </div>

      {/* PANEL KANAN: FORM LOGIN */}
      <div className="flex-1 flex flex-col justify-between px-5 sm:px-12 lg:px-16 py-8 sm:py-10">
        <div className="hidden lg:block" />

        <div className="w-full max-w-md mx-auto my-auto">
          <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900">Welcome!</h2>
          <p className="text-xs sm:text-sm text-slate-500 mt-1.5">
            Enter your details to sign in to your account.
          </p>

          {errorMsg && (
            <div className="mt-5 p-3.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 sm:mt-7 space-y-4 sm:space-y-5">
            <div>
              <label htmlFor="id_username" className="block text-xs font-bold text-slate-700 mb-1.5">
                Username atau NIK (10 Digit)
              </label>
              <input
                type="text"
                id="id_username"
                required
                autoFocus
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Masukkan username atau NIK 10 digit (contoh: superadmin / 2013152953)"
                className="w-full px-4 py-3 rounded-lg border border-slate-300 text-sm focus:outline-hidden focus:border-[#0066B3] focus:ring-2 focus:ring-[#0066B3]/20 transition"
              />
            </div>

            <div>
              <label htmlFor="id_password" className="block text-xs font-bold text-slate-700 mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  id="id_password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full px-4 py-3 pr-16 rounded-lg border border-slate-300 text-sm focus:outline-hidden focus:border-[#0066B3] focus:ring-2 focus:ring-[#0066B3]/20 transition"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-xs font-bold text-[#0066B3] hover:underline cursor-pointer"
                >
                  {showPassword ? 'Hide' : 'Show'}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="inline-flex items-center gap-2 text-slate-500 cursor-pointer">
                <input
                  type="checkbox"
                  className="rounded border-slate-300 text-[#0066B3] focus:ring-[#0066B3]"
                />
                <span>Remember me</span>
              </label>
              <span className="text-slate-400">Internal Network Access</span>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-3 rounded-lg bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-sm font-bold transition shadow-sm cursor-pointer"
            >
              {submitting ? 'Signing in...' : 'Sign in'}
            </button>
          </form>

          <p className="text-center text-xs text-slate-500 mt-6">
            Having trouble? <span className="font-semibold text-[#E31E24]">Contact Location HO Admin</span>
          </p>
        </div>

        <div className="text-center text-[11px] text-slate-400 space-x-3 pt-6">
          <span>Indomaret Location Intelligence</span>
          <span>•</span>
          <span>Internal Portal</span>
        </div>
      </div>

      <LoadingModal
        isOpen={submitting}
        title="Getting things ready"
        subtitle="Verifying credentials and preparing your workspace."
      />
    </div>
  );
};
