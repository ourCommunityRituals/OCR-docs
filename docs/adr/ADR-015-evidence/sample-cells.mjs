// Re-derives the ADR-015 cell table. Usage:
//   npm i h3-js@4.5.0 && node sample-cells.mjs <community-areas.geojson> <il-zips.geojson>
// Sources (pinned in README.md in this folder). Method: sample each polygon on a grid of
// ~75 m (lat) by ~78 m (lng) at Chicago's latitude, assign each point to an H3 cell
// (res 7 and res 6), count distinct cells, then give each res 7 cell to the area with
// the most samples in it (plurality) and report each area's samples in cells it owns.
import fs from 'node:fs';
import { latLngToCell } from 'h3-js';

const [caPath, zipPath] = process.argv.slice(2);
const ca = JSON.parse(fs.readFileSync(caPath, 'utf8')).features;
const zip = JSON.parse(fs.readFileSync(zipPath, 'utf8')).features;
const byCA = (names) => ca.filter((f) => names.includes(f.properties.community?.toUpperCase?.() ?? f.properties.COMMUNITY?.toUpperCase?.()));
const byZip = (z) => zip.filter((f) => f.properties.ZCTA5CE10 === z);
const AREAS = {
  'Blue Island (ZIP 60406)': byZip('60406'),
  'Beverly (CA 72)': byCA(['BEVERLY']),
  'Gresham+Ashburn (CA 71+70)': byCA(['AUBURN GRESHAM', 'ASHBURN']),
  'Evergreen Park (ZIP 60805)': byZip('60805'),
  'Oak Lawn (ZIP 60453+60454)': [...byZip('60453'), ...byZip('60454')],
  'Mt. Greenwood (CA 74)': byCA(['MOUNT GREENWOOD']),
};
const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };
const inPoly = (x, y, rings) => inRing(x, y, rings[0]) && !rings.slice(1).some((h) => inRing(x, y, h));
const inGeom = (x, y, g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some((p) => inPoly(x, y, p));
const DLAT = 75 / 111320, DLNG = 78 / 111320 / Math.cos((41.7 * Math.PI) / 180) * 1.0;
const res = {};
for (const [name, feats] of Object.entries(AREAS)) {
  const r7 = {}, r6 = {}; let n = 0;
  const all = feats.flatMap((f) => (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates)).flat(2);
  const xs = all.map((p) => p[0]), ys = all.map((p) => p[1]);
  for (let y = Math.min(...ys); y <= Math.max(...ys); y += DLAT)
    for (let x = Math.min(...xs); x <= Math.max(...xs); x += DLNG)
      if (feats.some((f) => inGeom(x, y, f.geometry))) { n++; const a = latLngToCell(y, x, 7), b = latLngToCell(y, x, 6); r7[a] = (r7[a] || 0) + 1; r6[b] = (r6[b] || 0) + 1; }
  res[name] = { samples: n, r7, r6 };
}
const owner = {};
for (const [name, v] of Object.entries(res)) for (const [c, k] of Object.entries(v.r7)) if (!owner[c] || k > owner[c].k) owner[c] = { name, k };
for (const [name, v] of Object.entries(res)) {
  const owned = Object.entries(v.r7).filter(([c]) => owner[c].name === name).reduce((s, [, k]) => s + k, 0);
  console.log(`${name}\tres7 cells ${Object.keys(v.r7).length}\tres6 cells ${Object.keys(v.r6).length}\towned ${((100 * owned) / v.samples).toFixed(0)}%`);
}
