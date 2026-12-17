import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Loader2,
  RotateCcw,
  UploadCloud,
} from 'lucide-react';
import apiClient from '../../../api/client';
import type { StoreEditChangedField, StoreEditRequestDetail } from '../../../types/storeEditWorkflow';

const formatDisplayVal = (val: unknown): string => {
  if (val === null || val === undefined || val === '') return '—';
  if (typeof val === 'boolean') return val ? 'TRUE' : 'FALSE';
  return String(val);
};

export const ApprovalEditDetailReviewPage: React.FC = () => {
  const { requestId } = useParams<{ requestId: string }>();
  const navigate = useNavigate();

  const [detail, setDetail] = useState<StoreEditRequestDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [acting, setActing] = useState<'publish' | 'revert' | null>(null);
  const [showOnlyChanged, setShowOnlyChanged] = useState<boolean>(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  useEffect(() => {
    const loadDetail = async () => {
      if (!requestId) return;
      setLoading(true);
      setFeedback(null);
      try {
        const { data } = await apiClient.get<StoreEditRequestDetail>(
          `/admin/master-toko/store-edit-requests/${requestId}/`
        );
        setDetail(data);
      } catch (err: unknown) {
        const msg =
          (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
          `Gagal memuat detail request #${requestId}.`;
        setFeedback({ type: 'error', message: msg });
      } finally {
        setLoading(false);
      }
    };
    void loadDetail();
  }, [requestId]);

  const handlePublish = async () => {
    if (!detail) return;
    const confirmed = window.confirm(
      `Publish perubahan toko ${detail.kdtk} (${detail.changed_fields.length} field berubah) ke database Master Toko produksi?`
    );
    if (!confirmed) return;

    setActing('publish');
    setFeedback(null);
    try {
      await apiClient.post(`/admin/master-toko/store-edit-requests/${detail.id}/publish/`);
      navigate('/master-toko/admin/approval', { replace: true });
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Gagal mem-publish perubahan ke Master Toko.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setActing(null);
    }
  };

  const handleRevert = async () => {
    if (!detail) return;
    const reason = window.prompt(
      `Batalkan (Revert) draft perubahan toko ${detail.kdtk}? Masukkan alasan (opsional):`,
      ''
    );
    if (reason === null) return;

    setActing('revert');
    setFeedback(null);
    try {
      await apiClient.post(`/admin/master-toko/store-edit-requests/${detail.id}/revert/`, { reason });
      navigate('/master-toko/admin/approval', { replace: true });
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Gagal me-revert draft perubahan.';
      setFeedback({ type: 'error', message: msg });
    } finally {
      setActing(null);
    }
  };

  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-16 text-center text-xs text-slate-500 flex flex-col items-center gap-2">
        <Loader2 className="w-6 h-6 animate-spin text-[#0066B3]" />
        <span>Memuat inspeksi diff Request #{requestId}...</span>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="space-y-4">
        <button
          type="button"
          onClick={() => navigate('/master-toko/admin/approval')}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-200 bg-white text-xs font-bold text-slate-700 cursor-pointer"
        >
          <ArrowLeft className="w-4 h-4" /> Kembali ke Approval Edit Toko
        </button>
        {feedback && (
          <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
            {feedback.message}
          </div>
        )}
      </div>
    );
  }

  const isActionable = detail.status === 'EDITED';
  const changedMap = new Map<string, StoreEditChangedField>();
  for (const ch of detail.changed_fields || []) {
    changedMap.set(`${ch.section}.${ch.field}`, ch);
  }

  const renderSection = (title: string, sectionKey: 'location' | 'profile') => {
    const beforeSec = (detail.before_snapshot?.[sectionKey] || {}) as Record<string, unknown>;
    const draftSec = (detail.draft_payload?.[sectionKey] || {}) as Record<string, unknown>;
    const allKeys = Array.from(new Set([...Object.keys(beforeSec), ...Object.keys(draftSec)])).sort();
    const visibleKeys = showOnlyChanged
      ? allKeys.filter((k) => changedMap.has(`${sectionKey}.${k}`))
      : allKeys;

    if (visibleKeys.length === 0) return null;

    return (
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-4">
        <h2 className="text-xs font-extrabold uppercase tracking-wider text-[#0066B3] border-b border-slate-100 pb-2.5">
          {title}
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
          {visibleKeys.map((field) => {
            const diff = changedMap.get(`${sectionKey}.${field}`);
            const currentVal = diff ? diff.after : beforeSec[field];

            return (
              <div key={`${sectionKey}.${field}`} className="space-y-1">
                <label className="block font-bold text-slate-600">{field}</label>
                <div
                  className={`px-3 py-2 rounded-lg border font-mono text-xs break-words ${
                    diff
                      ? 'bg-amber-50 border-amber-400 ring-1 ring-amber-300 text-amber-950 font-bold'
                      : 'bg-slate-50 border-slate-200 text-slate-700'
                  }`}
                >
                  {formatDisplayVal(currentVal)}
                </div>
                {diff && (
                  <p className="text-[11px] text-amber-800 font-medium">
                    Nilai sebelumnya: <span className="font-mono">{formatDisplayVal(diff.before)}</span>
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-5 pb-20">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => navigate('/master-toko/admin/approval')}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-bold text-slate-700 cursor-pointer transition"
        >
          <ArrowLeft className="w-4 h-4" /> Kembali ke Approval Edit Toko
        </button>

        <span
          className={`px-3 py-1 rounded-full text-[11px] font-bold border ${
            detail.status === 'EDITED'
              ? 'bg-sky-50 text-[#0066B3] border-sky-200'
              : detail.status === 'PUBLISHED'
                ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                : 'bg-slate-100 text-slate-700 border-slate-200'
          }`}
        >
          Request #{detail.id} • {detail.status} (Read-Only)
        </span>
      </div>

      {/* Summary Banner */}
      <div className="bg-amber-50 border border-amber-300 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs text-amber-950">
          <p className="font-extrabold text-sm">
            {detail.kdtk} — {detail.store_name || '-'} (Cabang {detail.branch_id})
          </p>
          <p className="mt-0.5">
            Terdapat <strong>{detail.changed_fields?.length || 0} field</strong> yang diubah oleh{' '}
            <strong>{detail.requested_by_name || detail.requested_by_nik}</strong>.
          </p>
        </div>

        <label className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-white border border-amber-300 text-xs font-bold text-amber-900 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={showOnlyChanged}
            onChange={(e) => setShowOnlyChanged(e.target.checked)}
            className="w-4 h-4 rounded border-amber-400 text-[#0066B3]"
          />
          Tampilkan Hanya Field yang Berubah
        </label>
      </div>

      {feedback && (
        <div
          className={`p-3.5 rounded-xl border flex items-start gap-2.5 text-xs font-medium ${
            feedback.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-600 mt-0.5" />
          ) : (
            <AlertCircle className="w-4 h-4 shrink-0 text-[#E31E24] mt-0.5" />
          )}
          <span>{feedback.message}</span>
        </div>
      )}

      {renderSection('1. Lokasi & Status Operasional (store_location)', 'location')}
      {renderSection('2. Profil & Target Toko (store_profile)', 'profile')}

      {/* Sticky Bottom Action Bar (hanya saat status EDITED) */}
      {isActionable && (
        <div className="sticky bottom-0 z-20 bg-white/95 backdrop-blur-xs border border-slate-200 rounded-xl p-4 shadow-lg flex flex-wrap items-center justify-end gap-3">
          <button
            type="button"
            disabled={acting !== null}
            onClick={() => void handleRevert()}
            className="px-5 py-2.5 rounded-lg border border-red-300 bg-white hover:bg-red-50 disabled:opacity-50 text-red-700 text-xs font-extrabold uppercase tracking-wider inline-flex items-center gap-2 cursor-pointer transition"
          >
            {acting === 'revert' ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RotateCcw className="w-4 h-4" />
            )}
            Revert
          </button>

          <button
            type="button"
            disabled={acting !== null}
            onClick={() => void handlePublish()}
            className="px-6 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-extrabold uppercase tracking-wider inline-flex items-center gap-2 shadow-sm cursor-pointer transition"
          >
            {acting === 'publish' ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <UploadCloud className="w-4 h-4" />
            )}
            Publish
          </button>
        </div>
      )}
    </div>
  );
};
