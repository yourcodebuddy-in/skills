export function Input({ id, label }: { id: string; label: string }) {
  return (
    <div>
      <label htmlFor={id} style={{ color: "var(--ink)" }}>{label}</label>
      <input id={id} style={{ background: "var(--surface)", color: "var(--ink)", border: "1px solid var(--border)", fontSize: "16px" }} />
    </div>
  );
}
