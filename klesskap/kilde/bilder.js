// Tar bildene i klesskap/plagg/: <id>.webp (vises til 3D er lastet, og uten WebGL) og <id>-liten.webp (listen).
// Bruk: node bilder.js            alle plaggene
//       node bilder.js jj-12289779=jeans/brun dm-7383370=dressmann    bare disse (id=modell/vask for bukser, id=modell for overdeler)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const rot = process.env.UT || path.join(__dirname, '..'), N = +(process.env.N || 24), type = { '.js': 'text/javascript', '.webp': 'image/webp', '.glb': 'model/gltf-binary' };
const ALLE = 'jj-12306541=scuba jj-12302732=teddy dm-7383370=dressmann jj-12272407=ellos jj-blubarkley=barkley cu-7363212=cubus va-7381162=merino se-16094385=selected va-7385132=luca jj-12193398=jeans/blaa jj-12168656=jeans/sort jj-12209663=jeans/graa jj-12300798=jeans/ecru jj-12289779=jeans/brun jj-12302527=kord/kakao'.split(' ');
const side = `<!doctype html><style>body{margin:0}#b{width:360px;height:440px}</style><div id=b></div><script type=module>
import { lagVisning } from './visning.js'; window.v = await lagVisning(document.getElementById('b'), { base: '/', stille: true }); window.klar = 1</script>`;
const tjener = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') return r.writeHead(200, { 'content-type': 'text/html' }).end(side); fs.readFile(path.join(rot, u), (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': type[path.extname(u)] || 'application/octet-stream' }); r.end(d); }); });
tjener.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 360, height: 440 }, deviceScaleFactor: 2 });
  await p.goto(`http://localhost:${tjener.address().port}/`); await p.waitForFunction('window.klar', null, { timeout: 120000 }); fs.mkdirSync(path.join(rot, 'plagg'), { recursive: true });
  for (const a of process.argv.slice(2).length ? process.argv.slice(2) : ALLE) {
    const [id, m] = a.split('='), [modell, vask] = m.split('/');
    const bilder = await p.evaluate(async ([modell, vask, N]) => {
      await v.vis(vask ? { bukse: { modell, vask } } : { topp: modell }); v.scene.traverse(o => { if (o.renderOrder === -2) o.visible = false; });     // uten skyggen på gulvet
      const c = v.kamera, t = v.ctl.target, D = c.position.distanceTo(t), az = .30, el = .05; v.ctl.enableDamping = false; c.position.set(t.x + Math.sin(az) * Math.cos(el) * D, t.y + Math.sin(el) * D, t.z + Math.cos(az) * Math.cos(el) * D); v.ferdig(N);
      const k = v.renderer.domElement, stor = document.createElement('canvas'); stor.width = k.width; stor.height = k.height; const x = stor.getContext('2d'); x.drawImage(k, 0, 0); const d = x.getImageData(0, 0, k.width, k.height).data;
      let x0 = 1e9, y0 = 1e9, x1 = 0, y1 = 0; for (let i = 3, n = 0; i < d.length; i += 4, n++) if (d[i] > 150) { const X = n % k.width, Y = (n / k.width) | 0; x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, Y); y1 = Math.max(y1, Y); }
      x0 -= 10; y0 -= 10; const w = x1 + 11 - x0, h = y1 + 11 - y0, s = Math.min(240 / w, 216 / h), liten = document.createElement('canvas'); liten.width = Math.round(w * s); liten.height = Math.round(h * s); const l = liten.getContext('2d'); l.imageSmoothingQuality = 'high'; l.drawImage(stor, x0, y0, w, h, 0, 0, liten.width, liten.height);
      return [stor.toDataURL('image/webp', .82), liten.toDataURL('image/webp', .86)]; }, [modell, vask, N]);
    ['', '-liten'].forEach((e, i) => fs.writeFileSync(path.join(rot, 'plagg', `${id}${e}.webp`), Buffer.from(bilder[i].split(',')[1], 'base64'))); console.log(id);
  }
  await b.close(); tjener.close();
});
