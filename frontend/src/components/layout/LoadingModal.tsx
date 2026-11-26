import React from 'react';

export interface LoadingModalProps {
  isOpen: boolean;
  title?: string;
  subtitle?: string;
}

export const LoadingModal: React.FC<LoadingModalProps> = ({
  isOpen,
  title = 'Getting things ready',
  subtitle = "Just a moment. We're preparing your workspace.",
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs transition-opacity">
      <div className="bg-white rounded-2xl shadow-2xl px-10 py-9 max-w-sm w-full mx-4 text-center border border-slate-100">
        {/* Orbit Spinner 3 Warna Korporat */}
        <div className="relative w-16 h-16 mx-auto mb-5">
          <svg className="w-16 h-16 animate-spin" viewBox="0 0 64 64" fill="none">
            <circle cx="32" cy="32" r="26" stroke="#E2E8F0" strokeWidth="4" />
            <path d="M32 6 A26 26 0 1 1 8.5 43" stroke="#0066B3" strokeWidth="4.5" strokeLinecap="round" />
            <path d="M8.5 43 A26 26 0 0 1 11 17" stroke="#FFCC00" strokeWidth="4.5" strokeLinecap="round" />
            <path d="M11 17 A26 26 0 0 1 20 9" stroke="#E31E24" strokeWidth="4.5" strokeLinecap="round" />
          </svg>
        </div>
        <h3 className="text-lg font-bold text-slate-900">{title}</h3>
        <p className="text-sm text-slate-500 mt-1.5 leading-relaxed">{subtitle}</p>
        <p className="text-xs font-medium text-[#0066B3] mt-5">Please keep this window open</p>
      </div>
    </div>
  );
};
