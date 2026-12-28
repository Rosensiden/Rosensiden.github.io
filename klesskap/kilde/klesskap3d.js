// 3D-visning av plaggene i «Mitt klesskap». Bygges til klesskap/visning.js (se klesskap/LESMEG.md).
import {
  WebGLRenderer, Scene, PerspectiveCamera, Color, SRGBColorSpace, NoColorSpace, NeutralToneMapping, PCFShadowMap,
  PMREMGenerator, Mesh, MeshBasicMaterial, MeshStandardMaterial, MeshPhysicalMaterial, SphereGeometry, PlaneGeometry, BackSide, DoubleSide,
  DirectionalLight, TextureLoader, DataTexture, RGBAFormat, RepeatWrapping, LinearFilter, LinearMipmapLinearFilter, CanvasTexture, Vector2, Vector3
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

// Farger per vask: mork/lys er ytterpunktene i slitasjen, kontrast og loft styrer hvor mye den synes.
const GULV = -.565;
const VASK = {
  blaa: { mork: '#29568c', lys: '#d5e5f0', kontrast: 1.15, loft: -0.03, kyper: 0.60, traad: '#b58f55', inni: '#a9bccf', metall: '#c9c6bf', ruhet: 0.34, nagle: '#8f4a2f', laer: '#b98438', trykk: '#5b3a1c' },
  sort: { mork: '#0b0b0d', lys: '#605e62', kontrast: 0.62, loft: -0.10, kyper: 0.34, traad: '#1b1a1d', inni: '#4a474b', metall: '#5d5148', ruhet: 0.45, nagle: '#5d5148', laer: '#1a1b1c', trykk: '#060606' },
  graa: { mork: '#3a3c41', lys: '#d2d3d1', kontrast: 1.10, loft: -0.07, kyper: 0.55, traad: '#5a5c60', inni: '#b4b5b6', metall: '#3b3b41', ruhet: 0.38, nagle: '#3b3b41', laer: '#c07a3e', trykk: '#6a3d1a' }
};

// Kypervev: innslagstråden (lys) stikker fram i skrå rader. RG = normal, B = lyshet.
function vevtekstur() {
  const T = 64, P = 8, N = T * P, h = new Float32Array(N * N), lys = new Float32Array(N * N), rnd = [];
  let s = 1234567; const r = () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;
  for (let i = 0; i < T * 6; i++) rnd.push(r());
  const flekk = Float32Array.from({ length: T * T }, r);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const tx = x / P | 0, ty = y / P | 0, u = (x % P + .5) / P - .5, v = (y % P + .5) / P - .5;
    const innslag = ((tx + ty) & 3) === 0;
    // renningen flyter over tre tråder: høyest midt i flottøren
    const f = (((tx + ty) & 3) - 2 + v * .9) / 1.6;
    const rund = Math.sqrt(Math.max(0, 1 - (innslag ? v : u) ** 2 * 3.4));
    h[y * N + x] = innslag ? .30 + .30 * rund - .3 * u * u : .35 + .62 * rund * (1 - .35 * f * f);
    const slitt = flekk[ty * T + tx];
    lys[y * N + x] = innslag ? .80 + .2 * rnd[ty] : .10 + .22 * rnd[T + tx] + .30 * slitt * slitt * rund;
  }
  const d = new Uint8Array(N * N * 4); let sum = 0;
  for (let i = 0; i < lys.length; i++) sum += lys[i];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const g = (a, b) => h[((b + N) % N) * N + (a + N) % N], i = (y * N + x) * 4;
    d[i] = 128 - (g(x + 1, y) - g(x - 1, y)) * 150; d[i + 1] = 128 - (g(x, y + 1) - g(x, y - 1)) * 150; d[i + 2] = lys[y * N + x] * 255; d[i + 3] = 255;
  }
  const t = new DataTexture(d, N, N, RGBAFormat);
  t.wrapS = t.wrapT = RepeatWrapping; t.magFilter = LinearFilter; t.minFilter = LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  t.userData = { snitt: sum / lys.length };
  return t;
}

function denim(normal, maske, vev, bredde) {
  const u = { tMaske: { value: maske }, tVev: { value: vev }, vevSkala: { value: new Vector2() }, vevSnitt: { value: vev.userData.snitt },
    mork: { value: new Color() }, lys: { value: new Color() }, traad: { value: new Color() }, inni: { value: new Color() }, kontrast: { value: 1 }, loft: { value: 0 }, kyper: { value: .3 } };
  const m = new MeshPhysicalMaterial({ roughness: .92, metalness: 0, normalMap: normal, side: DoubleSide, sheen: .22, sheenRoughness: .55, sheenColor: new Color('#ffffff'), vertexColors: true, specularIntensity: .35 });
  m.userData.u = u;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D tMaske, tVev; uniform vec2 vevSkala; uniform float vevSnitt, kontrast, loft, kyper; uniform vec3 mork, lys, traad, inni;
        vec4 gMaske; vec3 gVev; float gYtre;`)
      .replace('#include <map_fragment>', `
        gYtre = gl_FrontFacing ? 1.0 : 0.0;
        gMaske = texture2D(tMaske, vNormalMapUv);
        gVev = texture2D(tVev, vNormalMapUv * vevSkala).rgb;
        float w = clamp((gMaske.r - .45) * kontrast + .45 + loft, 0.0, 1.0);
        float v = (gVev.b - vevSnitt) * kyper * (0.75 + 0.9 * w * (1.0 - w) * 2.0);
        vec3 c = mix(mork, lys, clamp(w + v, 0.0, 1.0));
        c = mix(c, traad * (0.82 + 0.36 * gVev.b), gMaske.g);
        c *= mix(0.62, 1.0, gMaske.b);
        vec3 ci = inni * (0.86 + (gVev.b - vevSnitt) * -0.55);
        diffuseColor.rgb = mix(ci, c, gYtre);`)
      .replace('#include <color_fragment>', `
        float gAO = mix(vColor.g, vColor.r, gYtre);
        diffuseColor.rgb *= mix(0.62, 1.0, smoothstep(0.0, 0.75, gAO));`)
      .replace('#include <normal_fragment_maps>', `
        vec3 nK = texture2D(normalMap, vNormalMapUv).xyz * 2.0 - 1.0;
        vec2 nV = (gVev.xy * 2.0 - 1.0) * (1.0 - gMaske.g * .6) * .8;
        nK = normalize(vec3(nK.xy * (gYtre * 2.0 - 1.0) * mix(.35, 1.0, gYtre) + nV, nK.z));
        normal = normalize(tbn * nK);`)
      .replace('#include <aomap_fragment>', `
        float aoK = clamp(pow(gAO, 1.15), 0.0, 1.0) * mix(.7, 1.0, gMaske.b);
        reflectedLight.indirectDiffuse *= aoK; sheenSpecularIndirect *= aoK; reflectedLight.indirectSpecular *= aoK;`);
  };
  u.vevSkala.value.set(bredde.x / .0185, bredde.y / .0185);
  return m;
}

function skilt(tegn, w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; tegn(c.getContext('2d'), w, h); const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }
function laertekstur(v) {
  return skilt((x, w, h) => {
    x.fillStyle = v.laer; x.fillRect(0, 0, w, h);
    let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 2600; i++) { x.fillStyle = r() > .5 ? 'rgba(255,235,200,.035)' : 'rgba(40,20,0,.035)'; const a = r() * 14 + 2; x.beginPath(); x.ellipse(r() * w, r() * h, a, a * (.15 + r() * .5), r() * 3, 0, 7); x.fill(); }
    x.strokeStyle = 'rgba(50,25,5,.16)'; for (let i = 0; i < 70; i++) { x.lineWidth = r() * 1.6; const a = r() * w, b = r() * h; x.beginPath(); x.moveTo(a, b); x.quadraticCurveTo(a + r() * 60 - 30, b + r() * 60, a + r() * 120 - 60, b + r() * 110); x.stroke(); }
    x.fillStyle = v.trykk; x.globalAlpha = .82; x.textAlign = 'center';
    x.font = `700 ${h * .13}px "Arial Narrow",Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .25, w * .74);
    x.font = `600 ${h * .062}px Arial,sans-serif`; x.fillText('RELAXED FIT', w / 2, h * .47); x.fillText('CHRIS', w / 2, h * .57);
    x.globalAlpha = .5; x.fillRect(w * .14, h * .80, w * .72, h * .012);
    x.globalAlpha = .75; x.strokeStyle = v.trykk; x.lineWidth = 3; x.setLineDash([11, 7]); x.strokeRect(12, 12, w - 24, h - 24);
  }, 640, 512);
}
const merketekstur = () => skilt((x, w, h) => {
  x.fillStyle = '#f1f0ec'; x.fillRect(0, 0, w, h); x.fillStyle = 'rgba(0,0,0,.035)'; for (let i = 0; i < h; i += 3) x.fillRect(0, i, w, 1);
  x.fillStyle = '#17181a'; x.textAlign = 'center'; x.font = `800 ${h * .25}px Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .56, w * .8);
}, 512, 214);

// Fotostudio: store lysflater som gir myke refleksjoner.
function studio(renderer) {
  const s = new Scene(), g = new PMREMGenerator(renderer);
  s.add(new Mesh(new SphereGeometry(10, 24, 16), new MeshBasicMaterial({ color: new Color(.42, .44, .47), side: BackSide })));
  const flate = (x, y, z, b, h, i) => { const m = new Mesh(new PlaneGeometry(b, h), new MeshBasicMaterial({ color: new Color(i, i, i * 1.01), side: DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  flate(-6, 3, 4.5, 4, 7, 5.2); flate(6.5, 1.5, 2.5, 3, 7, 2.2); flate(0, 8, 0, 7, 7, 2.6); flate(-4, 2, -6.5, 4, 7, 3.4); flate(5, 2, -5.5, 3, 7, 2.6);
  const t = g.fromScene(s, .03).texture; g.dispose(); return t;
}

export async function lagVisning(boks, { base = 'klesskap/', vask = 'blaa', stille = false } = {}) {
  const renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: stille });
  const liten = Math.min(screen.width, screen.height) < 700 || (navigator.deviceMemory || 8) < 4;
  const del = liten || renderer.capabilities.maxTextureSize < 4096 ? '-2k' : '-4k';
  renderer.outputColorSpace = SRGBColorSpace; renderer.toneMapping = NeutralToneMapping; renderer.toneMappingExposure = 1;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
  const scene = new Scene(); scene.environment = studio(renderer); scene.environmentIntensity = .62;
  const kamera = new PerspectiveCamera(24, 1, .05, 20);
  const nokkel = new DirectionalLight('#fff8ef', 2.1); nokkel.position.set(-1.5, 1.5, 2.1); nokkel.castShadow = true;
  nokkel.shadow.mapSize.set(liten ? 1024 : 2048, liten ? 1024 : 2048); Object.assign(nokkel.shadow.camera, { left: -.62, right: .62, top: .66, bottom: -.66, near: .5, far: 6 });
  nokkel.shadow.radius = 5; nokkel.shadow.bias = -.0004; nokkel.shadow.normalBias = .004;
  const kant = new DirectionalLight('#e6efff', .7); kant.position.set(2, .8, -1.8);
  // Lyset følger kameraet, så plagget alltid er godt belyst når det roteres.
  const rigg = new Mesh(); rigg.add(nokkel, nokkel.target, kant, kant.target); scene.add(rigg);

  const tl = new TextureLoader(), hent = (n, cs) => tl.loadAsync(base + n + del + '.webp').then(t => { t.colorSpace = cs; t.flipY = false; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); return t; });
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [glb, normal, maske] = await Promise.all([loader.loadAsync(base + 'jeans.glb'), hent('jeans-normal', NoColorSpace), hent('jeans-maske', NoColorSpace)]);
  const vev = vevtekstur(); vev.anisotropy = 8;
  const mat = {
    denim: denim(normal, maske, vev, { x: 1.452, y: 1.452 * 3328 / 4096 }),
    metall: new MeshStandardMaterial({ metalness: 1, roughness: .35, side: DoubleSide }),
    kobber: new MeshStandardMaterial({ metalness: 1, roughness: .4, side: DoubleSide }),
    laer: new MeshPhysicalMaterial({ roughness: .62, side: DoubleSide }),
    merke: new MeshStandardMaterial({ roughness: .85, map: merketekstur(), side: DoubleSide })
  };
  glb.scene.traverse(o => { if (o.isMesh) { o.material = mat[o.name] || mat[o.parent?.name] || mat.denim; o.castShadow = true; o.receiveShadow = true; } });
  scene.add(glb.scene);
  // Myk skygge under plagget
  const sk = new Mesh(new PlaneGeometry(.95, .62), new MeshBasicMaterial({ transparent: true, depthWrite: false, map: skilt((x, w, h) => { const g = x.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2); g.addColorStop(0, 'rgba(15,35,55,.34)'); g.addColorStop(.45, 'rgba(15,35,55,.14)'); g.addColorStop(1, 'rgba(15,35,55,0)'); x.fillStyle = g; x.fillRect(0, 0, w, h); }, 256, 256) }));
  sk.rotation.x = -Math.PI / 2; sk.position.y = GULV; scene.add(sk);

  const ctl = new OrbitControls(kamera, renderer.domElement);
  Object.assign(ctl, { enableDamping: true, dampingFactor: .07, enablePan: false, minPolarAngle: .35, maxPolarAngle: 2.15, rotateSpeed: .9, zoomToCursor: true, enableZoom: false });
  let avstand = 2.9;
  const kravMaks = () => avstand * 1.05;
  let onsket = false, forrige = 0;
  const tegn = () => { if (!onsket) { onsket = true; requestAnimationFrame(bilde); } };
  let snurr = null;
  function bilde(t) {
    onsket = false;
    const dt = Math.min(.05, (t - forrige) / 1000 || .016); forrige = t; let mer = false;
    if (snurr) { snurr.t += dt / snurr.tid; const e = 1 - (1 - Math.min(1, snurr.t)) ** 3; settVinkel(snurr.fra + (snurr.til - snurr.fra) * e); if (snurr.t >= 1) snurr = null; else mer = true; }
    // Hold siktepunktet på plagget også når man zoomer mot pekeren
    ctl.target.clamp(new Vector3(-.17, -.5, -.1), new Vector3(.17, .5, .1));
    const n = Math.min(1, Math.max(0, (kamera.position.distanceTo(ctl.target) - 1.6) / 1.2)); if (n > 0 && ctl.enableZoom) ctl.target.multiplyScalar(1 - n * .12);
    if (ctl.update()) mer = true;
    rigg.rotation.y = Math.atan2(kamera.position.x - ctl.target.x, kamera.position.z - ctl.target.z);
    kamera.near = Math.max(.02, kamera.position.length() - 1.2); kamera.updateProjectionMatrix();
    renderer.render(scene, kamera); if (mer) tegn();
  }
  function settVinkel(a) { const v = kamera.position.clone().sub(ctl.target), r = Math.hypot(v.x, v.z); kamera.position.set(ctl.target.x + Math.sin(a) * r, kamera.position.y, ctl.target.z + Math.cos(a) * r); }
  const vinkel = () => Math.atan2(kamera.position.x - ctl.target.x, kamera.position.z - ctl.target.z);
  function snuTil(a, tid = .9) { let fra = vinkel(), til = a; til += Math.round((fra - til) / (2 * Math.PI)) * 2 * Math.PI; snurr = { fra, til, t: 0, tid }; tegn(); }
  function storrelse() {
    const b = boks.clientWidth, h = boks.clientHeight; if (!b || !h) return;
    renderer.setPixelRatio(stille ? 2 : Math.min(devicePixelRatio || 1, 2)); renderer.setSize(b, h, false); kamera.aspect = b / h;
    // Plass til hinttekst øverst og knapper nederst
    if (!stille) kamera.setViewOffset(b, h, 0, 13, b, h); kamera.updateProjectionMatrix();
    const t = Math.tan(kamera.fov * Math.PI / 360), luft = stille ? 0 : 94, ny = Math.max(1.17 / (2 * t) * h / (h - luft), .56 / (2 * t * kamera.aspect)) + .12, k = ny / avstand;
    kamera.position.sub(ctl.target).multiplyScalar(k).add(ctl.target); avstand = ny; ctl.minDistance = .42; ctl.maxDistance = kravMaks(); tegn();
  }
  function settVask(n) {
    const v = VASK[n], u = mat.denim.userData.u; if (!v) return;
    for (const k of ['mork', 'lys', 'traad', 'inni']) u[k].value.set(v[k]);
    for (const k of ['kontrast', 'loft', 'kyper']) u[k].value = v[k];
    mat.denim.sheen = n === 'sort' ? .06 : .22; mat.denim.specularIntensity = n === 'sort' ? .15 : .35;
    mat.metall.color.set(v.metall); mat.metall.roughness = v.ruhet; mat.kobber.color.set(v.nagle);
    mat.laer.map?.dispose(); mat.laer.map = laertekstur(v); mat.laer.needsUpdate = true; tegn();
  }
  const el = renderer.domElement; el.style.cssText = 'display:block;width:100%;height:100%';
  kamera.position.set(Math.sin(.42) * avstand, .12, Math.cos(.42) * avstand);
  boks.append(el); settVask(vask); storrelse();
  ctl.addEventListener('change', tegn); ctl.addEventListener('start', () => { snurr = null; });
  // I kortet på siden skal hjul og sveip opp/ned rulle siden. Hjulet zoomer først når man har tatt tak i plagget.
  let fri = false; el.style.touchAction = 'pan-y';
  el.addEventListener('pointerdown', () => { ctl.enableZoom = true; }, true);
  el.addEventListener('pointerleave', e => { if (!fri && e.pointerType === 'mouse') ctl.enableZoom = false; });
  el.addEventListener('webglcontextrestored', tegn);
  const ro = new ResizeObserver(storrelse); ro.observe(boks);
  const zoom = f => { const v = kamera.position.clone().sub(ctl.target), l = Math.min(ctl.maxDistance, Math.max(ctl.minDistance, v.length() * f)); if (f > 1 && l > avstand * .8) ctl.target.multiplyScalar(.3); kamera.position.copy(ctl.target).add(v.setLength(l)); tegn(); };
  await renderer.compileAsync(scene, kamera); renderer.render(scene, kamera);
  return { el, settVask, snuTil, zoom, tegn, drei: d => snuTil((snurr ? snurr.til : vinkel()) + d, .45),
    nullstill() { ctl.target.set(0, 0, 0); kamera.position.setLength(avstand); kamera.position.y = .12; snuTil(.42); },
    fri(paa) { fri = paa; ctl.enableZoom = paa; el.style.touchAction = paa ? 'none' : 'pan-y'; },
    kamera, ctl, renderer, bilde };
}
