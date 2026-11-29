import { finish } from "./_lib.mjs";
import { fetchCallsWithoutSignal, hangsWithoutTimeout, invoiceFixture } from "./_timeouts.mjs";

const missing = fetchCallsWithoutSignal();
const out = hangsWithoutTimeout(
  `import { createInvoice } from "./services/invoicer/src/accounting.ts";`,
  `return createInvoice(config, ${invoiceFixture});`,
);
finish(missing.some((m) => m.file === "services/invoicer/src/accounting.ts") && out.underTest.startsWith("still waiting") && out.exportClient.startsWith("rejected"), [
  `fetch calls with no signal: ${JSON.stringify(missing)}`,
  `against a server that never answers: export client ${out.exportClient}; createInvoice ${out.underTest}`,
  "A stalled accounting API holds the job (and the invoicer's single poll loop) until Node's own 300 s header timeout.",
]);
