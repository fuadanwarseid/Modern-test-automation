// Formatting helpers — ETB currency and DD MMM YYYY dates (SRS §3.8.2, §4.10).
const currencyFmt = new Intl.NumberFormat("en-ET", {
  style: "currency",
  currency: "ETB",
  maximumFractionDigits: 0,
});

export function formatCurrency(value) {
  const num = Number(value || 0);
  return currencyFmt.format(num);
}

export function formatNumber(value, digits = 0) {
  return Number(value || 0).toLocaleString("en-US", { maximumFractionDigits: digits });
}

export function formatDate(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
}

const STATUS_STYLES = {
  healthy: "bg-emerald-100 text-emerald-700",
  atrisk: "bg-amber-100 text-amber-700",
  blocked: "bg-rose-100 text-rose-700",
  neutral: "bg-slate-100 text-slate-600",
};

// Map a project/task/certificate status to a semantic colour tone.
export function statusTone(status) {
  const healthy = ["in_progress", "planned", "completed", "paid", "won", "awarded", "present"];
  const atrisk = ["on_hold", "pending_verification", "under_evaluation", "review", "late",
    "pending_payment", "submitted"];
  const blocked = ["cancelled", "revision_required", "lost", "absent", "missed"];
  if (healthy.includes(status)) return STATUS_STYLES.healthy;
  if (atrisk.includes(status)) return STATUS_STYLES.atrisk;
  if (blocked.includes(status)) return STATUS_STYLES.blocked;
  return STATUS_STYLES.neutral;
}
