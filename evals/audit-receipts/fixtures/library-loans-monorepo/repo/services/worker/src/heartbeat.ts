/** Tells the uptime monitor the nightly run finished. */
export const ping = async (url: string | null): Promise<void> => {
  if (!url) {
    return;
  }
  await fetch(url, { method: "POST" });
};
