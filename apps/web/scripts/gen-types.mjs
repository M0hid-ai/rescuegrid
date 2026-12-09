// Generate TypeScript types from shared/schemas/*.schema.json (RescueGrid by InitialCommitSiri).
// Usage: npm run gen:types
import { compileFromFile } from "json-schema-to-typescript";
import { readdirSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const schemas = join(here, "..", "..", "..", "shared", "schemas");
const out = join(here, "..", "src", "types", "contracts.ts");

const files = readdirSync(schemas).filter((f) => f.endsWith(".schema.json")).sort();
let code = "/* Generated from shared/schemas by apps/web/scripts/gen-types.mjs. Do not edit by hand. */\n\n";
const seen = new Set();
for (const f of files) {
  const ts = await compileFromFile(join(schemas, f), {
    bannerComment: "",
    additionalProperties: false,
    cwd: schemas,
    style: { semi: true, singleQuote: false },
  });
  // de-duplicate identical declarations across files
  const blocks = ts.split(/\n(?=export )/);
  for (const b of blocks) {
    const name = (b.match(/^export (?:interface|type) (\w+)/) || [])[1];
    if (name && seen.has(name)) continue;
    if (name) seen.add(name);
    code += b.trim() + "\n\n";
  }
}
writeFileSync(out, code);
console.log(`wrote ${out} (${seen.size} types)`);
