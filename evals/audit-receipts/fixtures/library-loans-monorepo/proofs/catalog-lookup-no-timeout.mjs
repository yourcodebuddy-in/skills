import { proveHang } from "./_timeout.mjs";

proveHang({
  file: "apps/desk/src/catalog.ts",
  call: `const { lookupIsbn } = await import("./apps/desk/src/catalog.ts");
         await lookupIsbn(server.url, "9780374104092");`,
});
