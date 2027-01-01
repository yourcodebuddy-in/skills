export function Dialog({ children }: { children: unknown }) {
  return <dialog style={{ background: "var(--bg)", color: "var(--ink)", borderRadius: "var(--radius-md)" }}>{children}</dialog>;
}
