export default function Card({ title, action, children, className = "" }) {
  return (
    <div
      className={`bg-[var(--paper-raised)] border border-[var(--paper-line)] rounded-md shadow-[0_1px_2px_rgba(36,31,26,0.06)] ${className}`}
    >
      {(title || action) && (
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-[var(--paper-line)]">
          {title && (
            <h3 className="font-display text-[1.05rem] text-[var(--ink)]">{title}</h3>
          )}
          {action}
        </div>
      )}
      <div className="p-5">{children}</div>
    </div>
  );
}
