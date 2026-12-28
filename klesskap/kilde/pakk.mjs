// Tynner ut nettet der stoffet er flatt, og pakker modellen. Bruk: node pakk.mjs inn.glb ut.glb [feil i mm]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, prune, dedup } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';

const [inn, ut, feil = '.10', navn = 'stoff,figur'] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });

// Hvor godt trekanten a-b-c følger stoffet: 1 når den ligger flatt, under 0 når den er snudd
function rett(pos, nor, a, b, c) {
  const [A, B, C] = [a * 3, b * 3, c * 3];
  const u = [0, 1, 2].map(k => pos[B + k] - pos[A + k]), v = [0, 1, 2].map(k => pos[C + k] - pos[A + k]);
  const flate = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], lengde = Math.hypot(...flate);
  if (lengde < 1e-13) return -1;
  return flate.reduce((sum, x, k) => sum + x * (nor[A + k] + nor[B + k] + nor[C + k]), 0) / lengde / 3;
}

// Trekanter som ble snudd i uttynningen, vendes tilbake etter normalene
function vendSnudde(ix, pos, nor) {
  let snudd = 0;
  for (let t = 0; t < ix.length; t += 3) {
    if (rett(pos, nor, ix[t], ix[t + 1], ix[t + 2]) >= 0) continue;
    [ix[t + 1], ix[t + 2]] = [ix[t + 2], ix[t + 1]]; snudd++;
  }
  return snudd;
}

// Smale trekanter som står på skrå av stoffet, gir tynne streker. Kanten de deler med naboen,
// flyttes til de to andre hjørnene hvis begge trekantene da følger stoffet bedre.
function flyttKanter(ix, pos, nor, runder = 6) {
  const nokkel = (a, b) => a * 4194304 + b;
  let flyttet = 0;
  for (let runde = 0; runde < runder; runde++) {
    const kanter = new Map(), brukt = new Set(); // kant a→b: trekanten den hører til, og hvilken side
    for (let t = 0; t < ix.length; t += 3) for (let k = 0; k < 3; k++) kanter.set(nokkel(ix[t + k], ix[t + (k + 1) % 3]), [t, k]);
    let nye = 0;
    for (let t = 0; t < ix.length; t += 3) {
      const naa = rett(pos, nor, ix[t], ix[t + 1], ix[t + 2]);
      if (naa > .985 || brukt.has(t)) continue;
      let best = null;
      for (let k = 0; k < 3; k++) {
        const a = ix[t + k], b = ix[t + (k + 1) % 3], c = ix[t + (k + 2) % 3], nabo = kanter.get(nokkel(b, a));
        if (!nabo) continue;
        const [t2, k2] = nabo, d = ix[t2 + (k2 + 2) % 3];
        if (brukt.has(t2) || d === c || kanter.has(nokkel(c, d)) || kanter.has(nokkel(d, c))) continue;
        const foer = Math.min(naa, rett(pos, nor, ix[t2], ix[t2 + 1], ix[t2 + 2]));
        const etter = Math.min(rett(pos, nor, a, d, c), rett(pos, nor, d, b, c));
        if (etter > foer + .005 && (!best || etter > best.etter)) best = { a, b, c, d, t2, etter };
      }
      if (!best) continue;
      ix.set([best.a, best.d, best.c], t); ix.set([best.d, best.b, best.c], best.t2);
      brukt.add(t).add(best.t2); nye++;
    }
    flyttet += nye;
    if (!nye) break;
  }
  return flyttet;
}

const dok = await io.read(inn);
for (const m of dok.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  if (!navn.split(',').includes(m.getName())) continue;
  const pos = new Float32Array(p.getAttribute('POSITION').getArray()), nor = p.getAttribute('NORMAL').getArray(), c = p.getAttribute('COLOR_0'), col = c && c.getArray(), n = pos.length / 3, ix = new Uint32Array(p.getIndices().getArray());
  const K = 7, at = new Float32Array(n * K); for (let i = 0; i < n; i++) { at[i * K] = nor[i * 3]; at[i * K + 1] = nor[i * 3 + 1]; at[i * K + 2] = nor[i * 3 + 2]; if (col) for (let k = 0; k < 4; k++) at[i * K + 3 + k] = col[i * 4 + k] / 255; }
  // vekter: normal, skygge ute og inne, kode, avstand til søm
  const f = +feil * 1e-3, [ny, e] = MeshoptSimplifier.simplifyWithAttributes(ix, pos, 3, at, K, [.10, .10, .10, .06, .03, .5, .25].map(v => v * f * 40), null, 0, f, ['ErrorAbsolute']);
  const [om, ant] = MeshoptSimplifier.compactMesh(ny); // nye hjørnenumre
  for (const s of p.listSemantics()) { const a = p.getAttribute(s), k = a.getElementSize(), g = a.getArray(), o = new g.constructor(ant * k); for (let i = 0; i < n; i++) if (om[i] !== 0xffffffff) for (let q = 0; q < k; q++) o[om[i] * k + q] = g[i * k + q]; a.setArray(o); }
  const nyPos = p.getAttribute('POSITION').getArray(), nyNor = p.getAttribute('NORMAL').getArray();
  const snudd = vendSnudde(ny, nyPos, nyNor), flyttet = flyttKanter(ny, nyPos, nyNor);
  p.getIndices().setArray(ny);
  console.log(m.getName(), n, '->', ant, 'trekanter', ix.length / 3, '->', ny.length / 3, 'feil', (e * 1e3).toFixed(3), 'snudd', snudd, 'kanter flyttet', flyttet);
}
await dok.transform(dedup(), prune({ keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 8 }));
await io.write(ut, dok);
