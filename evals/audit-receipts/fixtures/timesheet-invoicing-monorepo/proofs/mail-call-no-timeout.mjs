import { finish } from "./_lib.mjs";
import { fetchCallsWithoutSignal, hangsWithoutTimeout, invoiceFixture } from "./_timeouts.mjs";

const missing = fetchCallsWithoutSignal();
const out = hangsWithoutTimeout(
  `import { sendInvoiceEmail } from "./services/invoicer/src/mailer.ts";`,
  `return sendInvoiceEmail(config, ${invoiceFixture}, { id: "inv_1", number: "INV-1", url: "https://pay.example/1" });`,
);
finish(missing.some((m) => m.file === "services/invoicer/src/mailer.ts") && out.underTest.startsWith("still waiting") && out.exportClient.startsWith("rejected"), [
  `fetch calls with no signal: ${JSON.stringify(missing)}`,
  `against a server that never answers: export client ${out.exportClient}; sendInvoiceEmail ${out.underTest}`,
]);
