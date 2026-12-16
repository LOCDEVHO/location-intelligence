export interface ResumePerformanceItem {
  id: number;
  periode: string;
  periode_display: string;
  perf: string;
  updated_by_id: number | null;
  updated_by_name: string | null;
  updated_at: string;
}

export interface BranchOption {
  branch_id: string;
  name: string;
  region: string;
}

export interface AdminStoreSearchItem {
  kdtk: string;
  loc_id: string;
  store_name: string;
  branch_id: string;
  branch_name: string;
  region: string;
  status: string;
  is_current: boolean;
  store_format: string | null;
  store_type: string | null;
}

export interface AdminStoreContext {
  kdtk: string;
  loc_id: string;
  predecessor: string | null;
  is_current: boolean;
  region: string;
  sm: string;
  rlm: string;
  locam: string;
  branch_id: string;
  branch_name: string;
  updated_at: string | null;
  updated_by_id: number | null;
  updated_by_name: string | null;
}

export interface AdminStoreLocationForm {
  branch_id: string;
  status: 'ACTIVE' | 'INACTIVE' | 'CLOSED' | string;
  province: string;
  regency: string;
  district: string;
  village: string;
}

export interface AdminStoreProfileForm {
  store_name: string;
  is_current: boolean;
  store_format: string;
  store_type: string;
  class: string;
  subclass: string;
  domain: string;
  subdomain: string;
  socioclass: string;
  dc: string;
  spdrab: number | string | null;
  spdrab_dry: number | string | null;
  spdrab_coffee: number | string | null;
  spdrab_noncoffee: number | string | null;
  tglbuka: string | null;
  tglpkm: string | null;
  tgltutup: string | null;
  modis: number | string | null;
  cooler: number | string | null;
}

export interface AdminStoreLeaseItem {
  kdtk: string;
  periode_sewa: string;
  estimasi_opsi: string | null;
  estimasi_jatuh_tempo_opsi: string | null;
  total_investasi_pph_ppn: number | null;
  ppn: number | null;
  total_investasi_pph: number | null;
  ebitda_investasi: number | null;
  payback: number | null;
  nilai_sipil: number | null;
  jenis_bangunan: string;
  sewa_per_tahun: number | null;
  sewa_murah: number | null;
  sewa_wajar: number | null;
  sewa_mahal: number | null;
  sipil_murah: number | null;
  sipil_wajar: number | null;
  sipil_mahal: number | null;
  kepemilikan: string;
  is_current: boolean;
}

export interface AdminStoreLeaseOptions {
  jenis_bangunan: string[];
  kepemilikan: string[];
}

export interface AdminStoreDetailResponse {
  detail?: string;
  context: AdminStoreContext;
  location: AdminStoreLocationForm;
  profile: AdminStoreProfileForm;
  leases?: AdminStoreLeaseItem[];
  lease_options?: AdminStoreLeaseOptions;
  branches: BranchOption[];
}

export interface CsvUploadStats {
  periode: string;
  processed_rows: number;
  duplicates_removed: number;
  affected_rows: number;
  updated_columns: string[];
}
