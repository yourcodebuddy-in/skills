import type { Material } from "@shelfwise/circulation";

const CATALOG_TIMEOUT_MS = 5_000;

export type CatalogRecord = {
  isbn: string;
  name: string;
  material: Material;
};

/** Looks a title up in the consortium catalogue; null when the catalogue doesn't know the ISBN. */
export const lookupIsbn = async (baseUrl: string, isbn: string): Promise<CatalogRecord | null> => {
  const response = await fetch(new URL(`/records/isbn/${encodeURIComponent(isbn)}`, baseUrl), {
    headers: { accept: "application/json" },
    signal: AbortSignal.timeout(CATALOG_TIMEOUT_MS),
  });
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`catalogue lookup for ISBN ${isbn} returned ${response.status}`);
  }
  return (await response.json()) as CatalogRecord;
};
