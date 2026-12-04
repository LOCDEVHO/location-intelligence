import React, { useEffect, useMemo, useState } from 'react';
import { Navigate } from 'react-router-dom';
import {
  CheckCircle2,
  KeyRound,
  Pencil,
  Plus,
  Power,
  Search,
  ShieldAlert,
  UserCheck,
  X,
} from 'lucide-react';
import apiClient from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import type { UserRole } from '../../types/auth';

interface UserRow {
  nik: number;
  username: string;
  full_name: string;
  email: string;
  role: UserRole;
  role_display: string;
  manager: number | null;
  manager_username: string | null;
  kode_cabang: string | null;
  is_active: boolean;
  assigned_branch_niks?: number[];
  ho_assigned_branches?: string[];
}

interface ManagerOption {
  nik: number;
  username: string;
  full_name: string;
  role: UserRole;
}

interface BranchOption {
  branch_id: string;
  name: string;
  region: string;
}

interface CabangAccountOption {
  nik: number;
  username: string;
  kode_cabang: string;
  full_name: string;
  manager_nik: number | null;
  manager_username: string | null;
}

interface OptionsPayload {
  roles: { value: UserRole; label: string }[];
  managers: ManagerOption[];
  branches: BranchOption[];
  cabang_accounts: CabangAccountOption[];
}

const EXPECTED_MANAGER_ROLE: Partial<Record<UserRole, UserRole>> = {
  ADMIN: 'SUPERADMIN',
  RLM: 'SM',
  LOCAM: 'RLM',
  CABANG: 'LOCAM',
};

export const UsersPage: React.FC = () => {
  const { user: currentUser } = useAuth();

  const [users, setUsers] = useState<UserRow[]>([]);
  const [options, setOptions] = useState<OptionsPayload>({
    roles: [],
    managers: [],
    branches: [],
    cabang_accounts: [],
  });
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // State Modal Tambah / Edit
  const [modalOpen, setModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<UserRow | null>(null);
  const [saving, setSaving] = useState(false);
  const [resettingPwd, setResettingPwd] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  // Form fields
  const [nik, setNik] = useState('');
  const [username, setUsername] = useState('');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<UserRole>('CABANG');
  const [manager, setManager] = useState<string>('');
  const [kodeCabang, setKodeCabang] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [isActive, setIsActive] = useState<boolean>(true);
  const [assignedBranches, setAssignedBranches] = useState<number[]>([]);
  const [hoAssignedBranches, setHoAssignedBranches] = useState<string[]>([]);
  const [branchSearch, setBranchSearch] = useState('');

  const fetchAllData = async () => {
    setLoading(true);
    try {
      const [usersRes, optsRes] = await Promise.all([
        apiClient.get<UserRow[]>('/users/'),
        apiClient.get<OptionsPayload>('/users/options/'),
      ]);
      setUsers(usersRes.data);
      setOptions(optsRes.data);
    } catch {
      setBanner({ type: 'error', text: 'Gagal memuat data Master Akun.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (currentUser?.is_superadmin) {
      fetchAllData();
    }
  }, [currentUser]);

  if (!currentUser?.is_superadmin) {
    return <Navigate to="/403" replace />;
  }

  const filteredUsers = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return users.filter((u) => {
      const matchRole = !roleFilter || u.role === roleFilter;
      const matchQ =
        !q ||
        String(u.nik).includes(q) ||
        u.username.toLowerCase().includes(q) ||
        (u.full_name || '').toLowerCase().includes(q) ||
        (u.kode_cabang || '').toLowerCase().includes(q);
      return matchRole && matchQ;
    });
  }, [users, searchQuery, roleFilter]);

  const filteredManagers = useMemo(() => {
    const expected = EXPECTED_MANAGER_ROLE[role];
    if (!expected) return [];
    return options.managers.filter((m) => m.role === expected && m.nik !== editingUser?.nik);
  }, [options.managers, role, editingUser]);

  const filteredCabangAccounts = useMemo(() => {
    const q = branchSearch.trim().toLowerCase();
    if (!q) return options.cabang_accounts;
    return options.cabang_accounts.filter(
      (b) =>
        b.kode_cabang.toLowerCase().includes(q) ||
        b.full_name.toLowerCase().includes(q) ||
        (b.manager_username || 'belum').toLowerCase().includes(q)
    );
  }, [options.cabang_accounts, branchSearch]);

  const filteredMasterBranches = useMemo(() => {
    const q = branchSearch.trim().toLowerCase();
    if (!q) return options.branches;
    return options.branches.filter(
      (b) =>
        b.branch_id.toLowerCase().includes(q) ||
        (b.name || '').toLowerCase().includes(q) ||
        (b.region || '').toLowerCase().includes(q)
    );
  }, [options.branches, branchSearch]);

  const openCreateModal = () => {
    setEditingUser(null);
    setFormError(null);
    setNik('');
    setUsername('');
    setFullName('');
    setEmail('');
    setRole('CABANG');
    setManager('');
    setKodeCabang('');
    setPassword('LocIntel@2026');
    setIsActive(true);
    setAssignedBranches([]);
    setHoAssignedBranches([]);
    setBranchSearch('');
    setModalOpen(true);
  };

  const openEditModal = (u: UserRow) => {
    setEditingUser(u);
    setFormError(null);
    setNik(String(u.nik));
    setUsername(u.username);
    setFullName(u.full_name || '');
    setEmail(u.email || '');
    setRole(u.role);
    setManager(u.manager ? String(u.manager) : '');
    setKodeCabang(u.kode_cabang || '');
    setPassword('');
    setIsActive(u.is_active);
    setAssignedBranches(u.assigned_branch_niks || []);
    setHoAssignedBranches(u.ho_assigned_branches || []);
    setBranchSearch('');
    setModalOpen(true);
  };

  const handleRoleChange = (newRole: UserRole) => {
    setRole(newRole);
    const expected = EXPECTED_MANAGER_ROLE[newRole];
    if (!expected) {
      setManager('');
    } else if (manager) {
      const stillValid = options.managers.some((m) => String(m.nik) === manager && m.role === expected);
      if (!stillValid) setManager('');
    }
    if (newRole !== 'CABANG') {
      setKodeCabang('');
    }
  };

  const toggleBranchSelection = (branchNik: number) => {
    setAssignedBranches((prev) =>
      prev.includes(branchNik) ? prev.filter((id) => id !== branchNik) : [...prev, branchNik]
    );
  };

  const toggleHoBranchSelection = (branchCode: string) => {
    setHoAssignedBranches((prev) =>
      prev.includes(branchCode) ? prev.filter((c) => c !== branchCode) : [...prev, branchCode]
    );
  };

  const handleSaveUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setSaving(true);
    try {
      const payload: Record<string, unknown> = {
        username: username.trim(),
        full_name: fullName.trim(),
        email: email.trim(),
        role,
        manager: manager ? Number(manager) : null,
        kode_cabang: role === 'CABANG' && kodeCabang ? kodeCabang : null,
        is_active: isActive,
      };
      if (role === 'LOCAM') {
        payload.assigned_branches = assignedBranches;
      }
      if (role === 'HO') {
        payload.ho_assigned_branches = hoAssignedBranches;
      }

      if (editingUser) {
        await apiClient.patch(`/users/${editingUser.nik}/`, payload);
        setBanner({ type: 'success', text: `Akun '${username.trim()}' berhasil diperbarui.` });
      } else {
        payload.nik = Number(nik);
        payload.password = password || 'LocIntel@2026';
        await apiClient.post('/users/', payload);
        setBanner({ type: 'success', text: `Akun baru '${username.trim()}' berhasil dibuat.` });
      }

      setModalOpen(false);
      await fetchAllData();
    } catch (err: unknown) {
      const errData = (err as { response?: { data?: Record<string, unknown> } })?.response?.data;
      if (errData && typeof errData === 'object') {
        const firstKey = Object.keys(errData)[0];
        const msg = errData[firstKey];
        setFormError(Array.isArray(msg) ? `${firstKey}: ${msg[0]}` : String(msg));
      } else {
        setFormError('Gagal menyimpan data akun. Periksa kembali NIK, username, dan hierarki.');
      }
    } finally {
      setSaving(false);
    }
  };

  const handleResetPassword = async () => {
    if (!editingUser) return;
    setResettingPwd(true);
    setFormError(null);
    try {
      const { data } = await apiClient.post<{ detail: string }>(
        `/users/${editingUser.nik}/reset-password/`
      );
      setBanner({ type: 'success', text: data.detail });
      setModalOpen(false);
    } catch {
      setFormError('Gagal me-reset password akun ini.');
    } finally {
      setResettingPwd(false);
    }
  };

  const handleToggleActive = async (u: UserRow) => {
    try {
      const { data } = await apiClient.delete<UserRow>(`/users/${u.nik}/`);
      setBanner({
        type: 'success',
        text: `Akun '${data.username}' berhasil ${data.is_active ? 'diaktifkan kembali' : 'dinonaktifkan'}.`,
      });
      await fetchAllData();
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setBanner({ type: 'error', text: detail || 'Gagal mengubah status akun.' });
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-5">
      {/* Header Halaman */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900 tracking-tight">Master Akun &amp; Hierarki</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Kelola akun pengguna, role akses, dan relasi atasan–bawahan ({users.length} akun terdaftar).
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-[#0066B3] hover:bg-[#005291] text-white text-xs font-bold uppercase tracking-wider shadow-xs transition cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          <span>Tambah Akun Baru</span>
        </button>
      </div>

      {/* Alert Banner */}
      {banner && (
        <div
          className={`p-3.5 rounded-xl border flex items-center justify-between text-xs font-semibold ${
            banner.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          <div className="flex items-center gap-2">
            {banner.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <ShieldAlert className="w-4 h-4 text-[#E31E24] shrink-0" />
            )}
            <span>{banner.text}</span>
          </div>
          <button type="button" onClick={() => setBanner(null)} className="cursor-pointer opacity-70 hover:opacity-100">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Filter & Pencarian */}
      <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-2xs flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Cari NIK, username, nama lengkap, atau kode cabang..."
            className="w-full pl-10 pr-3.5 py-2 rounded-lg border border-slate-300 text-xs focus:border-[#0066B3] focus:outline-hidden"
          />
        </div>

        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          className="px-3.5 py-2 rounded-lg border border-slate-300 text-xs bg-white focus:border-[#0066B3] focus:outline-hidden"
        >
          <option value="">Semua Role ({users.length})</option>
          {options.roles.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>

        {(searchQuery || roleFilter) && (
          <button
            type="button"
            onClick={() => {
              setSearchQuery('');
              setRoleFilter('');
            }}
            className="px-4 py-2 rounded-lg border border-slate-300 text-slate-600 text-xs font-bold uppercase tracking-wider hover:bg-slate-50 cursor-pointer"
          >
            Reset
          </button>
        )}
      </div>

      {/* Tabel Daftar Akun */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <th className="py-3.5 px-4">NIK (10 Digit)</th>
                <th className="py-3.5 px-4">Username &amp; Nama</th>
                <th className="py-3.5 px-4">Role</th>
                <th className="py-3.5 px-4">Atasan (Manager)</th>
                <th className="py-3.5 px-4">Cabang / Bawahan</th>
                <th className="py-3.5 px-4">Status</th>
                <th className="py-3.5 px-4 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-slate-400">
                    Memuat daftar akun...
                  </td>
                </tr>
              ) : filteredUsers.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-slate-400">
                    Tidak ada akun yang cocok dengan filter pencarian.
                  </td>
                </tr>
              ) : (
                filteredUsers.map((u) => (
                  <tr key={u.nik} className="hover:bg-sky-50/40 transition">
                    <td className="py-3 px-4 font-mono font-semibold text-slate-700">{u.nik}</td>
                    <td className="py-3 px-4">
                      <div className="font-bold text-slate-900">{u.username}</div>
                      <div className="text-[11px] text-slate-500">{u.full_name || '-'}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`inline-flex px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                          u.role === 'SUPERADMIN'
                            ? 'bg-red-100 text-[#E31E24]'
                            : u.role === 'ADMIN'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-sky-100 text-[#0066B3]'
                        }`}
                      >
                        {u.role}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-600">
                      {u.manager_username ? (
                        <span className="font-semibold text-slate-800">{u.manager_username}</span>
                      ) : (
                        <span className="text-slate-400">-</span>
                      )}
                    </td>
                    <td className="py-3 px-4 font-mono font-bold text-slate-700">
                      {u.role === 'LOCAM' ? (
                        <span className="text-[#0066B3] font-sans">
                          {u.assigned_branch_niks?.length || 0} Cabang
                        </span>
                      ) : u.role === 'HO' ? (
                        u.ho_assigned_branches && u.ho_assigned_branches.length > 0 ? (
                          <span className="text-[#0066B3] font-sans" title={u.ho_assigned_branches.join(', ')}>
                            {u.ho_assigned_branches.length} Cabang ({u.ho_assigned_branches.slice(0, 3).join(', ')}
                            {u.ho_assigned_branches.length > 3 ? '...' : ''})
                          </span>
                        ) : (
                          <span className="text-emerald-700 font-sans">Nasional (Semua)</span>
                        )
                      ) : (
                        u.kode_cabang || '-'
                      )}
                    </td>
                    <td className="py-3 px-4">
                      {u.is_active ? (
                        <span className="inline-flex items-center gap-1.5 font-semibold text-emerald-700">
                          <span className="w-2 h-2 rounded-full bg-emerald-500" /> Aktif
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1.5 font-semibold text-slate-400">
                          <span className="w-2 h-2 rounded-full bg-slate-300" /> Nonaktif
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right space-x-2 whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => openEditModal(u)}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold transition cursor-pointer"
                      >
                        <Pencil className="w-3 h-3" />
                        <span>Edit</span>
                      </button>

                      {u.nik !== currentUser.nik && (
                        <button
                          type="button"
                          onClick={() => handleToggleActive(u)}
                          className={`inline-flex items-center gap-1 px-2.5 py-1.5 rounded font-bold transition cursor-pointer ${
                            u.is_active
                              ? 'bg-red-50 hover:bg-red-100 text-[#E31E24]'
                              : 'bg-emerald-50 hover:bg-emerald-100 text-emerald-700'
                          }`}
                        >
                          <Power className="w-3 h-3" />
                          <span>{u.is_active ? 'Nonaktifkan' : 'Aktifkan'}</span>
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Modal Tambah / Edit Akun */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4 overflow-y-auto">
          <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-2xl overflow-hidden my-auto">
            <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <UserCheck className="w-5 h-5 text-[#0066B3]" />
                <div>
                  <h2 className="text-sm font-extrabold text-slate-900">
                    {editingUser ? `Edit Akun: ${editingUser.username} (${editingUser.nik})` : 'Tambah Akun Baru'}
                  </h2>
                  <p className="text-[11px] text-slate-500">
                    Hierarki komando: SM &rarr; RLM &rarr; LOCAM &rarr; CABANG
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveUser} className="p-6 space-y-4 max-h-[82vh] overflow-y-auto">
              {formError && (
                <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-semibold">
                  {formError}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">NIK / Account ID (10 Digit) *</label>
                  <input
                    type="number"
                    required
                    disabled={Boolean(editingUser)}
                    value={nik}
                    onChange={(e) => setNik(e.target.value)}
                    placeholder="Contoh: 2000001697"
                    className="w-full rounded-lg border border-slate-300 disabled:bg-slate-100 disabled:text-slate-500 px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Username / Inisial *</label>
                  <input
                    type="text"
                    required
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="Contoh: RTG / BDG"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Nama Lengkap</label>
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Nama Lengkap Personel / Cabang"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Email</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="nama@indomaret.co.id"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Jabatan / Role *</label>
                  <select
                    value={role}
                    onChange={(e) => handleRoleChange(e.target.value as UserRole)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  >
                    {options.roles.map((r) => (
                      <option key={r.value} value={r.value}>
                        {r.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Atasan Langsung (Manager)</label>
                  <select
                    value={manager}
                    disabled={!EXPECTED_MANAGER_ROLE[role]}
                    onChange={(e) => setManager(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white disabled:bg-slate-100 disabled:text-slate-400 px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  >
                    <option value="">
                      {EXPECTED_MANAGER_ROLE[role]
                        ? `— Pilih Atasan (${EXPECTED_MANAGER_ROLE[role]}) —`
                        : '— Tidak Memiliki Atasan Struktural —'}
                    </option>
                    {filteredManagers.map((m) => (
                      <option key={m.nik} value={m.nik}>
                        [{m.role}] {m.username} — {m.full_name || m.nik}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {/* Kode Cabang (Khusus Role CABANG) */}
              {role === 'CABANG' && (
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Kode Cabang (Master Toko) *</label>
                  <select
                    required
                    value={kodeCabang}
                    onChange={(e) => setKodeCabang(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  >
                    <option value="">— Pilih Kode Cabang —</option>
                    {options.branches.map((b) => (
                      <option key={b.branch_id} value={b.branch_id}>
                        {b.branch_id} — {b.name} {b.region ? `(${b.region})` : ''}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {/* Panel Multi-Assign Cabang (Khusus Role HO) */}
              {role === 'HO' && (
                <div className="rounded-xl border border-amber-300 bg-amber-50/50 p-4 space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <h3 className="text-xs font-extrabold uppercase tracking-wider text-amber-900">
                        Scope Cabang Head Office (HO)
                      </h3>
                      <p className="text-[11px] text-slate-600">
                        Kosongkan (0 terpilih) untuk akses <strong>Nasional (Seluruh Cabang)</strong>, atau pilih cabang tertentu untuk mengunci akses HO.
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {hoAssignedBranches.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setHoAssignedBranches([])}
                          className="px-2 py-1 rounded border border-amber-300 bg-white text-[10px] font-bold text-amber-800 hover:bg-amber-100 cursor-pointer"
                        >
                          Reset Nasional
                        </button>
                      )}
                      <span className="px-2.5 py-1 rounded-full bg-amber-600 text-white text-[11px] font-bold">
                        {hoAssignedBranches.length === 0 ? 'Nasional' : `${hoAssignedBranches.length} Cabang`}
                      </span>
                    </div>
                  </div>

                  <input
                    type="text"
                    value={branchSearch}
                    onChange={(e) => setBranchSearch(e.target.value)}
                    placeholder="Cari kode cabang, nama cabang, atau region..."
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  />

                  <div className="max-h-44 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 gap-1.5 bg-white p-2.5 rounded-lg border border-slate-200">
                    {filteredMasterBranches.map((br) => {
                      const checked = hoAssignedBranches.includes(br.branch_id);
                      return (
                        <label
                          key={br.branch_id}
                          className={`flex items-start gap-2 px-2 py-1.5 rounded text-xs cursor-pointer border ${
                            checked
                              ? 'bg-amber-100/70 border-amber-400 font-semibold text-slate-900'
                              : 'border-transparent hover:bg-slate-50 text-slate-700'
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() => toggleHoBranchSelection(br.branch_id)}
                            className="mt-0.5 rounded border-slate-300 text-amber-600"
                          />
                          <span className="leading-snug">
                            <span className="font-bold">{br.branch_id}</span> — {br.name}{' '}
                            {br.region && <span className="text-[10px] text-slate-400">({br.region})</span>}
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Panel Multi-Assign Cabang (Khusus Role LOCAM) */}
              {role === 'LOCAM' && (
                <div className="rounded-xl border border-[#0066B3]/30 bg-[#0066B3]/5 p-4 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3]">
                        Assign Banyak Cabang (LOCAM)
                      </h3>
                      <p className="text-[11px] text-slate-600">
                        Centang cabang yang dibawahi LOCAM ini.
                      </p>
                    </div>
                    <span className="px-2.5 py-1 rounded-full bg-[#0066B3] text-white text-[11px] font-bold">
                      {assignedBranches.length} Terpilih
                    </span>
                  </div>

                  <input
                    type="text"
                    value={branchSearch}
                    onChange={(e) => setBranchSearch(e.target.value)}
                    placeholder="Cari kode cabang atau nama cabang..."
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-[#0066B3] focus:outline-hidden"
                  />

                  <div className="max-h-44 overflow-y-auto grid grid-cols-1 sm:grid-cols-2 gap-1.5 bg-white p-2.5 rounded-lg border border-slate-200">
                    {filteredCabangAccounts.map((cb) => {
                      const checked = assignedBranches.includes(cb.nik);
                      return (
                        <label
                          key={cb.nik}
                          className={`flex items-start gap-2 px-2 py-1.5 rounded text-xs cursor-pointer border ${
                            checked
                              ? 'bg-[#0066B3]/10 border-[#0066B3]/30 font-semibold text-slate-900'
                              : 'border-transparent hover:bg-slate-50 text-slate-700'
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() => toggleBranchSelection(cb.nik)}
                            className="mt-0.5 rounded border-slate-300 text-[#0066B3]"
                          />
                          <span className="leading-snug">
                            <span className="font-bold">{cb.kode_cabang}</span> — {cb.full_name}{' '}
                            <span className="text-[10px] text-slate-400">
                              ({cb.manager_username ? `LOCAM: ${cb.manager_username}` : 'Belum di-assign'})
                            </span>
                          </span>
                        </label>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Password: Input Default saat Create, atau Tombol RESET PASSWORD saat Edit */}
              {!editingUser ? (
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Password Awal *</label>
                  <input
                    type="text"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs font-mono focus:border-[#0066B3] focus:outline-hidden"
                  />
                  <p className="text-[11px] text-slate-400 mt-1">Default: LocIntel@2026</p>
                </div>
              ) : (
                <div className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                  <div>
                    <p className="text-xs font-bold text-slate-800">Reset Password Akun</p>
                    <p className="text-[11px] text-slate-600">
                      Set ulang password akun ini menjadi default:{' '}
                      <code className="px-1.5 py-0.5 rounded bg-white border border-amber-300 font-bold text-slate-900">
                        LocIntel@2026
                      </code>
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={resettingPwd}
                    onClick={handleResetPassword}
                    className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#E31E24] hover:bg-red-700 disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider shadow-xs transition cursor-pointer shrink-0"
                  >
                    <KeyRound className="w-3.5 h-3.5" />
                    <span>{resettingPwd ? 'Mereset...' : 'RESET PASSWORD'}</span>
                  </button>
                </div>
              )}

              {/* Status Aktif */}
              <div className="flex items-center gap-2 pt-2 border-t border-slate-100">
                <input
                  id="modal-is-active"
                  type="checkbox"
                  checked={isActive}
                  onChange={(e) => setIsActive(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-[#0066B3]"
                />
                <label htmlFor="modal-is-active" className="text-xs font-semibold text-slate-700 cursor-pointer">
                  Akun Aktif (Dapat melakukan login ke sistem)
                </label>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold text-slate-600 hover:bg-slate-50 cursor-pointer"
                >
                  Batal
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-5 py-2 rounded-lg bg-[#0066B3] hover:bg-[#005291] disabled:opacity-60 text-white text-xs font-bold uppercase tracking-wider transition cursor-pointer"
                >
                  {saving ? 'Menyimpan...' : editingUser ? 'Perbarui Akun' : 'Simpan Akun'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
