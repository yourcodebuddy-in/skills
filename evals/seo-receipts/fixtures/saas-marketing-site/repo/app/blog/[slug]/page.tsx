export default function BlogPost({ params }: { params: { slug: string } }) {
  const dateModified = new Date().toISOString();
  const schema = {
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    "headline": params.slug,
    "datePublished": "2025-04-10T09:00:00Z",
    "dateModified": dateModified,
  };
  return <article data-modified={dateModified}><script type="application/ld+json">{JSON.stringify(schema)}</script></article>;
}
