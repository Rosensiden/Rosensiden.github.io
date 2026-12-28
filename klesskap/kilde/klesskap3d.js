// 3D-visningen av klesskapet og prøverommet. Bygges til klesskap/visning.js (se klesskap/LESMEG.md).
import {
  WebGLRenderer, WebGLRenderTarget, Scene, Group, Object3D, PerspectiveCamera, OrthographicCamera, Color, SRGBColorSpace, NoColorSpace, NoToneMapping, PCFShadowMap, DepthTexture, UnsignedIntType,
  PMREMGenerator, Mesh, InstancedMesh, MeshBasicMaterial, MeshStandardMaterial, MeshPhysicalMaterial, ShaderMaterial, SphereGeometry, PlaneGeometry, BackSide, DoubleSide,
  DirectionalLight, TextureLoader, RedFormat, RGBAFormat, HalfFloatType, FloatType, LinearFilter, NearestFilter, Vector2, Vector3, Matrix4, NoBlending, GLSL3
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { SNITT, denim, vevtekstur, kordtekstur, traad, skilt, laertekstur, merketekstur, pregtekstur } from './stoff-denim.js';
import { strikk, strikketekstur, teddy, teddytekstur, lagdelt } from './stoff-strikk.js';
import { VASK, TOPP, SKRIFT, SKRIFTB } from './utseende.js';

const VERSJON = '?v=5'; // økes når modellen eller teksturene endres, så nettleseren ikke blander gammelt og nytt
// Utsnitt: midten av det som vises, høyde, bredde og hvor gulvet er (meter)
const RAMMER = {
  figur: { midt: [0, .925, .02], h: 1.98, b: .92, gulv: 0, sk: [.62, .44], gr: [.30, .93, .22] },
  bukse: { midt: [0, 0, 0], h: 1.17, b: .56, gulv: -.556, sk: [.95, .62], gr: [.17, .50, .10] },
  topp: { midt: [0, 1.195, .02], h: .90, b: .84, gulv: .80, sk: [.95, .5], gr: [.30, .36, .12] }
};

// Fotostudio: store lysflater rundt plagget, mørkt gulv og mørke flater som gir form til metall og folder.
function studio(renderer) {
  const s = new Scene(), g = new PMREMGenerator(renderer);
  s.add(new Mesh(new SphereGeometry(10, 24, 16), new MeshBasicMaterial({ color: new Color(.51, .51, .515), side: BackSide })));
  const flate = (x, y, z, b, h, i, f = [1, 1, 1]) => { const m = new Mesh(new PlaneGeometry(b, h), new MeshBasicMaterial({ color: new Color(i * f[0], i * f[1], i * f[2]), side: DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  flate(-4.6, 2.6, 6, 5, 7, 3.9); flate(5.2, 1.6, 5.4, 4, 7, 3.3); flate(0, 8, 1, 8, 7, 1.9); flate(-6, 1.5, -5.5, 3, 7, 2.2); flate(6, 1.5, -5.5, 3, 7, 2.2); flate(0, -8, 0, 12, 12, .28);
  const t = g.fromScene(s, .02).texture; g.dispose(); return t;
}
const nakke = (v, tekst) => skilt((x, w, h) => { x.fillStyle = v; x.fillRect(0, 0, w, h); for (let i = 0; i < h; i += 4) { x.fillStyle = i % 8 ? 'rgba(0,0,0,.045)' : 'rgba(255,255,255,.35)'; x.fillRect(0, i, w, 2); } x.fillStyle = parseInt(v.slice(1, 3), 16) < 120 ? '#e9e7e2' : '#1b1c1f'; x.textAlign = 'center'; x.textBaseline = 'middle'; const l = tekst.split('|'); l.forEach((t, i) => { x.font = `800 ${h * (i ? .17 : .34)}px "Arial Narrow",Arial,sans-serif`; x.fillText(t, w / 2, h * (l.length > 1 ? .40 + i * .32 : .52), w * .7); }); }, 640, 234);
// Den broderte skriften på teddygenseren, tegnet fra skrifttypen Damion (SIL Open Font License)
const broderi = () => skilt((x, w, h) => { const p = new Path2D(SKRIFT); x.clearRect(0, 0, w, h); x.save(); const k = Math.min(w * .97 / SKRIFTB, h / 560); x.translate(w * .5 - SKRIFTB * k * .5, h * .70); x.scale(k, k); x.fillStyle = '#08080a'; x.fill(p); x.lineWidth = 5; x.lineJoin = 'round'; x.strokeStyle = '#08080a'; x.stroke(p); x.restore();
  x.globalCompositeOperation = 'source-atop'; x.strokeStyle = 'rgba(120,120,130,.16)'; x.lineWidth = 1.4; for (let i = -h; i < w + h; i += 4.6) { x.beginPath(); x.moveTo(i, h); x.lineTo(i + h * .4, 0); x.stroke(); } }, 1024, 208);

export async function lagVisning(boks, { base = 'klesskap/', stille = false } = {}) {
  const renderer = new WebGLRenderer({ antialias: false, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: stille });
  const liten = Math.min(screen.width, screen.height) < 700 || (navigator.deviceMemory || 8) < 4 || renderer.capabilities.maxTextureSize < 6144;
  renderer.outputColorSpace = SRGBColorSpace; renderer.toneMapping = NoToneMapping;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
  const scene = new Scene(); scene.environment = studio(renderer); scene.environmentIntensity = .56;
  const kamera = new PerspectiveCamera(24, 1, .05, 20);
  const NOKKEL = new Vector3(-.75, 1.2, 2.8), nokkel = new DirectionalLight('#ffffff', 1.24); nokkel.position.copy(NOKKEL); nokkel.castShadow = true;
  nokkel.shadow.mapSize.set(liten ? 1536 : 3072, liten ? 1536 : 3072); nokkel.shadow.bias = -.0003; nokkel.shadow.normalBias = .0016;
  const kant = new DirectionalLight('#eef4ff', .40); kant.position.set(2.2, .7, -1.2);
  // Lyset følger kameraet, så plagget alltid er godt belyst når det roteres.
  const rigg = new Object3D(); rigg.add(nokkel, nokkel.target, kant, kant.target); scene.add(rigg);

  // ---------- henting ----------
  const tl = new TextureLoader(), an = Math.min(8, renderer.capabilities.getMaxAnisotropy()), loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), mipper = [];
  const hent = (n, enkanal) => tl.loadAsync(`${base}${n}-${liten ? '2k' : '4k'}.webp${VERSJON}`).then(t => { t.colorSpace = NoColorSpace; t.flipY = false; t.anisotropy = an; if (enkanal) t.format = RedFormat; return t; });
  const modell = n => loader.loadAsync(`${base}${n}.glb${VERSJON}`).then(g => g.scene);
  const en = f => { const m = new Map(); return (k, ...r) => { if (!m.has(k)) { const p = f(k, ...r); m.set(k, p); p.catch?.(() => m.delete(k)); } return m.get(k); }; };   // hver ting hentes bare én gang
  const metall = (farge, ruhet) => { const m = new MeshStandardMaterial({ color: farge, metalness: 1, roughness: ruhet, side: DoubleSide, vertexColors: true }); m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb *= mix(.35, 1.0, vColor.r);'); }; return m; };
  const vev = en(snitt => { const t = (snitt === 'kord' ? kordtekstur : vevtekstur)(renderer, liten ? 1024 : 2048); t.anisotropy = an; return t; });
  // Bukser: samme stoff og teksturer enten buksa henger alene eller sitter på figuren
  const buksestoff = en(async snitt => {
    const [slit, nx, ny, hul, vask] = await Promise.all([hent(snitt + '-maske', 1), hent(snitt + '-normal', 1), hent(snitt + '-normal-y', 1), hent(snitt + '-skygge', 1), hent(snitt + '-vask')]);
    const mat = { denim: denim({ slit, nx, ny, hul, vask }, vev(snitt), SNITT[snitt]), sting: traad(false), trens: traad(true), metall: metall('#ffffff', .35), kobber: metall('#ffffff', .4),
      knapp: new MeshStandardMaterial({ metalness: 1, roughness: .38, side: DoubleSide, bumpMap: pregtekstur(), bumpScale: 1.6 }), laer: new MeshPhysicalMaterial({ roughness: .7, side: DoubleSide, specularIntensity: .6 }),
      merke: new MeshStandardMaterial({ roughness: .85, map: merketekstur(snitt === 'kord' ? 'PANTS STUDIO' : undefined), alphaTest: .5, side: DoubleSide, emissive: new Color('#ffffff'), emissiveIntensity: .12 }) };
    mipper.push(mat.denim.userData.u.mip); return mat;
  });
  const settVask = (mat, n) => {
    const lm = mat.merke.userData; lm.lys ||= mat.merke.map; mat.merke.map = VASK[n].merke ? (lm.mork ||= nakke(VASK[n].merke, 'JACK&JONES')) : lm.lys; mat.merke.emissiveIntensity = VASK[n].merke ? 0 : .12;   // lappen i livet er mørk på noen av buksene
    const v = VASK[n], u = mat.denim.userData.u; if (!v || mat.vask === n) return; mat.vask = n;
    v.rampe.forEach((c, i) => { const k = new Color().setStyle(c, NoColorSpace); u.rampe.value[i].set(k.r, k.g, k.b); });
    u.felt.value.fromArray(v.felt); u.mengde.value.set(v.loft, v.vask, v.slit, v.vev); u.inni.value.set(v.inni);
    mat.sting.userData.u.traadF.value.set(v.traad); mat.trens.userData.u.traadF.value.set(v.trens);
    mat.denim.sheen = v.lin; mat.denim.sheenColor.setRGB(...v.skinn); mat.metall.color.set(v.metall); mat.metall.roughness = v.ruhet; mat.kobber.color.set(v.nagle); mat.knapp.color.set(v.knapp); mat.knapp.roughness = v.ruhet;
    mat.laer.map?.dispose(); mat.laer.map = laertekstur(v); mat.laer.needsUpdate = true;
  };
  const pynt = (rot, mat, reserve) => { rot.traverse(o => { if (!o.isMesh) return; const n = mat[o.name] ? o.name : o.parent?.name; o.material = mat[n] || mat[reserve]; const tr = n === 'sting' || n === 'trens' || n === 'broderi'; o.castShadow = !tr; o.receiveShadow = true; if (tr) o.renderOrder = n === 'trens' ? 3 : 2; }); return rot; };
  const bukse = en(async navn => { const snitt = navn.split('-')[0], [g, mat] = await Promise.all([modell(navn), buksestoff(snitt)]); pynt(g, mat, 'denim'); g.userData.mat = mat; return g; });
  // Overdeler
  const masker = en((k, v) => { const [type, b, h, r, a] = k.split('|'); return strikketekstur(renderer, type, liten ? 512 : 1024, { bredde: +b, hoyde: +h, retter: +r || 2, andel: +a || 0, relieff: v }); }), ribbe = m => m && masker(`ribb|${m.join('|')}`, .5);
  const kroller = en(() => teddytekstur(renderer, liten ? 512 : 1024));
  const overdel = en(async navn => {
    const v = TOPP[navn.replace('-under', '')], g = await modell(navn), mat = { sting: traad(false), trens: traad(true), metall: metall(v.metall || '#d0d0d0', .30), loper: metall(v.metall || '#d0d0d0', .26), baand: new MeshStandardMaterial({ color: v.baand || '#333', roughness: .9, side: DoubleSide }),
      merke: new MeshStandardMaterial({ roughness: .85, map: nakke(v.merke || '#eeeeee', v.navn || 'JACK & JONES'), side: DoubleSide }) };
    if (navn.endsWith('-under')) { mat.sting.polygonOffsetFactor = 0; mat.sting.polygonOffsetUnits = -1; }   // ellers skinner sømmene på T-skjorta gjennom genseren når figuren er liten på skjermen
    if (v.traad) { mat.sting.userData.u.traadF.value.set(v.traad); mat.trens.userData.u.traadF.value.set(v.trens || v.traad); }
    if (v.broderi) mat.broderi = new MeshPhysicalMaterial({ roughness: .8, specularIntensity: .25, map: broderi(), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -6 });
    const [mb, mh] = v.maske || [.7, .55], a = masker(`glatt|${mb}|${mh}`, .5);
    if (v.stoff === 'teddy') mat.stoff = teddy({ ...v, tekstur: kroller(0), a });
    else mat.stoff = strikk({ ...v, trykk: v.trykk && !navn.endsWith('-under') && { ...v.trykk, kart: await hent(v.trykk.kart, 1) }, a: v.monster ? masker(`${v.monster}|${mb}|${mh}|${v.retter || 2}|${v.andel || 0}`, .5) : a, b: ribbe(v.ribbmaske), c: ribbe(v.krageribb) });
    mipper.push(mat.stoff.userData.u.mip); let tann, tenner; const bort = [];
    g.traverse(o => { const n = o.name || o.parent?.name; if (n === 'tann' && o.isMesh) { tann = o; bort.push(o); } if (n === 'tenner' && o.isPoints) { tenner = o; bort.push(o); } });
    pynt(g, mat, 'stoff');
    if (v.stoff === 'teddy') { // luven er mange lag av samme form. En enkel, usynlig kopi kaster skyggen
      const l = []; g.traverse(o => { if (o.isMesh && o.material === mat.stoff) l.push(o); });
      for (const o of l) { const k = new Mesh(o.geometry, new MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: DoubleSide })); k.castShadow = true; o.add(k); o.geometry = lagdelt(o.geometry, liten ? 10 : 18); o.frustumCulled = false; o.castShadow = false; }
    }
    if (tenner) { // glidelåsens tenner: én form, mange kopier
      tenner.updateWorldMatrix(true, false); tann.updateWorldMatrix(true, false); const P = tenner.geometry.attributes, n = P.position.count, im = new InstancedMesh(tann.geometry.clone().applyMatrix4(tann.matrixWorld), mat.metall, n), M = new Matrix4(), c = new Vector3(), m = new Vector3(), b = new Vector3(), t = new Vector3();
      for (let i = 0; i < n; i++) { c.fromBufferAttribute(P.position, i).applyMatrix4(tenner.matrixWorld); m.fromBufferAttribute(P.normal, i).normalize(); b.fromBufferAttribute(P.tangent, i); b.addScaledVector(m, -b.dot(m)).normalize(); t.crossVectors(m, b); M.makeBasis(b, t, m).setPosition(c); im.setMatrixAt(i, M); }
      im.castShadow = im.receiveShadow = true; im.frustumCulled = false; g.add(im);
    }
    for (const o of bort) o.removeFromParent(); g.userData.mat = mat; return g;
  });
  // Figuren tegnes ikke der klærne alltid dekker den. Hvor det er, ligger i fargene i figur.glb (kilde/dekke.py): g = genser, b = bukse, a = T-skjorte
  const dekk = { value: new Vector3() };                                             // x = bukse, y = T-skjorte, z = genser
  const figur = en(async () => { const g = await modell('figur'), m = new MeshPhysicalMaterial({ color: '#d8d2ca', roughness: .58, vertexColors: true, sheen: .25, sheenRoughness: .6, sheenColor: new Color('#ffffff'), specularIntensity: .5 });
    m.onBeforeCompile = s => { s.uniforms.dekk = dekk; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 dekk;').replace('#include <color_fragment>', 'float gAO = vColor.r; if (max(max(vColor.b * dekk.x, vColor.a * dekk.y), vColor.g * dekk.z) > .98) discard;').replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= max(gAO, gAO * gAO * .4 + .6 * gAO); reflectedLight.indirectSpecular *= gAO;'); };
    g.traverse(o => { if (o.isMesh) { o.material = m; o.castShadow = o.receiveShadow = true; } }); return g; });

  // ---------- gulv ----------
  const flekk = (map, b, d) => { const m = new Mesh(new PlaneGeometry(b, d), new MeshBasicMaterial({ transparent: true, depthWrite: false, color: '#0f2337', ...map })); m.rotation.x = -Math.PI / 2; m.renderOrder = -2; m.visible = false; scene.add(m); return m; };
  const sk = flekk({ color: '#ffffff', map: skilt((x, w, h) => { const g = x.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2); g.addColorStop(0, 'rgba(15,35,55,.34)'); g.addColorStop(.45, 'rgba(15,35,55,.14)'); g.addColorStop(1, 'rgba(15,35,55,0)'); x.fillStyle = g; x.fillRect(0, 0, w, h); }, 256, 256) }, 1, 1);
  const fotsk = flekk({ opacity: .62 }, 1.6, 1.6); fotsk.position.y = -.001;     // regnet ut på forhånd for figuren, se kilde/gulv.py
  tl.load(`${base}gulv.webp${VERSJON}`, t => { t.colorSpace = NoColorSpace; fotsk.material.alphaMap = t; fotsk.material.needsUpdate = true; fotsk.userData.klar = true; fotsk.visible = ramme === RAMMER.figur && !!scene.userData.ramme; tegn(); });

  // ---------- bildet ----------
  // Bygges opp av mange delbilder når kameraet står stille: glatte kanter, skarp vev og myke skygger.
  const rt = o => new WebGLRenderTarget(4, 4, { type: HalfFloatType, format: RGBAFormat, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, ...o });
  const flytt = renderer.extensions.has('EXT_color_buffer_float'), dybde = new DepthTexture(4, 4, UnsignedIntType), del = rt({ samples: 4, depthBuffer: true, depthTexture: dybde }); let A = rt({ type: flytt ? FloatType : HalfFloatType, minFilter: NearestFilter, magFilter: NearestFilter }), B = A.clone();
  const skjerm = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({ glslVersion: GLSL3, depthTest: false, depthWrite: false, blending: NoBlending, uniforms: { t: { value: null }, f: { value: null }, dyb: { value: dybde }, v: { value: 1 }, ut: { value: 0 }, skarp: { value: .55 }, iP: { value: new Matrix4() }, P: { value: new Matrix4() }, fro: { value: 0 }, naer: { value: 1 } },
    vertexShader: 'out vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy * 2.0, 0.0, 1.0); }',
    fragmentShader: `in vec2 vUv; uniform sampler2D t, f; uniform highp sampler2D dyb; uniform mat4 iP, P; uniform float v, skarp, fro, naer; uniform int ut; layout(location = 0) out highp vec4 o;
      vec3 sted(vec2 u){ vec4 c = iP * vec4(u * 2.0 - 1.0, textureLod(dyb, u, 0.0).r * 2.0 - 1.0, 1.0); return c.xyz / c.w; }
      float hs(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
      // skygge der plaggene ligger nær hverandre og kroppen, målt i dybdebildet
      float krok(vec2 u){ vec2 e = 1.0 / vec2(textureSize(dyb, 0)); vec3 p = sted(u), a = sted(u + vec2(e.x, 0.0)) - p, b = p - sted(u - vec2(e.x, 0.0)), c = sted(u + vec2(0.0, e.y)) - p, d = p - sted(u - vec2(0.0, e.y));
        vec3 n = normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(c.z) < abs(d.z) ? c : d)); float s = 0.0, w = hs(vec3(gl_FragCoord.xy, fro)) * 6.2832, k = hs(vec3(gl_FragCoord.yx + 7.0, fro + 3.0)); vec2 r = vec2(P[0][0], P[1][1]) * .5 / -p.z;
        for (int i = 0; i < 7; i++) { float R = .070 * pow((float(i) + k) / 7.0, 1.6) + .0012, q = w + float(i) * 2.399; vec3 g = sted(u + vec2(cos(q), sin(q)) * R * r) - p; float l2 = dot(g, g); s += max(0.0, dot(g, n) - .0010 - .02 * R) / (l2 + 2e-5) * R * smoothstep(.0064, .0016, l2); }
        return max(0.0, 1.0 - s * .30); }
      void main(){ if (ut == 0) { vec4 a = texture(t, vUv); if (a.a > .5 && textureLod(dyb, vUv, 0.0).r < .99999) a.rgb *= mix(vec3(1.0), vec3(krok(vUv)), .85); o = v >= 1.0 ? a : mix(texture(f, vUv), a, v); return; }
        vec4 c = texture(t, vUv); ivec2 p = ivec2(gl_FragCoord.xy), mx = textureSize(t, 0) - 1; vec4 s = vec4(0.0);
        s += texelFetch(t, clamp(p + ivec2(1, 0), ivec2(0), mx), 0); s += texelFetch(t, clamp(p - ivec2(1, 0), ivec2(0), mx), 0); s += texelFetch(t, clamp(p + ivec2(0, 1), ivec2(0), mx), 0); s += texelFetch(t, clamp(p - ivec2(0, 1), ivec2(0), mx), 0);
        if (c.a > .999 && s.a > 3.99) c.rgb = max(c.rgb * .35, c.rgb + (c.rgb - s.rgb * .25) * skarp);
        vec3 k = c.rgb / max(c.a, .0001); vec3 h = max(k - .72, 0.0); k = min(k, .72) + .28 * (1.0 - exp(-h / .28));
        k = mix(k * 12.92, 1.055 * pow(max(k, vec3(.0001)), vec3(1.0 / 2.4)) - .055, step(.0031308, k)); o = vec4(k * c.a, c.a); }` }));
  skjerm.frustumCulled = false; const sScene = new Scene(), sKam = new OrthographicCamera(); sScene.add(skjerm); const su = skjerm.material.uniforms;

  const ctl = new OrbitControls(kamera, renderer.domElement);
  Object.assign(ctl, { enableDamping: true, dampingFactor: .07, enablePan: true, screenSpacePanning: true, panSpeed: .8, minPolarAngle: .35, maxPolarAngle: 2.15, rotateSpeed: .9, zoomToCursor: true, enableZoom: false });
  let ramme = RAMMER.figur, avstand = 2.9, BR = 1, HO = 1, forskyv = 0; const midt = new Vector3(...ramme.midt);
  // trinn = hvor mye kvaliteten er senket på trege maskiner (0 = full kvalitet)
  let trinn = 0, treg = 0, kjede = false;
  const maksDel = () => [liten ? 32 : 48, 20, 8][trinn];
  let onsket = false, forrige = 0, nr = 0;
  const be = () => { if (!onsket) { onsket = true; requestAnimationFrame(bilde); } };
  const tegn = () => { nr = 0; be(); };
  let snurr = null; const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
  function delbilde(n) {
    // liten forskyvning av kamera og lampe for hvert delbilde
    const jx = n ? halton(n, 2) - .5 : 0, jy = n ? halton(n, 3) - .5 : 0, a = halton(n, 5) * 6.2832, r = n ? Math.sqrt(halton(n, 7)) * .62 : 0, pr = renderer.getPixelRatio();
    kamera.setViewOffset(BR, HO, jx / pr, forskyv + jy / pr, BR, HO);
    nokkel.position.copy(NOKKEL); nokkel.position.x += Math.cos(a) * r; nokkel.position.y += Math.sin(a) * r * .9;
    for (const m of mipper) m.value = n ? .6 : .9; renderer.setRenderTarget(del); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(scene, kamera);
    su.iP.value.copy(kamera.projectionMatrixInverse); su.P.value.copy(kamera.projectionMatrix); su.fro.value = n;
    su.ut.value = 0; su.t.value = del.texture; su.f.value = B.texture; su.v.value = 1 / (n + 1); renderer.setRenderTarget(A); renderer.render(sScene, sKam);
    su.ut.value = 1; su.t.value = A.texture; renderer.setRenderTarget(null); renderer.render(sScene, sKam); [A, B] = [B, A];
  }
  const v0 = new Vector3(), v1 = new Vector3();
  function bilde(t) {
    onsket = false;
    const ms = t - forrige, dt = Math.min(.05, ms / 1000 || .016); forrige = t; let mer = false;
    // Går det tregt flere bilder på rad, senkes oppløsningen, så det alltid er lett å snu på plagget.
    if (kjede && !stille && !document.hidden) { treg = ms > 60 ? treg + (ms > 250 ? 3 : 1) : Math.max(0, treg - 2); if (treg > 8 && trinn < 2) { trinn++; treg = 0; storrelse(); } }
    if (snurr) { snurr.t += dt / snurr.tid; const e = 1 - (1 - Math.min(1, snurr.t)) ** 3; settVinkel(snurr.fra + (snurr.til - snurr.fra) * e); if (snurr.t >= 1) snurr = null; else mer = true; }
    // Hold siktepunktet på plagget også når man zoomer mot pekeren
    const [gx, gy, gz] = ramme.gr; ctl.target.clamp(v0.set(midt.x - gx, midt.y - gy, midt.z - gz), v1.set(midt.x + gx, midt.y + gy, midt.z + gz));
    const l = kamera.position.distanceTo(ctl.target), n = Math.min(1, Math.max(0, (l / avstand - .55) / .42)); if (n > 0 && ctl.enableZoom) ctl.target.lerp(midt, n * .12);
    if (ctl.update()) mer = true;
    rigg.position.copy(midt); scene.environmentRotation.y = rigg.rotation.y = Math.atan2(kamera.position.x - ctl.target.x, kamera.position.z - ctl.target.z);
    const d = kamera.position.distanceTo(midt); kamera.near = Math.max(.02, d - ramme.h * .75); kamera.far = d + 2.5; if (mer) nr = 0;
    delbilde(nr); nr++; kjede = mer || (nr < maksDel() && !stille); if (kjede) be();
  }
  function settVinkel(a) { const v = kamera.position.clone().sub(ctl.target), r = Math.hypot(v.x, v.z); kamera.position.set(ctl.target.x + Math.sin(a) * r, kamera.position.y, ctl.target.z + Math.cos(a) * r); }
  const vinkel = () => Math.atan2(kamera.position.x - ctl.target.x, kamera.position.z - ctl.target.z);
  function snuTil(a, tid = .9) { let fra = vinkel(), til = a; til += Math.round((fra - til) / (2 * Math.PI)) * 2 * Math.PI; snurr = { fra, til, t: 0, tid }; tegn(); }
  function storrelse() {
    const b = boks.clientWidth, h = boks.clientHeight; if (!b || !h) return;
    renderer.setPixelRatio(stille ? 2 : Math.max(.75, Math.min(devicePixelRatio || 1, 2, Math.sqrt((liten ? 2.4e6 : 5e6) / (b * h))) * [1, .72, .5][trinn])); renderer.setSize(b, h, false); kamera.aspect = b / h; BR = b; HO = h; forskyv = stille ? 0 : 4;
    const d = renderer.getDrawingBufferSize(new Vector2()); for (const r of [del, A, B]) r.setSize(d.x, d.y);
    // Plass til knappene øverst og nederst
    const t = Math.tan(kamera.fov * Math.PI / 360), luft = stille ? 0 : 118, ny = Math.max(ramme.h / (2 * t) * h / (h - luft), ramme.b / (2 * t * kamera.aspect)) + .12, k = ny / avstand;
    kamera.position.sub(ctl.target).multiplyScalar(k).add(ctl.target); avstand = ny; ctl.minDistance = .36; ctl.maxDistance = avstand * 1.05; tegn();
  }
  function settRamme(n) {
    const ny = RAMMER[n]; if (ny === ramme && scene.userData.ramme) return; const a = vinkel(), forst = !scene.userData.ramme; scene.userData.ramme = n; ramme = ny; midt.set(...ny.midt);
    const m = ny.h / 2 + .06, x = Math.max(ny.b / 2 + .12, .5); Object.assign(nokkel.shadow.camera, { left: -x, right: x, top: m, bottom: -m, near: .5, far: 6.5 }); nokkel.shadow.camera.updateProjectionMatrix();
    sk.position.set(0, ny.gulv - .002, ny.midt[2]); sk.scale.set(ny.sk[0], ny.sk[1], 1); sk.visible = n !== 'figur'; fotsk.visible = n === 'figur' && !!fotsk.userData.klar;
    ctl.target.copy(midt); kamera.position.set(Math.sin(forst ? .42 : a) * avstand, .12, Math.cos(forst ? .42 : a) * avstand).setLength(avstand).add(midt); storrelse();
  }
  const el = renderer.domElement; el.style.cssText = 'display:block;width:100%;height:100%'; boks.append(el);

  // ---------- hva som vises ----------
  // o = { figur: true, bukse: {modell, vask}, topp: 'scuba', tskjorte: 'luca' } eller { bukse: … } / { topp: … } alene
  const paa = new Group(); scene.add(paa); let runde = 0, naa = null, fokus = null;
  const FOKUS = { genser: new Vector3(0, 1.24, .05), tskjorte: new Vector3(0, 1.24, .05), bukse: new Vector3(0, .62, .04) };
  async function vis(o) {
    const min = ++runde, liste = [];
    if (o.figur) liste.push(figur(0));
    if (o.bukse) liste.push(bukse(o.bukse.modell + (o.figur ? '-paa' : '')));
    if (o.topp) liste.push(overdel(o.topp));
    if (o.tskjorte) liste.push(overdel(o.tskjorte + (o.topp ? '-under' : '')));
    const g = await Promise.all(liste); if (min !== runde) return false;                 // noe nyere er valgt i mellomtiden
    fokus = o.fokus;
    if (o.bukse) { const b = g[o.figur ? 1 : 0]; settVask(b.userData.mat, o.bukse.vask); const dekket = !!(o.figur && (o.topp || o.tskjorte)); b.traverse(m => { if (m.isMesh && ['knapp', 'metall', 'kobber', 'laer', 'merke'].some(n => m.material === b.userData.mat[n])) m.visible = !dekket; }); }   // knapp og nagler ville stukket gjennom tynt stoff
    dekk.value.set(+!!o.bukse, +!!o.tskjorte, +!!o.topp);
    if (o.bukse) { const m = g[o.figur ? 1 : 0].userData.mat; for (const u of [m.denim, m.sting, m.trens]) u.userData.u.kutt.value = o.figur && (o.topp || o.tskjorte) ? .935 : 9; }
    if (o.topp && o.tskjorte) { const u = g[g.length - 1].userData.mat, a = [.905, TOPP[o.topp].aapen || 1.42]; u.stoff.userData.u.dekket.value.set(...a); }
    paa.clear(); paa.add(...g); settRamme(o.figur ? 'figur' : o.bukse ? 'bukse' : 'topp'); naa = o; await renderer.compileAsync(scene, kamera); if (min === runde) tegn(); return true;
  }
  ctl.addEventListener('change', tegn); ctl.addEventListener('start', () => { snurr = null; });
  // I kortet på siden skal hjul og sveip opp/ned rulle siden. Hjulet zoomer først når man har tatt tak i plagget.
  let fri = false; el.style.touchAction = 'pan-y';
  el.addEventListener('pointerdown', () => { ctl.enableZoom = true; }, true);
  el.addEventListener('pointerleave', e => { if (!fri && e.pointerType === 'mouse') ctl.enableZoom = false; });
  el.addEventListener('webglcontextrestored', tegn);
  const ro = new ResizeObserver(storrelse); ro.observe(boks);
  // På figuren zoomer knappen inn mot plagget man valgte sist
  const zoom = f => { if (f < 1 && ramme === RAMMER.figur && FOKUS[fokus]) { const p = FOKUS[fokus].clone().sub(ctl.target).multiplyScalar(.55); p.x = p.z = 0; ctl.target.add(p); kamera.position.add(p); }
    const v = kamera.position.clone().sub(ctl.target), l = Math.min(ctl.maxDistance, Math.max(ctl.minDistance, v.length() * f)); if (f > 1 && l > avstand * .8) ctl.target.lerp(midt, .7); kamera.position.copy(ctl.target).add(v.setLength(l)); tegn(); };
  return { el, vis, snuTil, zoom, tegn, drei: d => snuTil((snurr ? snurr.til : vinkel()) + d, .45),
    nullstill() { ctl.target.copy(midt); kamera.position.sub(midt).setLength(avstand).add(midt); kamera.position.y = midt.y + .12; snuTil(.42); },
    fri(paa) { fri = paa; ctl.enableZoom = paa; el.style.touchAction = paa ? 'none' : 'pan-y'; },
    // Lite bilde av antrekket rett forfra, til listen over lagrede antrekk
    foto(b = 200, h = 400) {
      const p = kamera.position.clone(), t = ctl.target.clone(), H = renderer.domElement.height, B = renderer.domElement.width, k = document.createElement('canvas'), d = Math.tan(kamera.fov * Math.PI / 360); k.width = b; k.height = h;
      const a = avstand * 1.02; ctl.target.copy(midt); kamera.position.set(Math.sin(.3) * a, .10, Math.cos(.3) * a).add(midt); kamera.lookAt(midt); rigg.position.copy(midt); scene.environmentRotation.y = rigg.rotation.y = .3; kamera.near = .3; kamera.far = a + 2.5;
      for (let i = 0; i < 8; i++) delbilde(i); const hp = Math.min(H, (ramme.h + .05) / (2 * d * a) * H), bp = hp * b / h; k.getContext('2d').drawImage(renderer.domElement, (B - bp) / 2, (H - hp) / 2 - forskyv * renderer.getPixelRatio(), bp, hp, 0, 0, b, h);
      kamera.position.copy(p); ctl.target.copy(t); kamera.lookAt(t); nr = 0; bilde(performance.now()); return k.toDataURL('image/webp', .86);
    },
    kamera, ctl, renderer, su, bilde, ferdig(n = 48) { nr = 0; bilde(0); for (let i = 1; i < n; i++) delbilde(i); }, scene, nokkel, kant, rigg, get naa() { return naa; } };
}
