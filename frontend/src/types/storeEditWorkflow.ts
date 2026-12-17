export type StoreEditRequestStatus =
  | 'REQUESTED'
  | 'ALLOWED'
  | 'EDITED'
  | 'PUBLISHED'
  | 'REJECTED'
  | 'REVERTED';

export interface StoreEditChangedField {
  section: 'location' | 'profile' | string;
  field: string;
  before: string | number | boolean | null;
  after: string | number | boolean | null;
}

export interface StoreEditRequestItem {
  id: number;
  kdtk: string;
  loc_id: string | null;
  store_name: string | null;
  branch_id: string;
  requester_role: string;
  requested_by_nik: number;
  requested_by_name: string | null;
  requested_at: string;
  status: StoreEditRequestStatus;
  changed_fields_count: number;
  reviewed_by_nik: number | null;
  reviewed_by_name: string | null;
  reviewed_at: string | null;
  submitted_at: string | null;
  published_by_nik: number | null;
  published_by_name: string | null;
  published_at: string | null;
  rejection_reason: string | null;
  updated_at: string;
}

export interface StoreEditRequestDetail extends StoreEditRequestItem {
  before_snapshot: {
    location?: Record<string, unknown>;
    profile?: Record<string, unknown>;
  } | null;
  draft_payload: {
    location?: Record<string, unknown>;
    profile?: Record<string, unknown>;
  } | null;
  changed_fields: StoreEditChangedField[];
}

export interface StoreEditDraftSubmitPayload {
  location: {
    branch_id: string;
    status: string;
    province: string | null;
    regency: string | null;
    district: string | null;
    village: string | null;
  };
  profile: {
    store_name: string;
    is_current: boolean;
    store_format: string | null;
    store_type: string | null;
    class: string | null;
    subclass: string | null;
    domain: string | null;
    subdomain: string | null;
    socioclass: string | null;
    dc: string | null;
    spdrab: number | null;
    spdrab_dry: number | null;
    spdrab_coffee: number | null;
    spdrab_noncoffee: number | null;
    tglbuka: string | null;
    tglpkm: string | null;
    tgltutup: string | null;
    modis: number | null;
    cooler: number | null;
  };
}
