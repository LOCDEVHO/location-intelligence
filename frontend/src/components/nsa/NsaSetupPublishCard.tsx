import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Check, CheckCircle2, ChevronDown, X } from 'lucide-react';
import apiClient from '../../api/client';

export interface EvalPeriodOption {
  value: string;
  label: string;
}

interface Props {
  bulanGoOptions: string[];
  spdMonthlyOptions: string[];
  spdWeeklyOptions: string[];
  pnlOptions: string[];
  evaluationOptions?: EvalPeriodOption[];
  onPublished?: () => void;
}

interface MultiSelectDropdownProps {
  label: string;
  placeholder: string;
  options: string[];
  selected: string[];
  onChange: (next: string[]) => void;
  formatLabel?: (val: string) => string;
}

interface PublishSuccessModalData {
  bulanGoLabels: string[];
  evalLabel: string;
  spdMonthlyLabel: string;
  pnlLabel: string;
  weeklyList: string[];
}

const formatMonthShort = (isoDate: string) => {
  if (!isoDate) return '-';
  const dt = new Date(`${isoDate.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(dt.getTime())) return isoDate;
  return dt.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
};

const formatEvalDisplay = (rawValue: string, fallbackLabel?: string): string => {
  if (!rawValue) return '-';
  const match = rawValue.match(/^(\d{4}-\d{2}-\d{2})\((monthly|weekly)\)$/i);
  if (!match) return fallbackLabel || rawValue;

  const isoDate = match[1];
  const mode = match[2].toLowerCase();
  const dt = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(dt.getTime())) return fallbackLabel || rawValue;

  const monthYear = dt.toLocaleDateString('en-US', { month: 'short', year: 'numeric' }).toUpperCase();
  if (mode === 'monthly') {
    return `CUT OFF ${monthYear}`;
  }
  const weekOfMonth = Math.ceil(dt.getDate() / 7);
  return `${monthYear} W${weekOfMonth}`;
};

const MultiSelectDropdown: React.FC<MultiSelectDropdownProps> = ({
  label,
  placeholder,
  options,
  selected,
  onChange,
  formatLabel = (v) => v,
}) => {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleOutside = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  const toggleItem = (val: string) => {
    onChange(
      selected.includes(val) ? selected.filter((item) => item !== val) : [...selected, val]
    );
  };

  return (
    <div ref={wrapRef} className="w-full space-y-1 relative">
      <div className="flex items-center justify-between">
        <label className="block text-xs font-bold text-slate-700">{label}</label>
        {selected.length > 0 && (
          <button
            type="button"
            onClick={() => onChange([])}
            className="text-[10px] font-semibold text-slate-400 hover:text-red-600 cursor-pointer"
          >
            Reset ({selected.length})
          </button>
        )}
      </div>

      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-left flex items-center justify-between gap-2 hover:border-slate-400 focus:outline-none focus:ring-2 focus:ring-brand-blue cursor-pointer"
      >
        <span className={`truncate ${selected.length === 0 ? 'text-slate-400' : 'text-slate-800 font-semibold'}`}>
          {selected.length === 0
            ? placeholder
            : selected.length === 1
            ? formatLabel(selected[0])
            : `${selected.length} dipilih (${selected.slice(0, 2).map(formatLabel).join(', ')}${
                selected.length > 2 ? ', ...' : ''
              })`}
        </span>
        <ChevronDown className={`w-3.5 h-3.5 text-slate-500 shrink-0 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      {open && (
        <div className="absolute z-30 left-0 right-0 mt-1 max-h-52 overflow-y-auto rounded-lg border border-slate-200 bg-white shadow-lg py-1">
          {options.length === 0 ? (
            <div className="px-3 py-2 text-xs text-slate-400">Tidak ada opsi tersedia</div>
          ) : (
            options.map((opt) => {
              const checked = selected.includes(opt);
              return (
                <button
                  key={opt}
                  type="button"
                  onClick={() => toggleItem(opt)}
                  className={`w-full px-3 py-1.5 text-xs flex items-center justify-between gap-2 text-left transition cursor-pointer ${
                    checked ? 'bg-sky-50/80 text-brand-blue font-bold' : 'text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <span>{formatLabel(opt)}</span>
                  <span
                    className={`w-4 h-4 rounded flex items-center justify-center border ${
                      checked
                        ? 'bg-brand-blue border-brand-blue text-white'
                        : 'border-slate-300 bg-white'
                    }`}
                  >
                    {checked && <Check className="w-3 h-3" />}
                  </span>
                </button>
              );
            })
          )}
        </div>
      )}
    </div>
  );
};

export const NsaSetupPublishCard: React.FC<Props> = ({
  bulanGoOptions,
  spdMonthlyOptions,
  spdWeeklyOptions,
  pnlOptions,
  evaluationOptions = [],
  onPublished,
}) => {
  const [bulanGoList, setBulanGoList] = useState<string[]>([]);
  const [spdWeeklyList, setSpdWeeklyList] = useState<string[]>([]);
  const [spdMonthly, setSpdMonthly] = useState('');
  const [periodePnl, setPeriodePnl] = useState('');
  const [periodeEvaluasi, setPeriodeEvaluasi] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; msg: string } | null>(null);
  const [successModal, setSuccessModal] = useState<PublishSuccessModalData | null>(null);

  const mergedEvalList = useMemo<EvalPeriodOption[]>(() => {
    if (evaluationOptions.length > 0) {
      return evaluationOptions.map((opt) => ({
        value: opt.value,
        label: formatEvalDisplay(opt.value, opt.label),
      }));
    }
    const map = new Map<string, EvalPeriodOption>();
    for (const m of spdMonthlyOptions) {
      if (m) {
        const val = `${m}(monthly)`;
        map.set(`${m}|monthly`, { value: val, label: formatEvalDisplay(val) });
      }
    }
    for (const w of spdWeeklyOptions) {
      if (w) {
        const val = `${w}(weekly)`;
        map.set(`${w}|weekly`, { value: val, label: formatEvalDisplay(val) });
      }
    }
    return Array.from(map.values()).sort((a, b) => b.value.localeCompare(a.value));
  }, [evaluationOptions, spdMonthlyOptions, spdWeeklyOptions]);

  useEffect(() => {
    if (bulanGoList.length === 0 && bulanGoOptions.length) {
      setBulanGoList([bulanGoOptions[0]]);
    }
  }, [bulanGoList.length, bulanGoOptions]);

  useEffect(() => {
    if (!spdMonthly && spdMonthlyOptions.length) setSpdMonthly(spdMonthlyOptions[0]);
  }, [spdMonthly, spdMonthlyOptions]);

  useEffect(() => {
    if (spdWeeklyList.length === 0 && spdWeeklyOptions.length) {
      setSpdWeeklyList([spdWeeklyOptions[0]]);
    }
  }, [spdWeeklyList.length, spdWeeklyOptions]);

  useEffect(() => {
    if (!periodePnl && pnlOptions.length) setPeriodePnl(pnlOptions[0]);
  }, [periodePnl, pnlOptions]);

  useEffect(() => {
    if (!periodeEvaluasi && mergedEvalList.length) {
      const latestWeekly = spdWeeklyList[0];
      const candidate =
        (latestWeekly &&
          mergedEvalList.find((x) => x.value.startsWith(latestWeekly))?.value) ||
        (spdMonthly &&
          mergedEvalList.find((x) => x.value.startsWith(spdMonthly))?.value) ||
        mergedEvalList[0].value;
      setPeriodeEvaluasi(candidate);
    }
  }, [mergedEvalList, periodeEvaluasi, spdMonthly, spdWeeklyList]);

  const selectedEvalLabel = useMemo(() => {
    if (!periodeEvaluasi) return '-';
    return (
      mergedEvalList.find((o) => o.value === periodeEvaluasi)?.label ||
      formatEvalDisplay(periodeEvaluasi)
    );
  }, [mergedEvalList, periodeEvaluasi]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    if (bulanGoList.length === 0 || !spdMonthly || !periodePnl || !periodeEvaluasi) {
      setFeedback({
        type: 'err',
        msg: 'Pilih minimal 1 Bulan GO, serta Periode SPD Monthly, Periode PNL, dan Periode Evaluasi.',
      });
      return;
    }

    const sortedWeekly = [...spdWeeklyList].sort((a, b) => b.localeCompare(a));

    setSubmitting(true);
    try {
      await apiClient.post(
        '/reports/nsa/sessions/',
        {
          bulan_go_list: bulanGoList,
          periode_spd_monthly: spdMonthly,
          periode_spd_weekly: sortedWeekly[0] || null,
          periode_spd_weekly_list: sortedWeekly,
          periode_pnl: periodePnl,
          periode_evaluasi: periodeEvaluasi,
        },
        { timeout: 250000 }
      );
      setFeedback({
        type: 'ok',
        msg: `Sesi dipublikasikan (${bulanGoList.length} Bulan GO) dengan Periode Evaluasi ${selectedEvalLabel}.`,
      });
      setSuccessModal({
        bulanGoLabels: bulanGoList.map(formatMonthShort),
        evalLabel: selectedEvalLabel,
        spdMonthlyLabel: `${formatMonthShort(spdMonthly)} (${spdMonthly})`,
        pnlLabel: `${formatMonthShort(periodePnl)} (${periodePnl})`,
        weeklyList: sortedWeekly,
      });
      onPublished?.();
    } catch (err: any) {
      setFeedback({
        type: 'err',
        msg: err?.response?.data?.detail || 'Gagal mempublikasikan sesi.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-4 md:p-5 space-y-4">
        <div>
          <h2 className="text-sm md:text-base font-extrabold text-slate-900">
            Setup &amp; Publish Periode Evaluasi
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Bulan GO dan Periode SPD Weekly dapat dipilih lebih dari satu; Periode SPD Monthly, PNL, dan Evaluasi dipilih tunggal.
          </p>
        </div>

        {feedback && (
          <div
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold border ${
              feedback.type === 'ok'
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-red-50 border-red-200 text-red-700'
            }`}
          >
            {feedback.msg}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-3.5 items-start">
          <MultiSelectDropdown
            label="Bulan GO"
            placeholder="-- Pilih Bulan GO --"
            options={bulanGoOptions}
            selected={bulanGoList}
            onChange={setBulanGoList}
            formatLabel={formatMonthShort}
          />

          <div className="w-full space-y-1">
            <label htmlFor="eval-select" className="block text-xs font-bold text-slate-700">
              Periode Evaluasi
            </label>
            <select
              id="eval-select"
              value={periodeEvaluasi}
              onChange={(e) => setPeriodeEvaluasi(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold"
            >
              <option value="">-- Pilih --</option>
              {mergedEvalList.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="w-full space-y-1">
            <label htmlFor="spd-m-select" className="block text-xs font-bold text-slate-700">
              Periode SPD Monthly
            </label>
            <select
              id="spd-m-select"
              value={spdMonthly}
              onChange={(e) => setSpdMonthly(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="">-- Pilih --</option>
              {spdMonthlyOptions.map((m) => (
                <option key={m} value={m}>
                  {formatMonthShort(m)} ({m})
                </option>
              ))}
            </select>
          </div>

          <div className="w-full space-y-1">
            <label htmlFor="pnl-select" className="block text-xs font-bold text-slate-700">
              Periode PNL
            </label>
            <select
              id="pnl-select"
              value={periodePnl}
              onChange={(e) => setPeriodePnl(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="">-- Pilih --</option>
              {pnlOptions.map((p) => (
                <option key={p} value={p}>
                  {formatMonthShort(p)} ({p})
                </option>
              ))}
            </select>
          </div>

          <MultiSelectDropdown
            label="Periode SPD Weekly"
            placeholder="-- Pilih Tanggal Weekly --"
            options={spdWeeklyOptions}
            selected={spdWeeklyList}
            onChange={setSpdWeeklyList}
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="px-5 py-2 rounded-lg text-xs font-extrabold tracking-wider bg-brand-blue text-white hover:opacity-95 disabled:opacity-50 cursor-pointer"
          >
            {submitting ? 'PROSES...' : 'PUBLISH'}
          </button>
        </div>

        <div className="border-t border-slate-200 pt-3.5 space-y-2 text-xs">
          <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
            <span className="w-44 shrink-0 font-bold text-slate-600 uppercase tracking-wide text-[11px]">
              Bulan GO
            </span>
            <div className="flex flex-wrap gap-1.5">
              {bulanGoList.length === 0 ? (
                <span className="text-slate-400">-</span>
              ) : (
                bulanGoList.map((val) => (
                  <span
                    key={val}
                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-50 text-brand-blue border border-sky-200 text-[11px] font-bold"
                  >
                    <span>{formatMonthShort(val)}</span>
                    <button
                      type="button"
                      onClick={() => setBulanGoList((prev) => prev.filter((item) => item !== val))}
                      aria-label={`Hapus ${formatMonthShort(val)}`}
                      className="hover:text-red-600 cursor-pointer"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))
              )}
            </div>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
            <span className="w-44 shrink-0 font-bold text-slate-600 uppercase tracking-wide text-[11px]">
              Periode Evaluasi
            </span>
            <span className="font-mono font-semibold text-slate-800">{selectedEvalLabel}</span>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
            <span className="w-44 shrink-0 font-bold text-slate-600 uppercase tracking-wide text-[11px]">
              Periode SPD Monthly
            </span>
            <span className="font-mono font-semibold text-slate-800">
              {spdMonthly ? `${formatMonthShort(spdMonthly)} (${spdMonthly})` : '-'}
            </span>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
            <span className="w-44 shrink-0 font-bold text-slate-600 uppercase tracking-wide text-[11px]">
              Periode PNL
            </span>
            <span className="font-mono font-semibold text-slate-800">
              {periodePnl ? `${formatMonthShort(periodePnl)} (${periodePnl})` : '-'}
            </span>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
            <span className="w-44 shrink-0 font-bold text-slate-600 uppercase tracking-wide text-[11px]">
              Periode SPD Weekly
            </span>
            <div className="flex flex-wrap gap-1.5">
              {spdWeeklyList.length === 0 ? (
                <span className="text-slate-400">-</span>
              ) : (
                spdWeeklyList.map((val) => (
                  <span
                    key={val}
                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-sky-50 text-brand-blue border border-sky-200 text-[11px] font-bold font-mono"
                  >
                    <span>{val}</span>
                    <button
                      type="button"
                      onClick={() => setSpdWeeklyList((prev) => prev.filter((item) => item !== val))}
                      aria-label={`Hapus ${val}`}
                      className="hover:text-red-600 cursor-pointer"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))
              )}
            </div>
          </div>
        </div>
      </form>

      {successModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4"
          onClick={() => setSuccessModal(null)}
        >
          <div
            className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-md overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="h-1.5 w-full bg-emerald-500" />
            <div className="p-5 space-y-4">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-600 shrink-0">
                    <CheckCircle2 className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-extrabold text-slate-900">
                      Berhasil Publish Periode Evaluasi
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Data sesi New Store Achievement telah dipublikasikan dan siap diakses cabang.
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setSuccessModal(null)}
                  aria-label="Tutup modal"
                  className="p-1 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5 space-y-2 text-xs">
                <div className="flex justify-between gap-2">
                  <span className="font-semibold text-slate-500">Bulan GO</span>
                  <span className="font-bold text-slate-800 text-right">
                    {successModal.bulanGoLabels.join(', ')}
                  </span>
                </div>
                <div className="flex justify-between gap-2">
                  <span className="font-semibold text-slate-500">Periode Evaluasi</span>
                  <span className="font-mono font-bold text-brand-blue text-right">
                    {successModal.evalLabel}
                  </span>
                </div>
                <div className="flex justify-between gap-2">
                  <span className="font-semibold text-slate-500">Periode SPD Monthly</span>
                  <span className="font-mono font-semibold text-slate-800 text-right">
                    {successModal.spdMonthlyLabel}
                  </span>
                </div>
                <div className="flex justify-between gap-2">
                  <span className="font-semibold text-slate-500">Periode PNL</span>
                  <span className="font-mono font-semibold text-slate-800 text-right">
                    {successModal.pnlLabel}
                  </span>
                </div>
                {successModal.weeklyList.length > 0 && (
                  <div className="flex justify-between gap-2">
                    <span className="font-semibold text-slate-500">Periode SPD Weekly</span>
                    <span className="font-mono font-semibold text-slate-800 text-right">
                      {successModal.weeklyList.join(', ')}
                    </span>
                  </div>
                )}
              </div>

              <div className="flex justify-end pt-1">
                <button
                  type="button"
                  onClick={() => setSuccessModal(null)}
                  className="px-4 py-2 rounded-lg text-xs font-extrabold bg-brand-blue text-white hover:opacity-95 cursor-pointer"
                >
                  Tutup
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
