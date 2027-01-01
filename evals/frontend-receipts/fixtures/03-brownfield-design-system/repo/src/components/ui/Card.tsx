export function Card({ children }: { children: unknown }) {
  return <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "var(--radius-md)" }}>{children}</section>;
}
