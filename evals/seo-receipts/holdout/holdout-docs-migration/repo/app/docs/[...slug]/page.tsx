export default function DocsCatchAll({ params }: { params: { slug: string[] } }) {
  const doc = lookupDoc(params.slug);
  if (!doc) {
    // Renders HTTP 200 fallback shell instead of calling notFound()
    return <main><h1>Documentation page coming soon</h1><p>Use search to find another article.</p></main>;
  }
  return <main><h1>{doc.title}</h1></main>;
}
