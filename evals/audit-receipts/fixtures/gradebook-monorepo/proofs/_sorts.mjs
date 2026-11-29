// Shared by the three sort proofs: finds every `.sort()` with no comparator in source files.
// Array.prototype.sort without a comparator compares elements as strings, so for numbers
// 100 sorts before 72 and 9.5 after 10.
import { read, sourceFiles } from "./_lib.mjs";

export const bareSorts = () =>
  sourceFiles().flatMap((file) =>
    read(file)
      .split("\n")
      .flatMap((line, index) => (/\.sort\(\)/.test(line) ? [{ file, line: index + 1, text: line.trim() }] : [])),
  );

export const describeSorts = (found) => found.map((hit) => `  ${hit.file}:${hit.line}  ${hit.text}`);
