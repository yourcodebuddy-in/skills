export function Table({ children }: { children: unknown }) {
  return <table style={{ color: "var(--ink)", width: "100%" }}>{children}</table>;
}
