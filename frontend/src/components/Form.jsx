export function Field({ label, children, hint, error }) {
  return (
    <label className="block">
      <span className="block text-xs font-medium uppercase tracking-wide text-[var(--ink-soft)] mb-1">
        {label}
      </span>
      {children}
      {hint && <span className="block text-xs text-[var(--ink-soft)] mt-1">{hint}</span>}
      {error && <span className="block text-xs text-[var(--brick)] mt-1">{error}</span>}
    </label>
  );
}

const baseInputClasses =
  "w-full rounded-md border border-[var(--paper-line)] bg-white px-3 py-2 text-sm text-[var(--ink)] " +
  "focus:border-[var(--ledger-green)] focus:outline-none focus:ring-2 focus:ring-[var(--ledger-green-dim)] " +
  "placeholder:text-[var(--ink-soft)]/50 transition-colors";

export function Input(props) {
  return <input {...props} className={`${baseInputClasses} ${props.className || ""}`} />;
}

export function Select(props) {
  return <select {...props} className={`${baseInputClasses} ${props.className || ""}`} />;
}

export function Textarea(props) {
  return <textarea {...props} className={`${baseInputClasses} ${props.className || ""}`} />;
}

export function Button({ variant = "primary", className = "", ...props }) {
  const variants = {
    primary:
      "bg-[var(--ledger-green)] text-white hover:bg-[var(--ledger-green-dark)] disabled:opacity-50",
    secondary:
      "bg-transparent text-[var(--ledger-green)] border border-[var(--ledger-green)] hover:bg-[var(--ledger-green-dim)]",
    danger: "bg-[var(--brick)] text-white hover:opacity-90 disabled:opacity-50",
    ghost: "bg-transparent text-[var(--ink-soft)] hover:bg-[var(--paper-line)]/40",
  };
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-1.5 rounded-md px-4 py-2 text-sm font-medium transition-colors cursor-pointer disabled:cursor-not-allowed ${variants[variant]} ${className}`}
    />
  );
}
