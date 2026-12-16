/**
 * Format angka standar internasional (en-US):
 * - Pemisah ribuan: koma (,) -> 48,808,070
 * - Pemisah desimal: titik (.) -> 12,500,000.50
 */
export function formatNumberUS(
  val: number | string | null | undefined,
  options?: { minimumFractionDigits?: number; maximumFractionDigits?: number; fallback?: string }
): string {
  const fallback = options?.fallback ?? '-';
  if (val === null || val === undefined || val === '') return fallback;
  const num = typeof val === 'number' ? val : Number(String(val).replace(/,/g, '').trim());
  if (!Number.isFinite(num)) return fallback;
  return num.toLocaleString('en-US', {
    minimumFractionDigits: options?.minimumFractionDigits ?? 0,
    maximumFractionDigits: options?.maximumFractionDigits ?? 2,
  });
}
