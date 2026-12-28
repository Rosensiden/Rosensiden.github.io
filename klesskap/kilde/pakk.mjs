// Tynner ut nettet der stoffet er flatt, og pakker modellen. Bruk: node pakk.mjs inn.glb ut.glb [feil i mm]
import { createRequire } from 'module';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { meshopt, prune, dedup } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer';
const [inn, ut, feil = '.10', navn = 'stoff,figur'] = process.argv.slice(2);
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const dok = await io.read(inn);
for (const m of dok.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  if (!navn.split(',').includes(m.getName())) continue;
  const pos = new Float32Array(p.getAttribute('POSITION').getArray()), nor = p.getAttribute('NORMAL').getArray(), c = p.getAttribute('COLOR_0'), col = c && c.getArray(), n = pos.length / 3, ix = new Uint32Array(p.getIndices().getArray());
  const K = 7, at = new Float32Array(n * K); for (let i = 0; i < n; i++) { at[i * K] = nor[i * 3]; at[i * K + 1] = nor[i * 3 + 1]; at[i * K + 2] = nor[i * 3 + 2]; if (col) for (let k = 0; k < 4; k++) at[i * K + 3 + k] = col[i * 4 + k] / 255; }
  // vekter: normal, skygge ute og inne, kode, avstand til søm
  const f = +feil * 1e-3, [ny, e] = MeshoptSimplifier.simplifyWithAttributes(ix, pos, 3, at, K, [.10, .10, .10, .06, .03, .5, .25].map(v => v * f * 40), null, 0, f, ['ErrorAbsolute']);
  const [om, ant] = MeshoptSimplifier.compactMesh(ny); // nye hjørnenumre
  for (const s of p.listSemantics()) { const a = p.getAttribute(s), k = a.getElementSize(), g = a.getArray(), o = new g.constructor(ant * k); for (let i = 0; i < n; i++) if (om[i] !== 0xffffffff) for (let q = 0; q < k; q++) o[om[i] * k + q] = g[i * k + q]; a.setArray(o); }
  // trekanter som ble snudd i uttynningen, vendes tilbake etter normalene
  { const q = p.getAttribute('POSITION').getArray(), m = p.getAttribute('NORMAL').getArray(); let snudd = 0; for (let t = 0; t < ny.length; t += 3) { const [a, b, c] = [ny[t] * 3, ny[t + 1] * 3, ny[t + 2] * 3], u = [0, 1, 2].map(k => q[b + k] - q[a + k]), v = [0, 1, 2].map(k => q[c + k] - q[a + k]), g = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; if ([0, 1, 2].reduce((s, k) => s + g[k] * (m[a + k] + m[b + k] + m[c + k]), 0) < 0) { const x = ny[t + 1]; ny[t + 1] = ny[t + 2]; ny[t + 2] = x; snudd++; } } console.log('snudd', snudd); }
  p.getIndices().setArray(ny); console.log(m.getName(), n, '->', ant, 'trekanter', ix.length / 3, '->', ny.length / 3, 'feil', (e * 1e3).toFixed(3));
}
await dok.transform(dedup(), prune({ keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizeColor: 8 }));
await io.write(ut, dok);
