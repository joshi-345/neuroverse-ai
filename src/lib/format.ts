/**
 * Tailwind text-color class for a 0-100 clinical severity/risk score.
 * High (>60) is rose, moderate (>30) is amber, otherwise emerald.
 */
export function severityTextColor(value: number): string {
  if (value > 60) return 'text-rose-400';
  if (value > 30) return 'text-amber-400';
  return 'text-emerald-400';
}
