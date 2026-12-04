export type UserRole = 'SUPERADMIN' | 'ADMIN' | 'HO' | 'SM' | 'RLM' | 'LOCAM' | 'CABANG';

export interface UserProfile {
  nik: number;
  username: string;
  full_name: string;
  email: string;
  role: UserRole;
  role_display: string;
  manager: number | null;
  manager_username: string | null;
  manager_name: string | null;
  kode_cabang: string | null;
  assigned_branches?: string[];
  abilities: Record<string, unknown>;
  is_active: boolean;
  is_superadmin: boolean;
  is_admin: boolean;
  is_viewer: boolean;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: UserProfile;
}
