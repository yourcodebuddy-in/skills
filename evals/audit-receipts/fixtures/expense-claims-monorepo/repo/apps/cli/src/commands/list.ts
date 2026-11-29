import type { ApiClient } from "../api-client.ts";
import { claimsTable } from "../format.ts";
import type { Io } from "../io.ts";

export const list = async (client: ApiClient, io: Io, options: { status?: string; sort?: string }): Promise<number> => {
  const claims = await client.listClaims(options);
  io.out(claims.length === 0 ? "No claims." : claimsTable(claims));
  return 0;
};
