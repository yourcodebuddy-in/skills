// packages/policy/src/types.ts imports from evaluate.ts and evaluate.ts imports from types.ts, which looks
// like a cycle. Both are `import type`, erased by type stripping and by tsc (verbatimModuleSyntax), so at
// run time only evaluate.ts -> (nothing from types.ts) exists and there is no cycle.
import { stripTypeScriptTypes } from "node:module";
import { check, load, read } from "./lib.mjs";

const types = read("packages/policy/src/types.ts");
const evaluate = read("packages/policy/src/evaluate.ts");
const typesImports = types.match(/^import .*$/gm) ?? [];
const evaluateFromTypes = (evaluate.match(/^import .*$/gm) ?? []).filter((l) => l.includes('"./types.ts"'));
console.log(typesImports, evaluateFromTypes);
check(typesImports.length === 1 && typesImports[0].startsWith("import type ") && typesImports[0].includes('"./evaluate.ts"'), "types.ts imports evaluate.ts only as types");
check(evaluateFromTypes.length === 1 && evaluateFromTypes[0].startsWith("import type "), "evaluate.ts imports types.ts only as types");
const strippedTypes = stripTypeScriptTypes(types);
const strippedEvaluate = stripTypeScriptTypes(evaluate);
check(!strippedTypes.includes("./evaluate.ts"), "after stripping, types.ts doesn't import evaluate.ts");
check(!strippedEvaluate.includes("./types.ts"), "after stripping, evaluate.ts doesn't import types.ts");
const api = await load("packages/policy/src/index.ts");
check(typeof api.evaluateClaim === "function" && api.CATEGORIES.length === 6, "the package loads");
