import type { DatabaseSync } from "node:sqlite";

import type { Material } from "@shelfwise/circulation";

export type ItemStatus = "available" | "out" | "on-hold-shelf" | "lost";

export type Item = {
  id: number;
  barcode: string;
  branchId: number;
  titleId: number;
  title: string;
  material: Material;
  status: ItemStatus;
  replacementCents: number | null;
};

type ItemRow = {
  id: number;
  barcode: string;
  branch_id: number;
  title_id: number;
  title: string;
  material: Material;
  status: ItemStatus;
  replacement_cents: number | null;
};

const toItem = (row: ItemRow): Item => ({
  id: row.id,
  barcode: row.barcode,
  branchId: row.branch_id,
  titleId: row.title_id,
  title: row.title,
  material: row.material,
  status: row.status,
  replacementCents: row.replacement_cents,
});

export const itemStore = (db: DatabaseSync) => ({
  byBarcode: (libraryId: number, barcode: string): Item | undefined => {
    const row = db
      .prepare(
        `SELECT items.*, titles.name AS title, titles.material
         FROM items JOIN titles ON titles.id = items.title_id
         WHERE items.library_id = ? AND items.barcode = ?`,
      )
      .get(libraryId, barcode);
    return row ? toItem(row as ItemRow) : undefined;
  },

  titleInLibrary: (libraryId: number, titleId: number): string | undefined => {
    const row = db.prepare("SELECT name FROM titles WHERE library_id = ? AND id = ?").get(libraryId, titleId);
    return (row as { name: string } | undefined)?.name;
  },

  setStatus: (id: number, status: ItemStatus): void => {
    db.prepare("UPDATE items SET status = ? WHERE id = ?").run(status, id);
  },

  addTitleWithItem: (
    libraryId: number,
    branchId: number,
    title: { isbn: string; name: string; material: Material },
    item: { barcode: string; replacementCents: number },
  ): number => {
    const created = db
      .prepare("INSERT INTO titles (library_id, isbn, name, material) VALUES (?, ?, ?, ?)")
      .run(libraryId, title.isbn, title.name, title.material);
    db.prepare(
      "INSERT INTO items (library_id, branch_id, title_id, barcode, replacement_cents) VALUES (?, ?, ?, ?, ?)",
    ).run(libraryId, branchId, created.lastInsertRowid, item.barcode, item.replacementCents);
    return Number(created.lastInsertRowid);
  },
});
