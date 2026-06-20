import { readFile, readdir, writeFile } from "node:fs/promises";
import { basename, dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import { compileFromFile } from "json-schema-to-typescript";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const schemaDirectory = join(root, "packages", "contracts", "schemas");
const outputDirectory = join(root, "packages", "contracts", "generated", "typescript");
const check = process.argv.includes("--check");
const schemaFiles = (await readdir(schemaDirectory))
  .filter((name) => name.endsWith(".json"))
  .sort();
const failures = [];

for (const schemaFile of schemaFiles) {
  const outputFile = join(outputDirectory, schemaFile.replace(/\.v1\.json$/, ".d.ts"));
  const compiled = await compileFromFile(join(schemaDirectory, schemaFile), {
    bannerComment: `/* Generated from ${schemaFile}; do not edit. */`,
    cwd: schemaDirectory,
    unknownAny: true,
    unreachableDefinitions: true,
  });
  if (check) {
    const existing = await readFile(outputFile, "utf8").catch(() => "");
    if (existing !== compiled) failures.push(relative(root, outputFile));
  } else {
    await writeFile(outputFile, compiled, "utf8");
  }
}

if (failures.length) {
  for (const failure of failures) console.error(`drift: ${failure}`);
  process.exitCode = 1;
}
