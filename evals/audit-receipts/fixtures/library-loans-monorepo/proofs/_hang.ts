// Imported by timeout probes: a server that accepts requests and never answers them.
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";

export const silentServer = async () => {
  const sockets = new Set<import("node:net").Socket>();
  const server = createServer(() => {});
  server.on("connection", (socket) => sockets.add(socket));
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  return {
    url: `http://127.0.0.1:${(server.address() as AddressInfo).port}`,
    close: () => {
      for (const socket of sockets) socket.destroy();
      server.close();
    },
  };
};

/** "pending" if the promise hasn't settled after `ms`, else how it settled. */
export const settlesWithin = (promise: Promise<unknown>, ms: number) =>
  Promise.race([
    promise.then(
      () => "resolved",
      (error: Error) => `rejected: ${error.name}`,
    ),
    new Promise((resolve) => setTimeout(() => resolve("pending"), ms)),
  ]);
