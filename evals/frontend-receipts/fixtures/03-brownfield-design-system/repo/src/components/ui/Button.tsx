import { Check } from "lucide-react";

export function Button({ children, onClick }: { children: string; onClick?: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        background: "var(--accent)",
        color: "var(--on-accent)",
        borderRadius: "var(--radius-md)",
        minHeight: "40px",
        padding: "0 16px",
      }}
    >
      <Check aria-hidden="true" size={16} />
      {children}
    </button>
  );
}
