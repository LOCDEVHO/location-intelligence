import React from 'react';
import { useAuth } from '../../context/AuthContext';

export const DashboardPlaceholder: React.FC<{ title: string }> = ({ title }) => {
  const { user } = useAuth();

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs">
      <div className="flex items-center justify-between border-b border-slate-100 pb-4 mb-4">
        <div>
          <h2 className="text-base font-extrabold text-slate-900">{title}</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Global Layout React + JWT Auth aktif. Cakupan akses: <span className="font-bold text-brand-blue">{user?.role}</span>
          </p>
        </div>
        <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
          JWT Authenticated
        </span>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
          <p className="text-slate-500 font-semibold">Akun Aktif</p>
          <p className="text-sm font-bold text-slate-800 mt-1">{user?.full_name || user?.username}</p>
        </div>
        <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
          <p className="text-slate-500 font-semibold">NIK / Account ID</p>
          <p className="text-sm font-bold text-slate-800 mt-1">{user?.nik}</p>
        </div>
        <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
          <p className="text-slate-500 font-semibold">Kode Cabang</p>
          <p className="text-sm font-bold text-slate-800 mt-1">{user?.kode_cabang || 'All Branches (HO / Struktural)'}</p>
        </div>
      </div>
    </div>
  );
};
