import React, { useState } from 'react';
import { CheckCircle2, Eye, EyeOff, ShieldAlert } from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';

export const SettingsPage: React.FC = () => {
  const { user, refreshProfile } = useAuth();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword1, setNewPassword1] = useState('');
  const [newPassword2, setNewPassword2] = useState('');

  const [showOld, setShowOld] = useState(false);
  const [showNew1, setShowNew1] = useState(false);
  const [showNew2, setShowNew2] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBanner(null);
    setSubmitting(true);
    try {
      const { data } = await apiClient.patch<{ detail: string }>('/auth/settings/', {
        full_name: fullName,
        old_password: oldPassword,
        new_password1: newPassword1,
        new_password2: newPassword2,
      });
      await refreshProfile();
      setOldPassword('');
      setNewPassword1('');
      setNewPassword2('');
      setBanner({ type: 'success', text: data.detail });
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: Record<string, unknown> } })?.response?.data;
      if (errData && typeof errData === 'object') {
        const firstKey = Object.keys(errData)[0];
        const msg = errData[firstKey];
        setBanner({ type: 'error', text: Array.isArray(msg) ? String(msg[0]) : String(msg) });
      } else {
        setBanner({ type: 'error', text: 'Gagal menyimpan perubahan pengaturan akun.' });
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-5">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900 tracking-tight">Account Settings</h1>
        <p className="text-xs text-slate-500 mt-0.5">
          Perbarui nama tampilan dan password akun Anda. Informasi role dan hierarki dikelola oleh Superadmin.
        </p>
      </div>

      {banner && (
        <div
          className={`p-3.5 rounded-xl border flex items-center gap-2.5 text-xs font-semibold ${
            banner.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {banner.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
          ) : (
            <ShieldAlert className="w-4 h-4 text-[#E31E24] shrink-0" />
          )}
          <span>{banner.text}</span>
        </div>
      )}

      {/* Ringkasan Identitas Akun (Read-Only) */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[#0066B3] mb-3">
          Informasi Akun (Read-Only)
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
          <div>
            <span className="block text-slate-500">NIK / ID</span>
            <span className="font-mono font-bold text-slate-800">{user?.nik}</span>
          </div>
          <div>
            <span className="block text-slate-500">Username</span>
            <span className="font-bold text-slate-800">{user?.username}</span>
          </div>
          <div>
            <span className="block text-slate-500">Role Akses</span>
            <span className="font-bold text-[#0066B3]">{user?.role_display}</span>
          </div>
          <div>
            <span className="block text-slate-500">Cabang / Atasan</span>
            <span className="font-bold text-slate-800">
              {user?.kode_cabang || user?.manager_username || '-'}
            </span>
          </div>
        </div>
      </div>

      {/* Form Ubah Nama & Password */}
      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 shadow-2xs p-6 space-y-5">
        <div>
          <label className="block text-xs font-bold text-slate-700 mb-1.5">Nama Lengkap</label>
          <input
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Masukkan nama lengkap Anda"
            className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-xs focus:border-[#0066B3] focus:outline-hidden"
          />
        </div>

        <div className="pt-4 border-t border-slate-100 space-y-4">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">Ganti Password (Opsional)</h3>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5">Password Saat Ini</label>
            <div className="relative">
              <input
                type={showOld ? 'text' : 'password'}
                value={oldPassword}
                onChange={(e) => setOldPassword(e.target.value)}
                placeholder="Wajib diisi jika ingin mengganti password"
                className="w-full px-3.5 py-2.5 pr-16 rounded-lg border border-slate-300 text-xs focus:border-[#0066B3] focus:outline-hidden"
              />
              <button
                type="button"
                onClick={() => setShowOld((p) => !p)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-xs font-bold text-[#0066B3] hover:underline inline-flex items-center gap-1 cursor-pointer"
              >
                {showOld ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                <span>{showOld ? 'Hide' : 'Show'}</span>
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">Password Baru</label>
              <div className="relative">
                <input
                  type={showNew1 ? 'text' : 'password'}
                  value={newPassword1}
                  onChange={(e) => setNewPassword1(e.target.value)}
                  placeholder="Minimal 8 karakter"
                  className="w-full px-3.5 py-2.5 pr-16 rounded-lg border border-slate-300 text-xs focus:border-[#0066B3] focus:outline-hidden"
                />
                <button
                  type="button"
                  onClick={() => setShowNew1((p) => !p)}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-xs font-bold text-[#0066B3] hover:underline inline-flex items-center gap-1 cursor-pointer"
                >
                  {showNew1 ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  <span>{showNew1 ? 'Hide' : 'Show'}</span>
                </button>
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1.5">Konfirmasi Password Baru</label>
              <div className="relative">
                <input
                  type={showNew2 ? 'text' : 'password'}
                  value={newPassword2}
                  onChange={(e) => setNewPassword2(e.target.value)}
                  placeholder="Ulangi password baru"
                  className="w-full px-3.5 py-2.5 pr-16 rounded-lg border border-slate-300 text-xs focus:border-[#0066B3] focus:outline-hidden"
                />
                <button
                  type="button"
                  onClick={() => setShowNew2((p) => !p)}
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-xs font-bold text-[#0066B3] hover:underline inline-flex items-center gap-1 cursor-pointer"
                >
                  {showNew2 ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  <span>{showNew2 ? 'Hide' : 'Show'}</span>
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="pt-4 border-t border-slate-100 flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="px-6 py-2.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider shadow-xs cursor-pointer transition"
          >
            {submitting ? 'Menyimpan...' : 'Simpan Perubahan'}
          </button>
        </div>
      </form>
    </div>
  );
};
