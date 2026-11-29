import { loadConfig } from "./config.ts";
import { openDatabase } from "./db.ts";
import { createDesk } from "./server.ts";

const config = loadConfig();
const db = openDatabase(config.databasePath);

createDesk({ db, config }).listen(config.port, () => {
  console.log(`Shelfwise Desk on http://localhost:${config.port}`);
});
