export interface PaginationMeta {
  page: number;
  page_size: number;
  total_count: number;
  total_pages: number;
}

export interface GrandMapItem {
  kode_gm: string;
  locam: string | null;
  cab: string | null;
  nama_grand_map: string;
  kota_kab: string | null;
  kecamatan: string | null;
  desa_kelurahan: string | null;
  koordinat: string | null;
  domain: string | null;
  perijinan: string | null;
  epipoint: string | null;
  coding: string | null;
  revisi_coding: string | null;
  evaluasi_am_ho: string | null;
  keterangan_am_dari_ho: string | null;
  keterangan_am_cabang: string | null;
  on_am_off_am: string | null;
  progress: string | null;
  on_off_gm: string | null;
  nama_ulok: string | null;
  r_f: string | null;
  bentuk_lahan: string | null;
  koordinat_ulok: string | null;
  jarak_m: string | null;
  kdtk: string | null;
  nama_toko: string | null;
  manager: string | null;
  supervisor: string | null;
  surveyor_finder: string | null;
  surveyor_finder_2: string | null;
  updated_at: string;
}

export interface BankUlokItem {
  id: number;
  kode_ulok: string | null;
  kode_gm: string | null;
  cab: string | null;
  locam: string | null;
  nama_ulok: string;
  r_f: string | null;
  bentuk_lahan: string | null;
  luas_tanah_m2: string | null;
  luas_bangunan_m2: string | null;
  lebar_toko_m: string | null;
  koordinat: string | null;
  jarak_gm_m: string | null;
  status_ulok: string | null;
  keterangan: string | null;
  updated_at: string;
}

export interface EbtItem {
  id: number;
  kode_ulok: string | null;
  kode_gm: string | null;
  kode_toko: string | null;
  nama_toko: string;
  reg: string | null;
  loc_sm: string | null;
  rlm: string | null;
  locam: string | null;
  kode_dc: string | null;
  cab: string | null;
  r_f: string | null;
  type_toko: string | null;
  modul_coffee: string | null;
  lokasi_corporate: string | null;
  bentuk_bangunan: string | null;
  provinsi: string | null;
  kab_kota: string | null;
  nama_kota_kab: string | null;
  kec: string | null;
  kel: string | null;
  koordinat_lokasi: string | null;
  domain: string | null;
  ilc: string | null;
  investasi: string | null;
  spd: string | null;
  std: number | null;
  apc: string | null;
  margin: string | null;
  coding: string | null;
  spl: string | null;
  legalitas: string | null;
  pra_proposal: string | null;
  progres_proposal: string | null;
  tahapan: string | null;
  bulan_go: string | null;
  tahun: number | null;
  tgl_dapat_ulok: string | null;
  tgl_estimasi_go: string | null;
  tgl_realisasi_go: string | null;
  on_off_gm: string | null;
  keterangan: string | null;
  nama_svy_finder_1: string | null;
  nama_spv_finder: string | null;
  nama_analis_sewa_1: string | null;
  nama_manager: string | null;
  updated_at: string;
}

export interface SyncBatchLogItem {
  id: number;
  started_at: string;
  finished_at: string | null;
  triggered_by: string;
  schedule_mode: string;
  status: 'success' | 'partial' | 'failed' | string;
  gm_upserted: number;
  gm_skipped: number;
  ulok_upserted: number;
  ulok_skipped: number;
  ebt_upserted: number;
  ebt_skipped: number;
  notes: string | null;
}

export interface SyncOverviewResponse {
  summary: {
    gm_count: number;
    bank_ulok_count: number;
    ebt_count: number;
    bank_ulok_configured: boolean;
    last_sync_at: string | null;
    last_sync_status: string | null;
    last_sync_notes: string | null;
    is_syncing?: boolean;
    active_target?: string | null;
    last_sync_error?: string | null;
  };
  logs: SyncBatchLogItem[];
}
