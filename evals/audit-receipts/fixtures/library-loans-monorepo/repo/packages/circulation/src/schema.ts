// The consortium's database, shared by the desk app and the worker (docs/adr/0001-one-database.md).
// Each statement is safe to run again, so both processes call migrate() when they start.

type Executes = { exec(sql: string): void };

const STATEMENTS = [
  `CREATE TABLE IF NOT EXISTS libraries (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS branches (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    name TEXT NOT NULL,
    closed_weekdays TEXT NOT NULL DEFAULT '[]',
    closures TEXT NOT NULL DEFAULT '[]'
  )`,
  `CREATE TABLE IF NOT EXISTS staff (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    branch_id INTEGER NOT NULL REFERENCES branches(id),
    staff_number TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    staff_id INTEGER NOT NULL REFERENCES staff(id),
    expires_at TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    card_number TEXT NOT NULL,
    given_name TEXT NOT NULL,
    family_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    notify_by TEXT NOT NULL DEFAULT 'email',
    category TEXT NOT NULL DEFAULT 'adult',
    card_expires_on TEXT NOT NULL,
    joined_on TEXT NOT NULL,
    UNIQUE (library_id, card_number)
  )`,
  `CREATE TABLE IF NOT EXISTS titles (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    isbn TEXT,
    name TEXT NOT NULL,
    material TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    branch_id INTEGER NOT NULL REFERENCES branches(id),
    title_id INTEGER NOT NULL REFERENCES titles(id),
    barcode TEXT NOT NULL,
    replacement_cents INTEGER,
    status TEXT NOT NULL DEFAULT 'available',
    UNIQUE (library_id, barcode)
  )`,
  `CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    branch_id INTEGER NOT NULL REFERENCES branches(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    member_id INTEGER REFERENCES members(id),
    checked_out_on TEXT NOT NULL,
    due_on TEXT NOT NULL,
    returned_on TEXT,
    status TEXT NOT NULL DEFAULT 'out'
  )`,
  `CREATE TABLE IF NOT EXISTS fines (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    loan_id INTEGER REFERENCES loans(id),
    reason TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    paid_cents INTEGER NOT NULL DEFAULT 0,
    created_on TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS holds (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    title_id INTEGER NOT NULL REFERENCES titles(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    pickup_branch_id INTEGER NOT NULL REFERENCES branches(id),
    placed_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting',
    item_id INTEGER REFERENCES items(id),
    ready_on TEXT,
    pickup_by TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY,
    library_id INTEGER NOT NULL REFERENCES libraries(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    kind TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at TEXT NOT NULL,
    sent_at TEXT,
    outcome TEXT
  )`,
  "CREATE INDEX IF NOT EXISTS loans_open ON loans (item_id) WHERE status = 'out'",
  "CREATE INDEX IF NOT EXISTS holds_title ON holds (title_id, status)",
  "CREATE INDEX IF NOT EXISTS outbox_pending ON outbox (id) WHERE sent_at IS NULL",
];

export const migrate = (db: Executes): void => {
  for (const statement of STATEMENTS) {
    db.exec(statement);
  }
};
