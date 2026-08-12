export default function StatCard({ label, value, accent = false, sub }) {
  return (
    <div className="bg-[var(--paper-raised)] border border-[var(--paper-line)] rounded-md p-4">
      <p className="text-xs uppercase tracking-wide text-[var(--ink-soft)] mb-1.5">{label}</p>
      <p
        className={`font-figures text-2xl font-medium ${
          accent ? "text-[var(--brass)]" : "text-[var(--ink)]"
        }`}
      >
        {value}
      </p>
      {sub && <p className="text-xs text-[var(--ink-soft)] mt-1">{sub}</p>}
    </div>
  );
}
