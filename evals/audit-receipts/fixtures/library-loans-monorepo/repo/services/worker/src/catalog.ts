const CATALOG_TIMEOUT_MS = 10_000;

/** Tells the consortium catalogue an item is missing, so the OPAC stops offering it. */
export const markMissing = async (baseUrl: string, barcode: string): Promise<void> => {
  const response = await fetch(new URL(`/items/${encodeURIComponent(barcode)}/missing`, baseUrl), {
    method: "POST",
    signal: AbortSignal.timeout(CATALOG_TIMEOUT_MS),
  });
  if (!response.ok) {
    throw new Error(`catalogue refused to mark ${barcode} missing: ${response.status}`);
  }
};
