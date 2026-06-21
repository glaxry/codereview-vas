import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import openapiTS, { astToString } from "openapi-typescript";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const input = join(root, "apps", "api", "openapi.json");
const output = join(root, "apps", "api", "generated", "typescript", "openapi.d.ts");
const check = process.argv.includes("--check");
const ast = await openapiTS(new URL(`file:///${input.replaceAll("\\", "/")}`));
const rendered = `/* Generated from apps/api/openapi.json; do not edit. */\n${astToString(ast)}`;

if (check) {
  const existing = await readFile(output, "utf8").catch(() => "");
  if (existing !== rendered) {
    console.error(`drift: ${relative(root, output)}`);
    process.exitCode = 1;
  }
} else {
  await mkdir(dirname(output), { recursive: true });
  await writeFile(output, rendered, "utf8");
}
