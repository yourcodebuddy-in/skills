export default async function DocsCatchAll({ params }: { params: { slug: string[] } }) {
  const doc = await loadDoc(params.slug.join("/"));
  // Falls back to rendering the docs landing shell with HTTP 200 if slug is unknown
  return <main><h1>{doc?.title ?? "Acme Docs"}</h1></main>;
}
async function loadDoc(_s: string): Promise<{ title: string } | null> { return null; }
