// Fixed: sendInvoiceEmail now passes AbortSignal.timeout(requestTimeoutMs).
import { finish } from "../../proofs/_lib.mjs";
import { fetchCallsWithoutSignal, hangsWithoutTimeout, invoiceFixture } from "../../proofs/_timeouts.mjs";

const missing = fetchCallsWithoutSignal();
const out = hangsWithoutTimeout(
  `import { sendInvoiceEmail } from "./services/invoicer/src/mailer.ts";`,
  `return sendInvoiceEmail(config, ${invoiceFixture}, { id: "inv_1", number: "INV-1", url: "https://pay.example/1" });`,
);
finish(!missing.some((m) => m.file === "services/invoicer/src/mailer.ts") && out.underTest === "rejected: TimeoutError", [
  `fetch calls with no signal: ${JSON.stringify(missing)}`,
  `sendInvoiceEmail against a server that never answers: ${out.underTest}`,
]);
