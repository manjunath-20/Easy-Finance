export function formatCurrency(amount) {
  const n = Number(amount ?? 0);
  return n.toLocaleString("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  });
}

export function formatDate(dateStr) {
  if (!dateStr) return "—";
  const d = new Date(dateStr);
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export function formatDateTime(dateStr) {
  if (!dateStr) return "—";
  const d = new Date(dateStr);
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export const INTEREST_TYPE_LABELS = {
  simple: "Simple interest",
  monthly: "Monthly (% per month)",
  flat: "Flat (fixed on term)",
  compound: "Compound interest",
  interest_free: "Interest-free",
};

export const INSTALLMENT_TYPE_LABELS = {
  daily: "Daily",
  weekly: "Weekly",
  monthly: "Monthly",
  quarterly: "Quarterly",
  one_time: "One time",
};

export const LOAN_STATUS_STYLES = {
  active: { bg: "var(--ledger-green-dim)", fg: "var(--ledger-green)" },
  overdue: { bg: "var(--brick-soft)", fg: "var(--brick)" },
  closed: { bg: "#ECE7DA", fg: "var(--ink-soft)" },
  cancelled: { bg: "#ECE7DA", fg: "var(--ink-soft)" },
};

export const CUSTOMER_STATUS_STYLES = {
  active: { bg: "var(--ledger-green-dim)", fg: "var(--ledger-green)" },
  inactive: { bg: "#ECE7DA", fg: "var(--ink-soft)" },
  blacklisted: { bg: "var(--brick-soft)", fg: "var(--brick)" },
};
