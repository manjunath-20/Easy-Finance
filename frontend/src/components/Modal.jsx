import { X } from "lucide-react";

export default function Modal({ open, onClose, title, children, width = "max-w-lg" }) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[var(--ink)]/40 px-4 py-10"
      onClick={onClose}
    >
      <div
        className={`w-full ${width} bg-[var(--paper-raised)] rounded-md border border-[var(--paper-line)] shadow-xl`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--paper-line)]">
          <h2 className="font-display text-lg text-[var(--ink)]">{title}</h2>
          <button
            onClick={onClose}
            className="text-[var(--ink-soft)] hover:text-[var(--ink)] cursor-pointer"
            aria-label="Close"
          >
            <X size={18} />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}
