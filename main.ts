// THE WORLD IN ONE PICTURE - Friday 4 December 2026 (make.fun entry).
//
// Competition deliverable: running this program writes the finished
// front-page image to the output directory as entry.png (default
// /output/entry.png; override with MAKEFUN_OUTPUT_DIR).
//
// The picture ships in this repository as entry.png, drawn by
// generate.py. This hand-in program deliberately does NOT redraw it:
// it validates the shipped PNG against the competition gate (real PNG
// signature, IHDR dimensions within 1024x1024, whole file within the
// 1 MiB cap) and then copies the exact bytes out, so the graded image
// is bit-for-bit the one in the repo on every run, in any container,
// with no Python, font or network dependency at hand-in time.

import { copyFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const outFile = join(outDir, "entry.png");
const MAX_BYTES = 1024 * 1024; // 1 MiB gate cap
const MAX_SIDE = 1024;

function fail(message: string): never {
  console.error(`news-image-20261204: ${message}`);
  process.exit(1);
}

if (!existsSync(source)) {
  fail(`entry.png not found next to main.ts: ${source}`);
}

const bytes = readFileSync(source);
if (bytes.length > MAX_BYTES) {
  fail(`entry.png is ${bytes.length} bytes, over the 1 MiB cap`);
}

// PNG signature: 89 50 4E 47 0D 0A 1A 0A, then the IHDR chunk whose
// width and height are big-endian uint32s at offsets 16 and 20.
const SIG = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
for (let i = 0; i < SIG.length; i++) {
  if (bytes[i] !== SIG[i]) fail("entry.png fails the PNG signature check");
}
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (width > MAX_SIDE || height > MAX_SIDE) {
  fail(`entry.png is ${width}x${height}, over the ${MAX_SIDE}px gate`);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(source, outFile);
console.log(
  `news-image-20261204: wrote ${outFile} (${width}x${height}, ${bytes.length} bytes)`,
);
