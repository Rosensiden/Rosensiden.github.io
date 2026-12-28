// 3D-visning av plaggene i «Mitt klesskap». Bygges til klesskap/visning.js (se klesskap/LESMEG.md).
import {
  WebGLRenderer, WebGLRenderTarget, Scene, PerspectiveCamera, OrthographicCamera, Color, SRGBColorSpace, NoColorSpace, NoToneMapping, PCFShadowMap,
  PMREMGenerator, Mesh, MeshBasicMaterial, MeshStandardMaterial, MeshPhysicalMaterial, ShaderMaterial, RawShaderMaterial, SphereGeometry, PlaneGeometry, BackSide, DoubleSide,
  DirectionalLight, TextureLoader, RedFormat, RGBAFormat, HalfFloatType, FloatType, UnsignedByteType, RepeatWrapping, LinearFilter, NearestFilter, LinearMipmapLinearFilter,
  CanvasTexture, Vector2, Vector3, Vector4, NoBlending, GLSL3
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const VERSJON = '?v=2'; // økes når modellen eller teksturene endres, så nettleseren ikke blander gammelt og nytt
const GULV = -.556, ATLAS = { x: 1.4826667, y: 1.112 };
// Farger per vask. rampe = farge fra mørkest til lysest slitasje, felt = hvilket vaskemønster som brukes.
const VASK = {
  blaa: { rampe: ['#283a62', '#556c96', '#899ebc', '#bbcada', '#e6eff5'], felt: [1, 0], loft: 0, vask: 1, slit: 1, vev: 1, traad: '#d2b57e', trens: '#cda869', inni: '#a9b6c6', metall: '#c4c1ba', ruhet: .36, nagle: '#7c4433', knapp: '#bdbab3', laer: '#c4965a', trykk: '#5b3a1c', lin: .035, skinn: [.72, .86, 1] },
  sort: { rampe: ['#0e0a0f', '#19151a', '#252127', '#373339', '#5f5b60'], felt: [1, 0], loft: -.03, vask: .22, slit: .85, vev: .9, traad: '#1c1a1e', trens: '#1c1a1e', inni: '#3a383c', metall: '#6a5a4c', ruhet: .42, nagle: '#6a5a4c', knapp: '#6d5a48', laer: '#1a1a1b', trykk: '#070707', lin: .07, skinn: [.95, .80, 1] },
  graa: { rampe: ['#2a292c', '#525154', '#7c7c7d', '#adacab', '#dcdcda'], felt: [0, 1], loft: 0, vask: 1, slit: 1, vev: 1, traad: '#626265', trens: '#626265', inni: '#a9a9aa', metall: '#5a5a5e', ruhet: .40, nagle: '#47474b', knapp: '#4a4a4e', laer: '#b87a42', trykk: '#5f3a1c', lin: .035, skinn: [1, .98, 1] }
};

const FYLL = 'out vec2 vUv; in vec3 position; in vec2 uv; void main(){ vUv = uv; gl_Position = vec4(position.xy * 2.0, 0.0, 1.0); }';
const flateGeo = new PlaneGeometry(1, 1);

// Kypervev 3/1 tegnet tråd for tråd på skjermkortet: RG = normal, B = lyshet, A = tykke og tynne tråder.
const REN = 144, INN = 100, REN_MM = .377, INN_MM = .54;
function vevtekstur(renderer, N) {
  const rt = new WebGLRenderTarget(N, N, { format: RGBAFormat, type: UnsignedByteType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, depthBuffer: false, wrapS: RepeatWrapping, wrapT: RepeatWrapping });
  const m = new RawShaderMaterial({ glslVersion: GLSL3, blending: NoBlending, depthTest: false, depthWrite: false, vertexShader: 'precision highp float;' + FYLL, uniforms: {}, fragmentShader: `
    precision highp float; precision highp int; in vec2 vUv; out vec4 ut;
    const float NR = ${REN}.0, NI = ${INN}.0;
    uint hs(uint x){ x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
    float r(int a, int b, int c){ return float(hs(uint(a + 4096) * 73856093U ^ uint(b + 4096) * 19349663U ^ uint(c + 7) * 83492791U) >> 8) / 16777215.0; }
    float vn(vec2 p, ivec2 per, int s){ vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); ivec2 a = ivec2(mod(i, vec2(per))), b = ivec2(mod(i + 1.0, vec2(per)));
      return mix(mix(r(a.x, a.y, s), r(b.x, a.y, s), f.x), mix(r(a.x, b.y, s), r(b.x, b.y, s), f.x), f.y); }
    // høyde og lyshet i punkt p (x i renningstråder, y i innslagstråder)
    vec2 vev(vec2 p){
      float h = -1.0, l = 0.0;
      for (int o = -1; o <= 1; o++){
        float i = floor(p.x) + float(o); int ii = int(mod(i, NR));
        float bolge = (vn(vec2(float(ii), p.y * .5), ivec2(${REN}, ${INN / 2}), 1) - .5) * .42;
        float tykk = .84 + .30 * vn(vec2(float(ii), p.y * .25), ivec2(${REN}, ${INN / 4}), 2);
        float c = (p.x - i - .5 - bolge) / (.60 * tykk);
        float a = mod(p.y - i, 4.0), d = (a - 2.5) / 1.62, fl = floor((p.y - i) / 4.0); int nr = int(mod(fl, NI / 4.0));
        float rf = r(ii, nr, 3), rf2 = r(ii, nr, 4);
        if (abs(c) < 1.0 && abs(d) < 1.0) {
          float z = 1.0 - pow(abs(d), 2.6) * .92, k = sqrt(1.0 - c * c), hh = .18 + .50 * z + .36 * k * (.55 + .45 * z);
          if (hh > h) { h = hh;
            float fib = sin((c * 2.3 + p.y * 1.75 + rf * 6.0) * 6.2832) * .5 + .5, fib2 = vn(vec2(p.x * 6.0 + p.y * 2.0, p.y * 3.0), ivec2(${REN * 6}, ${INN * 3}), 9);
            float lys = vn(vec2(p.x * .5, p.y / 2.5), ivec2(${REN / 2}, ${INN / 2.5}), 6), lys2 = vn(vec2(p.x * .25, p.y / 10.0), ivec2(${REN / 4}, ${INN / 10}), 12);
            l = .52 + .22 * (z - .62) - .50 * smoothstep(.62, .05, z) - .22 * (1.0 - k) + .24 * (rf2 - .5) + .16 * (r(ii, 0, 5) - .5) + .15 * (lys - .5) + .04 * (lys2 - .5) + .13 * (fib - .5) * k + .15 * (fib2 - .5);
          }
        }
      }
      float j = floor(p.y); int jj = int(mod(j, NI)); float cy = (p.y - j - .5) / .56, u = (p.x - floor(p.x) - .5);
      float hv = .08 + .36 * sqrt(max(0.0, 1.0 - cy * cy)) - .10 * u * u;
      if (hv > h) { h = hv; l = .20 + .62 * pow(vn(vec2(p.x, float(jj)), ivec2(${REN}, ${INN}), 8), 2.5) + .10 * (vn(vec2(p.x * 3.0, p.y * 7.0), ivec2(${REN * 3}, ${INN * 7}), 10) - .5) - .18 * smoothstep(.35, .05, hv); }
      return vec2(h, l);
    }
    void main(){
      vec2 p = vUv * vec2(NR, NI), e = vec2(NR, NI) / ${N}.0; vec2 v = vec2(0.0); float hx = 0.0, hy = 0.0;
      for (int a = 0; a < 4; a++) { vec2 q = p + (vec2(float(a & 1), float(a >> 1)) - .5) * e * .5; vec2 c = vev(q); v += c * .25; hx += (vev(q + vec2(e.x, 0.0)).x - vev(q - vec2(e.x, 0.0)).x) * .25; hy += (vev(q + vec2(0.0, e.y)).x - vev(q - vec2(0.0, e.y)).x) * .25; }
      vec2 g = vec2(hx / (2.0 * e.x * ${REN_MM}), hy / (2.0 * e.y * ${INN_MM})) * .20; vec3 n = normalize(vec3(-g, 1.0));
      vec2 q = vUv; float s = 0.0, am = 1.0, su = 0.0;
      for (int k = 0; k < 3; k++) { float f = float(1 << k); s += am * vn(q * vec2(72.0, 5.0) * f, ivec2(72 << k, 5 << k), 20 + k); su += am; am *= .7; }
      ut = vec4(n.xy * .5 + .5, clamp(v.y, 0.0, 1.0), clamp((s / su - .5) * 1.6 + .5, 0.0, 1.0));
    }` });
  const s = new Scene(), q = new Mesh(flateGeo, m); q.frustumCulled = false; s.add(q); renderer.setRenderTarget(rt); renderer.render(s, new OrthographicCamera()); renderer.setRenderTarget(null); m.dispose();
  return rt.texture;
}

const TANGENT = `
  mat3 ramme(vec3 p, vec3 n, vec2 uv){ vec3 a = dFdx(p), b = dFdy(p); vec2 c = dFdx(uv), d = dFdy(uv); vec3 bp = cross(b, n), ap = cross(n, a);
    vec3 T = bp * c.x + ap * d.x, B = bp * c.y + ap * d.y; float m = max(dot(T, T), dot(B, B)); float s = m == 0.0 ? 0.0 : inversesqrt(m); return mat3(T * s, B * s, n); }`;

function denim(tx, vev) {
  const u = { tSlit: { value: tx.slit }, tNx: { value: tx.nx }, tNy: { value: tx.ny }, tHul: { value: tx.hul }, tVask: { value: tx.vask }, tVev: { value: vev }, vevSkala: { value: new Vector2(ATLAS.x * 1000 / (REN * REN_MM), ATLAS.y * 1000 / (INN * INN_MM)) },
    rampe: { value: [0, 1, 2, 3, 4].map(() => new Vector3()) }, felt: { value: new Vector2(1, 0) }, mengde: { value: new Vector4(0, 1, 1, 1) }, inni: { value: new Color() }, mip: { value: .6 } };
  const m = new MeshPhysicalMaterial({ roughness: .95, metalness: 0, side: DoubleSide, sheen: 1, sheenRoughness: .5, sheenColor: new Color('#ffffff'), vertexColors: true, specularIntensity: .10 });
  m.userData.u = u;
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA = uv;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D tSlit, tNx, tNy, tHul, tVask, tVev; uniform vec2 vevSkala, felt; uniform vec4 mengde; uniform vec3 rampe[5], inni; uniform float mip; varying vec2 vA;
        vec4 gVev; float gHul, gYtre, gLys; ${TANGENT}
        float hsh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float vst(vec2 p){ vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }
        // forskyv veven i hele rapporter, så mønsteret aldri gjentar seg synlig
        vec2 rapport(float k){ float a = floor(hsh(vec2(k, 3.7)) * 144.0), b = floor(hsh(vec2(k, 9.1)) * 25.0) * 4.0; return vec2(a / ${REN}.0, (a + b) / ${INN}.0); }
        vec4 vevUt(vec2 p){ vec2 dx = dFdx(p) * mip, dy = dFdy(p) * mip; float n = vst(p * 2.3) * 9.0, k = floor(n), f = smoothstep(.25, .75, n - k); return mix(textureGrad(tVev, p + rapport(k), dx, dy), textureGrad(tVev, p + rapport(k + 1.0), dx, dy), f); }
        vec3 farge(float w){ float x = clamp(w, 0.0, 1.0) * 4.0; vec3 c = mix(rampe[0], rampe[1], clamp(x, 0.0, 1.0)); c = mix(c, rampe[2], clamp(x - 1.0, 0.0, 1.0)); c = mix(c, rampe[3], clamp(x - 2.0, 0.0, 1.0)); return mix(c, rampe[4], clamp(x - 3.0, 0.0, 1.0)); }`)
      .replace('#include <map_fragment>', `
        gYtre = gl_FrontFacing ? 1.0 : 0.0;
        vec2 pv = vec2(vA.x, 1.0 - vA.y) * vevSkala;
        gVev = vevUt(pv); float vm = textureLod(tVev, vec2(.5), 12.0).b; gHul = texture2D(tHul, vA).r;
        float slub = texture2D(tVev, pv * vec2(.21, .13) + .37).a - .5, slub2 = texture2D(tVev, pv * vec2(.47, .31) + .11).a - .5;
        float grunn = dot(texture2D(tVask, vA).rg, felt), sl = texture2D(tSlit, vA, log2(mip)).r - .5;
        gLys = mengde.x + .5 + (grunn - .5) * mengde.y + sl * mengde.z + (slub * .032 + slub2 * .036 + (gVev.b - vm) * 1.22) * mengde.w;
        vec3 c = farge(gLys); c = pow(c, vec3(2.2));
        vec3 ci = inni * (.80 + .55 * (gVev.b - vm) + slub * .2);
        diffuseColor.rgb = mix(ci, c, gYtre);`)
      .replace('#include <color_fragment>', `float gAO = mix(vColor.g, vColor.r, gYtre);`)
      .replace('#include <normal_fragment_maps>', `
        mat3 tb = ramme(-vViewPosition, normal, vA * vec2(1.0, 1.0)); 
        vec2 nS = vec2(texture2D(tNx, vA).r, texture2D(tNy, vA).r) * 2.0 - 1.0, nV = (gVev.xy * 2.0 - 1.0);
        vec3 nK = normalize(vec3(nS * mix(-.5, 1.0, gYtre) + nV * vec2(.8, -.8) * vec2(1.0), 1.0));
        normal = normalize(tb * vec3(nK.x, -nK.y, nK.z));`)
      .replace('#include <aomap_fragment>', `
        float hu = mix(1.0, gHul, gYtre), aoK = clamp(gAO, 0.0, 1.0) * hu; vec3 al = diffuseColor.rgb;
        // lys som spretter mellom foldene tar farge av stoffet
        vec3 aoF = max(vec3(aoK), ((aoK * (2.0404 * al - .3324) + (-4.7951 * al + .6417)) * aoK + (2.7552 * al + .6903)) * aoK);
        reflectedLight.indirectDiffuse *= aoF; sheenSpecularIndirect *= aoK; reflectedLight.indirectSpecular *= aoK * aoK;
        reflectedLight.directDiffuse *= mix(.55, 1.0, hu); sheenSpecularDirect *= hu;`);
  };
  return m;
}

// Tråden regnes ut i skyggeleggeren, så stingene er skarpe uansett hvor nær man går.
function traad(tett) {
  const u = { traadF: { value: new Color() } };
  const m = new MeshStandardMaterial({ roughness: .62, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, vertexColors: true });
  m.userData.u = u; m.customProgramCacheKey = () => tett ? 'tett' : 'sting';      // to ulike leggere av samme kode
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA = uv;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform vec3 traadF; varying vec2 vA; vec3 gN; ${TANGENT}
        float hs1(float n){ return fract(sin(n * 91.345) * 47453.5453); }`)
      .replace('#include <map_fragment>', tett ? `
        float x = vA.x * 1000.0, y = (vA.y - .5) * 2.0, px = max(fwidth(x), .001); float f = x / .46 + y * .35, id = floor(f), q = (f - id - .5) * 2.0, naer = 1.0 - smoothstep(.12, .5, px);
        float kant = 1.0 - .16 * hs1(id) , a = smoothstep(kant + .08, kant - .06, abs(y)); gN = normalize(vec3(-q * .8 * naer, -y * .45, 1.0));
        a *= 1.0 - naer * .45 * smoothstep(.55, 1.0, abs(q)) * (.4 + .6 * hs1(id + 11.0));
        diffuseColor.rgb = traadF * mix(.80, (.66 + .36 * sqrt(max(0.0, 1.0 - q * q))) * (.80 + .36 * hs1(id + 3.0)), naer) * (1.0 - .38 * smoothstep(.45, 1.0, abs(y))); diffuseColor.a = a;` : `
        const float P = 3.05, L = 2.05, B = 1.86; float x0 = vA.x * 1000.0, id = floor(x0 / P), x = x0 - (id + .5) * P, y = (vA.y - .5) * B + (hs1(id) - .5) * .10, px = max(length(vec2(dFdx(vA.y), dFdy(vA.y))) * B, .001);
        x += y * .10; float e = abs(x) / (L * .5), r = .33 * (1.0 - .22 * e * e * e * e), d = length(vec2(max(abs(x) - L * .5, 0.0), y)) - r;
        float a = clamp(.5 - d / px, 0.0, 1.0), sk = .34 * exp(-pow(max(d, 0.0) / .20, 2.0)); float fjern = smoothstep(.55, 2.2, px), sn = (L + .5) * .62 / (P * B);
        a = mix(a, sn, fjern); sk = mix(sk, sn * .45, fjern); float yy = clamp(y / .33, -1.0, 1.0), tv = sin((x * 1.15 + y * 1.5) * 6.2832 / .62), naer = 1.0 - smoothstep(.10, .45, px);
        gN = normalize(mix(vec3(0.0, 0.0, 1.0), vec3(x / (L * .5 + .3) * .55 * e * e + tv * .20 * naer, yy * .85 + tv * .16 * naer, sqrt(max(.12, 1.0 - yy * yy * .8))), 1.0 - fjern));
        vec3 tf = traadF * (.88 + .20 * (hs1(id + 7.0) - .5) + .13 * tv * naer);
        float A = a + sk * (1.0 - a); diffuseColor.rgb = mix(traadF * .10, tf, a / max(A, .001)); diffuseColor.a = A;`)
      .replace('#include <color_fragment>', 'float gAO = vColor.r;')
      .replace('#include <normal_fragment_maps>', 'normal = normalize(ramme(-vViewPosition, normal, vA * vec2(1.0, .00186)) * gN);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gAO; reflectedLight.indirectSpecular *= gAO * gAO;');
  };
  return m;
}

function skilt(tegn, w, h, farge = true) { const c = document.createElement('canvas'); c.width = w; c.height = h; tegn(c.getContext('2d', { willReadFrequently: false }), w, h); const t = new CanvasTexture(c); if (farge) t.colorSpace = SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }
const slump = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
function laertekstur(v) {
  return skilt((x, w, h) => {
    x.fillStyle = v.laer; x.fillRect(0, 0, w, h); const r = slump(7);
    for (let i = 0; i < 5200; i++) { x.fillStyle = r() > .5 ? 'rgba(255,236,204,.030)' : 'rgba(40,20,0,.034)'; const a = r() * 16 + 1.5; x.beginPath(); x.ellipse(r() * w, r() * h, a, a * (.15 + r() * .5), r() * 3, 0, 7); x.fill(); }
    x.strokeStyle = 'rgba(50,25,5,.13)'; for (let i = 0; i < 90; i++) { x.lineWidth = r() * 1.5; const a = r() * w, b = r() * h; x.beginPath(); x.moveTo(a, b); x.quadraticCurveTo(a + r() * 60 - 30, b + r() * 60, a + r() * 120 - 60, b + r() * 110); x.stroke(); }
    x.strokeStyle = 'rgba(255,240,215,.16)'; for (let i = 0; i < 60; i++) { x.lineWidth = r() * 1.3; const a = r() * w, b = r() * h; x.beginPath(); x.moveTo(a, b); x.lineTo(a + r() * 80 - 40, b + r() * 40 - 20); x.stroke(); }
    let g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, 'rgba(40,20,0,.28)'); g.addColorStop(.06, 'rgba(40,20,0,0)'); g.addColorStop(.93, 'rgba(40,20,0,0)'); g.addColorStop(1, 'rgba(40,20,0,.25)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
    x.fillStyle = v.trykk; x.globalAlpha = .84; x.textAlign = 'center';
    x.font = `700 ${h * .135}px "Arial Narrow",Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .23, w * .74);
    x.font = `600 ${h * .056}px Arial,sans-serif`; x.fillText('JEANS', w / 2, h * .42); x.fillText('INTELLIGENCE', w / 2, h * .495); x.fillText('SINCE 1990', w / 2, h * .645, w * .3); x.font = `600 ${h * .04}px Arial,sans-serif`; x.globalAlpha = .6; x.fillText('RELAXED FIT · CHRIS', w / 2, h * .85, w * .6);
    x.globalAlpha = .9; x.setLineDash([15, 6]); x.lineCap = 'round'; x.strokeStyle = 'rgba(30,14,0,.45)'; x.lineWidth = 7; x.strokeRect(17, 19, w - 32, h - 32); x.strokeStyle = v.trykk; x.lineWidth = 4; x.strokeRect(16, 16, w - 32, h - 32);
  }, 960, 768);
}
const merketekstur = () => skilt((x, w, h) => {
  // vevd merke med taggete sidekanter
  x.clearRect(0, 0, w, h); x.fillStyle = '#efeeea'; x.beginPath(); x.moveTo(6, 0); x.lineTo(w - 6, 0); for (let i = 0; i <= h; i += 7) x.lineTo(w - (i / 7 % 2 ? 1 : 9), i); x.lineTo(w - 6, h); x.lineTo(6, h); for (let i = h; i >= 0; i -= 7) x.lineTo(Math.round(i / 7) % 2 ? 1 : 9, i); x.closePath(); x.fill();
  x.globalCompositeOperation = 'source-atop'; for (let i = 0; i < h; i += 4) { x.fillStyle = i % 8 ? 'rgba(0,0,0,.05)' : 'rgba(255,255,255,.35)'; x.fillRect(0, i, w, 2); } for (let i = 0; i < w; i += 5) { x.fillStyle = 'rgba(0,0,0,.028)'; x.fillRect(i, 0, 2, h); }
  x.fillStyle = 'rgba(60,60,70,.16)'; x.fillRect(0, 0, 13, h); x.fillRect(w - 13, 0, 13, h);
  x.fillStyle = '#1b1c1f'; x.textAlign = 'center'; x.font = `800 ${h * .25}px "Arial Narrow",Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .52, w * .66); x.font = `600 ${h * .115}px Arial,sans-serif`; x.fillText('JEANS INTELLIGENCE', w / 2, h * .74, w * .46);
}, 768, 266);
// Preget på knappen: ring med bokstaver, brukes som høydekart
const pregtekstur = () => skilt((x, w) => {
  x.fillStyle = '#808080'; x.fillRect(0, 0, w, w); x.translate(w / 2, w / 2); const r = slump(11); for (let i = 0; i < 1500; i++) { x.fillStyle = r() > .5 ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; x.beginPath(); x.arc((r() - .5) * w, (r() - .5) * w, r() * 5, 0, 7); x.fill(); }
  x.fillStyle = '#fff'; x.font = `800 ${w * .092}px Arial,sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; const t = '· JACK & JONES · JEANS '; for (let i = 0; i < t.length; i++) { x.save(); x.rotate(i / t.length * Math.PI * 2); x.translate(0, -w * .335); x.fillText(t[i], 0, 0); x.restore(); }
}, 512, 512, false);

// Fotostudio: store lysflater rundt plagget, mørkt gulv og mørke flater som gir form til metall og folder.
function studio(renderer) {
  const s = new Scene(), g = new PMREMGenerator(renderer);
  s.add(new Mesh(new SphereGeometry(10, 24, 16), new MeshBasicMaterial({ color: new Color(.51, .51, .515), side: BackSide })));
  const flate = (x, y, z, b, h, i, f = [1, 1, 1]) => { const m = new Mesh(new PlaneGeometry(b, h), new MeshBasicMaterial({ color: new Color(i * f[0], i * f[1], i * f[2]), side: DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  flate(-4.6, 2.6, 6, 5, 7, 3.9); flate(5.2, 1.6, 5.4, 4, 7, 3.3); flate(0, 8, 1, 8, 7, 1.9); flate(-6, 1.5, -5.5, 3, 7, 2.2); flate(6, 1.5, -5.5, 3, 7, 2.2); flate(0, -8, 0, 12, 12, .28);
  const t = g.fromScene(s, .02).texture; g.dispose(); return t;
}

export async function lagVisning(boks, { base = 'klesskap/', vask = 'blaa', stille = false } = {}) {
  const renderer = new WebGLRenderer({ antialias: false, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: stille });
  const liten = Math.min(screen.width, screen.height) < 700 || (navigator.deviceMemory || 8) < 4 || renderer.capabilities.maxTextureSize < 6144;
  renderer.outputColorSpace = SRGBColorSpace; renderer.toneMapping = NoToneMapping;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFShadowMap;
  const scene = new Scene(); scene.environment = studio(renderer); scene.environmentIntensity = .56;
  const kamera = new PerspectiveCamera(24, 1, .05, 20);
  const mip = () => mat.denim.userData.u.mip;
  const NOKKEL = new Vector3(-.75, 1.2, 2.8), nokkel = new DirectionalLight('#ffffff', 1.24); nokkel.position.copy(NOKKEL); nokkel.castShadow = true;
  nokkel.shadow.mapSize.set(liten ? 1536 : 3072, liten ? 1536 : 3072); Object.assign(nokkel.shadow.camera, { left: -.62, right: .62, top: .66, bottom: -.66, near: .5, far: 6 });
  nokkel.shadow.bias = -.0003; nokkel.shadow.normalBias = .0016;
  const kant = new DirectionalLight('#eef4ff', .40); kant.position.set(2.2, .7, -1.2);
  // Lyset følger kameraet, så plagget alltid er godt belyst når det roteres.
  const rigg = new Mesh(); rigg.add(nokkel, nokkel.target, kant, kant.target); scene.add(rigg);

  const tl = new TextureLoader(), an = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const hent = (n, enkanal) => tl.loadAsync(`${base}jeans-${n}-${liten ? '2k' : '4k'}.webp${VERSJON}`).then(t => { t.colorSpace = NoColorSpace; t.flipY = false; t.anisotropy = an; if (enkanal) t.format = RedFormat; return t; });
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [glb, slit, nx, ny, hul, vaskT] = await Promise.all([loader.loadAsync(base + 'jeans.glb' + VERSJON), hent('maske', 1), hent('normal', 1), hent('normal-y', 1), hent('skygge', 1), hent('vask')]);
  const vev = vevtekstur(renderer, liten ? 1024 : 2048); vev.anisotropy = an;
  const mat = {
    denim: denim({ slit, nx, ny, hul, vask: vaskT }, vev), sting: traad(false), trens: traad(true),
    metall: new MeshStandardMaterial({ metalness: 1, roughness: .35, side: DoubleSide, vertexColors: true }), kobber: new MeshStandardMaterial({ metalness: 1, roughness: .4, side: DoubleSide, vertexColors: true }),
    knapp: new MeshStandardMaterial({ metalness: 1, roughness: .38, side: DoubleSide, bumpMap: pregtekstur(), bumpScale: 1.6 }),
    laer: new MeshPhysicalMaterial({ roughness: .7, side: DoubleSide, specularIntensity: .6 }), merke: new MeshStandardMaterial({ roughness: .85, map: merketekstur(), alphaTest: .5, side: DoubleSide, emissive: new Color('#ffffff'), emissiveIntensity: .12 })
  };
  for (const k of ['metall', 'kobber']) mat[k].onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb *= mix(.35, 1.0, vColor.r);'); };
  glb.scene.traverse(o => { if (!o.isMesh) return; const n = mat[o.name] ? o.name : o.parent?.name; o.material = mat[n] || mat.denim; const tr = n === 'sting' || n === 'trens'; o.castShadow = !tr; o.receiveShadow = true; if (tr) o.renderOrder = n === 'trens' ? 3 : 2; });
  scene.add(glb.scene);
  // Myk skygge under plagget
  const sk = new Mesh(new PlaneGeometry(.95, .62), new MeshBasicMaterial({ transparent: true, depthWrite: false, map: skilt((x, w, h) => { const g = x.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2); g.addColorStop(0, 'rgba(15,35,55,.34)'); g.addColorStop(.45, 'rgba(15,35,55,.14)'); g.addColorStop(1, 'rgba(15,35,55,0)'); x.fillStyle = g; x.fillRect(0, 0, w, h); }, 256, 256) }));
  sk.rotation.x = -Math.PI / 2; sk.position.y = GULV; sk.renderOrder = -1; scene.add(sk);

  // Bildet bygges opp av mange delbilder når kameraet står stille: glatte kanter, skarp vev og myke skygger.
  const rt = o => new WebGLRenderTarget(4, 4, { type: HalfFloatType, format: RGBAFormat, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, ...o });
  const flytt = renderer.extensions.has('EXT_color_buffer_float'), del = rt({ samples: 4, depthBuffer: true }); let A = rt({ type: flytt ? FloatType : HalfFloatType, minFilter: NearestFilter, magFilter: NearestFilter }), B = A.clone();
  const skjerm = new Mesh(flateGeo, new ShaderMaterial({ glslVersion: GLSL3, depthTest: false, depthWrite: false, blending: NoBlending, uniforms: { t: { value: null }, f: { value: null }, v: { value: 1 }, ut: { value: 0 }, skarp: { value: .55 } },
    vertexShader: 'out vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy * 2.0, 0.0, 1.0); }',
    fragmentShader: `in vec2 vUv; uniform sampler2D t, f; uniform float v; uniform int ut; uniform float skarp; layout(location = 0) out highp vec4 o;
      void main(){ if (ut == 0) { vec4 a = texture(t, vUv); o = v >= 1.0 ? a : mix(texture(f, vUv), a, v); return; }
        vec4 c = texture(t, vUv); ivec2 p = ivec2(gl_FragCoord.xy), mx = textureSize(t, 0) - 1; vec4 s = vec4(0.0);
        s += texelFetch(t, clamp(p + ivec2(1, 0), ivec2(0), mx), 0); s += texelFetch(t, clamp(p - ivec2(1, 0), ivec2(0), mx), 0); s += texelFetch(t, clamp(p + ivec2(0, 1), ivec2(0), mx), 0); s += texelFetch(t, clamp(p - ivec2(0, 1), ivec2(0), mx), 0);
        if (c.a > .999 && s.a > 3.99) c.rgb = max(c.rgb * .35, c.rgb + (c.rgb - s.rgb * .25) * skarp);
        vec3 k = c.rgb / max(c.a, .0001); vec3 h = max(k - .72, 0.0); k = min(k, .72) + .28 * (1.0 - exp(-h / .28));
        k = mix(k * 12.92, 1.055 * pow(max(k, vec3(.0001)), vec3(1.0 / 2.4)) - .055, step(.0031308, k)); o = vec4(k * c.a, c.a); }` }));
  skjerm.frustumCulled = false; const sScene = new Scene(), sKam = new OrthographicCamera(); sScene.add(skjerm); const su = skjerm.material.uniforms;

  const ctl = new OrbitControls(kamera, renderer.domElement);
  Object.assign(ctl, { enableDamping: true, dampingFactor: .07, enablePan: false, minPolarAngle: .35, maxPolarAngle: 2.15, rotateSpeed: .9, zoomToCursor: true, enableZoom: false });
  let avstand = 2.9, BR = 1, HO = 1, forskyv = 0;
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
    mip().value = n ? .6 : .9; renderer.setRenderTarget(del); renderer.setClearColor(0, 0); renderer.clear(); renderer.render(scene, kamera);
    su.ut.value = 0; su.t.value = del.texture; su.f.value = B.texture; su.v.value = 1 / (n + 1); renderer.setRenderTarget(A); renderer.render(sScene, sKam);
    su.ut.value = 1; su.t.value = A.texture; renderer.setRenderTarget(null); renderer.render(sScene, sKam); [A, B] = [B, A];
  }
  function bilde(t) {
    onsket = false;
    const ms = t - forrige, dt = Math.min(.05, ms / 1000 || .016); forrige = t; let mer = false;
    // Går det tregt flere bilder på rad, senkes oppløsningen, så det alltid er lett å snu på plagget.
    if (kjede && !stille && !document.hidden) { treg = ms > 60 ? treg + (ms > 250 ? 3 : 1) : Math.max(0, treg - 2); if (treg > 8 && trinn < 2) { trinn++; treg = 0; storrelse(); } }
    if (snurr) { snurr.t += dt / snurr.tid; const e = 1 - (1 - Math.min(1, snurr.t)) ** 3; settVinkel(snurr.fra + (snurr.til - snurr.fra) * e); if (snurr.t >= 1) snurr = null; else mer = true; }
    // Hold siktepunktet på plagget også når man zoomer mot pekeren
    ctl.target.clamp(new Vector3(-.17, -.5, -.1), new Vector3(.17, .5, .1));
    const n = Math.min(1, Math.max(0, (kamera.position.distanceTo(ctl.target) - 1.6) / 1.2)); if (n > 0 && ctl.enableZoom) ctl.target.multiplyScalar(1 - n * .12);
    if (ctl.update()) mer = true;
    rigg.rotation.y = Math.atan2(kamera.position.x - ctl.target.x, kamera.position.z - ctl.target.z);
    kamera.near = Math.max(.02, kamera.position.length() - 1.2); if (mer) nr = 0;
    delbilde(nr); nr++; kjede = mer || (nr < maksDel() && !stille); if (kjede) be();
  }
  function settVinkel(a) { const v = kamera.position.clone().sub(ctl.target), r = Math.hypot(v.x, v.z); kamera.position.set(ctl.target.x + Math.sin(a) * r, kamera.position.y, ctl.target.z + Math.cos(a) * r); }
  const vinkel = () => Math.atan2(kamera.position.x - ctl.target.x, kamera.position.z - ctl.target.z);
  function snuTil(a, tid = .9) { let fra = vinkel(), til = a; til += Math.round((fra - til) / (2 * Math.PI)) * 2 * Math.PI; snurr = { fra, til, t: 0, tid }; tegn(); }
  function storrelse() {
    const b = boks.clientWidth, h = boks.clientHeight; if (!b || !h) return;
    renderer.setPixelRatio(stille ? 2 : Math.max(.75, Math.min(devicePixelRatio || 1, 2, Math.sqrt((liten ? 2.4e6 : 5e6) / (b * h))) * [1, .72, .5][trinn])); renderer.setSize(b, h, false); kamera.aspect = b / h; BR = b; HO = h; forskyv = stille ? 0 : 13;
    const d = renderer.getDrawingBufferSize(new Vector2()); for (const r of [del, A, B]) r.setSize(d.x, d.y);
    // Plass til hinttekst øverst og knapper nederst
    const t = Math.tan(kamera.fov * Math.PI / 360), luft = stille ? 0 : 94, ny = Math.max(1.17 / (2 * t) * h / (h - luft), .56 / (2 * t * kamera.aspect)) + .12, k = ny / avstand;
    kamera.position.sub(ctl.target).multiplyScalar(k).add(ctl.target); avstand = ny; ctl.minDistance = .36; ctl.maxDistance = avstand * 1.05; tegn();
  }
  function settVask(n) {
    const v = VASK[n], u = mat.denim.userData.u; if (!v) return;
    v.rampe.forEach((c, i) => { const k = new Color().setStyle(c, NoColorSpace); u.rampe.value[i].set(k.r, k.g, k.b); });
    u.felt.value.fromArray(v.felt); u.mengde.value.set(v.loft, v.vask, v.slit, v.vev); u.inni.value.set(v.inni);
    mat.sting.userData.u.traadF.value.set(v.traad); mat.trens.userData.u.traadF.value.set(v.trens);
    mat.denim.sheen = v.lin; mat.denim.sheenColor.setRGB(...v.skinn); mat.metall.color.set(v.metall); mat.metall.roughness = v.ruhet; mat.kobber.color.set(v.nagle); mat.knapp.color.set(v.knapp); mat.knapp.roughness = v.ruhet;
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
  await renderer.compileAsync(scene, kamera); delbilde(0);
  return { el, settVask, snuTil, zoom, tegn, drei: d => snuTil((snurr ? snurr.til : vinkel()) + d, .45),
    nullstill() { ctl.target.set(0, 0, 0); kamera.position.setLength(avstand); kamera.position.y = .12; snuTil(.42); },
    fri(paa) { fri = paa; ctl.enableZoom = paa; el.style.touchAction = paa ? 'none' : 'pan-y'; },
    kamera, ctl, renderer, skarp: su.skarp, bilde, ferdig(n = 48) { nr = 0; bilde(0); for (let i = 1; i < n; i++) delbilde(i); }, scene, mat, nokkel, kant };
}
