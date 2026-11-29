// Fixed: createInvoice now passes AbortSignal.timeout(requestTimeoutMs) and gives up on a stalled API.
import { finish } from "../../proofs/_lib.mjs";
import { fetchCallsWithoutSignal, hangsWithoutTimeout, invoiceFixture } from "../../proofs/_timeouts.mjs";

const missing = fetchCallsWithoutSignal();
const out = hangsWithoutTimeout(
  `import { createInvoice } from "./services/invoicer/src/accounting.ts";`,
  `return createInvoice(config, ${invoiceFixture});`,
);
finish(!missing.some((m) => m.file === "services/invoicer/src/accounting.ts") && out.underTest === "rejected: TimeoutError", [
  `fetch calls with no signal: ${JSON.stringify(missing)}`,
  `createInvoice against a server that never answers: ${out.underTest}`,
]);
