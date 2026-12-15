// Makes the site's icons and social image from the approved Routiflex assets,
// without redrawing them:
//   - icons from the official icon SVG (marketing/app-icon/Routiflex-Icon-Original.svg);
//   - the 1200x630 sharing image from the approved feature graphic, centred on
//     the brand teal.
// Usage: node tools/brand-images.mjs <marketingFolder> <qashAssetsFolder>
import { mkdirSync, copyFileSync, writeFileSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const marketing = process.argv[2] || 'E:/Routiflex/marketing';
const qash = process.argv[3] || 'E:/Routiflex/local-work/website/qash';
const img = join(root, 'assets', 'img');
mkdirSync(join(img, 'apps'), { recursive: true });

const svg = readFileSync(join(marketing, 'app-icon', 'Routiflex-Icon-Original.svg'));
writeFileSync(join(img, 'routiflex-icon.svg'), svg);
for (const [name, size] of [['routiflex-icon-512.png', 512], ['icon-192.png', 192], ['apple-touch-icon.png', 180], ['favicon-32.png', 32]]) {
  await sharp(svg, { density: 300 }).resize(size, size).png({ compressionLevel: 9 }).toFile(join(img, name));
}

// favicon.ico: a single 32x32 PNG inside an ICO container.
const png32 = readFileSync(join(img, 'favicon-32.png'));
const header = Buffer.alloc(22);
header.writeUInt16LE(0, 0); header.writeUInt16LE(1, 2); header.writeUInt16LE(1, 4);
header.writeUInt8(32, 6); header.writeUInt8(32, 7); header.writeUInt8(0, 8); header.writeUInt8(0, 9);
header.writeUInt16LE(1, 10); header.writeUInt16LE(32, 12);
header.writeUInt32LE(png32.length, 14); header.writeUInt32LE(22, 18);
writeFileSync(join(root, 'favicon.ico'), Buffer.concat([header, png32]));

const graphic = await sharp(join(marketing, 'feature-graphics', 'Routiflex-Feature-Graphic-1024x500.png')).resize({ width: 1200 }).toBuffer();
const gm = await sharp(graphic).metadata();
await sharp({ create: { width: 1200, height: 630, channels: 3, background: '#123F43' } })
  .composite([{ input: graphic, top: Math.round((630 - gm.height) / 2), left: 0 }])
  .png({ compressionLevel: 9 })
  .toFile(join(img, 'og-default.png'));

// Qash Compass: its own published icon and screenshot, unchanged.
copyFileSync(join(qash, 'img', 'icon-192.png'), join(img, 'apps', 'qash-compass-icon-192.png'));
copyFileSync(join(qash, 'img', 'windows-3.4.1', '01-dashboard.webp'), join(img, 'apps', 'qash-compass-dashboard.webp'));
copyFileSync(join(qash, 'img', 'windows-3.4.1', '01-dashboard-small.webp'), join(img, 'apps', 'qash-compass-dashboard-small.webp'));
console.log('brand images made');
