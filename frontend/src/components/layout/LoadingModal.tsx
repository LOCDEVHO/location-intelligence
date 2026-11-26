import React from 'react';

interface LoadingModalProps {
  isOpen: boolean;
  message?: string;
  subMessage?: string;
}

export const LoadingModal: React.FC<LoadingModalProps> = ({
  isOpen,
  message = 'Memproses Permintaan...',
  subMessage = 'Mohon tunggu sebentar, sedang menyinkronkan data.',
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 p-6 max-w-sm w-full mx-4 text-center">
        <div className="relative mx-auto w-12 h-12 mb-4">
          <div className="w-12 h-12 rounded-full border-4 border-slate-100 border-t-[#0066B3] animate-spin" />
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="w-2.5 h-2.5 rounded-full bg-[#FFCC00]" />
          </div>
        </div>
        <h3 className="text-sm font-bold text-slate-800">{message}</h3>
        <p className="text-xs text-slate-500 mt-1">{subMessage}</p>
        <div className="flex justify-center gap-1.5 mt-4">
          <span className="w-2 h-2 rounded-full bg-[#0066B3]" />
          <span className="w-2 h-2 rounded-full bg-[#FFCC00]" />
          <span className="w-2 h-2 rounded-full bg-[#E31E24]" />
        </div>
      </div>
    </div>
  );
};
