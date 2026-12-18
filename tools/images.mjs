// Makes the website's screenshot images from the full-resolution originals.
//
//   npm install --no-save sharp@0.34      (once; node_modules is not committed)
//   node tools/images.mjs [originalsFolder]
//
// The originals stay outside this repository (default:
// ../Routiflex/marketing/screenshots/Website-1.4.7). Each item in
// src/data/screenshots.json names its original ("file") and gets WebP copies at
// the widths listed there. Width and height are written back to the JSON so the
// pages reserve the right space (no layout shift).
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const dataPath = join(root, 'src', 'data', 'screenshots.json');
const data = JSON.parse(readFileSync(dataPath, 'utf8'));
const originals = process.argv[2] || data.originals;
const out = join(root, 'assets', 'shots');
mkdirSync(out, { recursive: true });

let made = 0;
for (const [key, item] of Object.entries(data.items)) {
  const src = join(originals, item.file);
  if (!existsSync(src)) {
    console.error('missing original:', src);
    process.exitCode = 1;
    continue;
  }
  const meta = await sharp(src).metadata();
  const widths = item.device === 'phone' ? [360, 720] : item.device === 'fold' ? [540, 1080] : [600, 1200];
  item.widths = widths.filter((w) => w <= meta.width);
  if (!item.widths.length) item.widths = [meta.width];
  const top = Math.max(...item.widths);
  item.w = top;
  item.h = Math.round(meta.height * top / meta.width);
  for (const w of item.widths) {
    const dest = join(out, `${key}-${w}.webp`);
    await sharp(src).resize({ width: w }).webp({ quality: 82, effort: 6, smartSubsample: true }).toFile(dest);
    made++;
  }
}
writeFileSync(dataPath, JSON.stringify(data, null, 2) + '\n');
console.log(`made ${made} images for ${Object.keys(data.items).length} screenshots`);
