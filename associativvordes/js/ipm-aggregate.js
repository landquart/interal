// Weighted IPM is a diagnostic aggregate, not the nonlinear F score.
// Bounds use the full source roster and fixed category weights. Never divide
// by the number of observed sources or turn an unknown observation into zero.
const validIpm = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;

export function categoryIpmInterval(details) {
  const values = details?.ipm_intervals;
  const n = details?.files_count;
  if (!Number.isInteger(n) || n < 1 || !Array.isArray(values) || values.length !== n) return null;
  if (values.some(v => !validIpm(v?.min) || (v.max !== null && (!validIpm(v.max) || v.max < v.min)))) return null;
  return {
    min: values.reduce((sum, v) => sum + v.min, 0) / n,
    max: values.some(v => v.max === null) ? null : values.reduce((sum, v) => sum + v.max, 0) / n
  };
}

export function aggregateIpmFromBreakdown(breakdown) {
  const categories = Object.values(breakdown ?? {});
  const unknown = { combined_ipm: null, combined_ipm_interval: null };
  if (!categories.length) return unknown;
  let min = 0, max = 0, weightSum = 0;
  for (const details of categories) {
    const weight = details?.category_weight;
    const interval = categoryIpmInterval(details);
    if (!validIpm(weight) || weight <= 0 || !interval) return unknown;
    weightSum += weight;
    min += weight * interval.min;
    max = max === null || interval.max === null ? null : max + weight * interval.max;
  }
  if (Math.abs(weightSum - 1) > 1e-8 || !validIpm(min) || (max !== null && !validIpm(max))) return unknown;
  return { combined_ipm: max !== null && min === max ? min : null, combined_ipm_interval: { min, max } };
}
