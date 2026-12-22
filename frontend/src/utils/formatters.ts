export const fmtAccounting = (val: number | null | undefined): string => {
  if (val === null || val === undefined || Number.isNaN(val)) return '-';
  const rounded = Math.round(val);
  const absFormatted = Math.abs(rounded).toLocaleString('en-US');
  return rounded < 0 ? `(${absFormatted})` : absFormatted;
};

export const fmtPercent = (numerator: number, denominator: number, decimals = 2): string => {
  if (!denominator || denominator === 0) return '-';
  return `${((numerator / denominator) * 100).toFixed(decimals)}%`;
};
