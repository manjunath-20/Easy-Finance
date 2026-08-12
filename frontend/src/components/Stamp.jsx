export default function Stamp({ label, styles }) {
  return (
    <span
      className="stamp"
      style={{ backgroundColor: styles?.bg ?? "#ECE7DA", color: styles?.fg ?? "var(--ink-soft)" }}
    >
      {label}
    </span>
  );
}
