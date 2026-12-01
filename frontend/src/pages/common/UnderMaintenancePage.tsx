import React from 'react';
import { ArrowLeft, Construction, LayoutDashboard } from 'lucide-react';
import { useLocation, useNavigate } from 'react-router-dom';

interface UnderMaintenancePageProps {
  section: string;
  title: string;
  description?: string;
}

export const UnderMaintenancePage: React.FC<UnderMaintenancePageProps> = ({
  section,
  title,
  description = 'Modul ini sedang dalam tahap pengembangan dan integrasi data. Fitur akan segera tersedia pada rilis berikutnya.',
}) => {
  const navigate = useNavigate();
  const location = useLocation();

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
          <div className="w-16 h-16 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center mx-auto mb-5 shadow-2xs">
            <Construction className="w-8 h-8" />
          </div>

          <span className="inline-flex items-center px-3 py-1 rounded-full text-[11px] font-extrabold tracking-widest uppercase border bg-amber-50 text-amber-800 border-amber-200">
            UNDER MAINTENANCE • {section}
          </span>

          <h1 className="text-xl sm:text-2xl font-extrabold text-slate-900 tracking-tight mt-3">
            {title}
          </h1>

          <p className="text-xs sm:text-sm text-slate-500 leading-relaxed mt-2.5 max-w-md mx-auto">
            {description}
          </p>

          <div className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-[11px] font-mono text-slate-500 max-w-full truncate">
            <span>Module Path:</span>
            <span className="font-semibold text-slate-700 truncate">{location.pathname}</span>
          </div>

          <div className="mt-7 flex flex-col sm:flex-row items-center justify-center gap-3">
            <button
              type="button"
              onClick={handleGoBack}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] text-white text-xs font-bold uppercase tracking-wider shadow-xs transition cursor-pointer"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Kembali</span>
            </button>

            <button
              type="button"
              onClick={() => navigate('/dashboard/resume', { replace: true })}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-bold uppercase tracking-wider transition cursor-pointer"
            >
              <LayoutDashboard className="w-3.5 h-3.5 text-[#0066B3]" />
              <span>Ke Home Dashboard</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default UnderMaintenancePage;
