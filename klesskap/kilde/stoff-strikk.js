// Strikk, jersey og teddy: maskene tegnes av skjermkortet, så de er skarpe også helt nær.
import {
  WebGLRenderTarget, Scene, OrthographicCamera, Mesh, PlaneGeometry, RawShaderMaterial, MeshPhysicalMaterial, InstancedBufferGeometry, InstancedBufferAttribute, Color, Vector2, Vector3, Vector4, DoubleSide, FrontSide,
  RGBAFormat, UnsignedByteType, RepeatWrapping, LinearFilter, LinearMipmapLinearFilter, NoBlending, GLSL3
} from 'three';
import { TANGENT, SIDE, NORMAL0, DEKK_V } from './stoff-denim.js';

const HODE = `
  precision highp float; precision highp int; in vec2 vUv; out vec4 ut;
  uint hs(uint x){ x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
  float r(int a, int b, int c){ return float(hs(uint(a + 4096) * 73856093U ^ uint(b + 4096) * 19349663U ^ uint(c + 7) * 83492791U) >> 8) / 16777215.0; }
  float vn(vec2 p, ivec2 per, int s){ vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); ivec2 a = ivec2(mod(i, vec2(per))), b = ivec2(mod(i + 1.0, vec2(per)));
    return mix(mix(r(a.x, a.y, s), r(b.x, a.y, s), f.x), mix(r(a.x, b.y, s), r(b.x, b.y, s), f.x), f.y); }`;

// Ett ben i en maske: gir (høyde, lyshet). q = punkt i maskebredder fra midten av masken, s = -1 venstre, 1 høyre.
const BEN = `
  uniform float asp;            // maskens høyde delt på bredden
  vec2 ben(vec2 q, float s, int ii, int jj, float tykk){
    vec2 a = vec2(s * .10, -.62 * asp), b = vec2(s * .335, .66 * asp), d = b - a; float L = length(d); d /= L; vec2 e = q - a; float t = dot(e, d) / L; float bue = s * .055 * sin(clamp(t, 0.0, 1.0) * 3.1416);
    float c = (dot(e, vec2(-d.y, d.x)) + bue) / (tykk * (.86 + .16 * sin(clamp(t, 0.0, 1.0) * 3.1416)));
    if (abs(c) >= 1.0 || t < -.08 || t > 1.08) return vec2(-1.0, 0.0);
    float z = .30 + .70 * pow(max(0.0, sin(3.1416 * clamp(t * .88 + .10, 0.0, 1.0))), .7), k = sqrt(1.0 - c * c), h = z * .75 + k * .42;
    float tv = sin((c * .8 + t * L * 5.2 * s + r(ii, jj, 5) * 1.0) * 6.2832) * .5 + .5, fi = r(int(floor((c + 1.0) * 5.0)), int(floor(t * 14.0)) + jj * 17, ii * 3 + 9);
    float l = .52 + .30 * (z - .75) - .40 * (1.0 - k) + .12 * (tv - .5) * k + .10 * (fi - .5) + .12 * (r(ii, jj, 11) - .5) - .30 * smoothstep(.55, .30, z);
    return vec2(h, l);
  }`;
const MASKER = `
  // glattstrikk: rader av V-er. p i masker og rader
  vec2 glatt(vec2 p, vec2 per, float tykk){
    vec2 best = vec2(-1.0, .06);
    for (int j = -1; j <= 1; j++) for (int i = 0; i <= 1; i++) {
      float x0 = floor(p.x + (i == 0 ? 0.0 : (fract(p.x) < .5 ? -1.0 : 1.0))), y0 = floor(p.y) + float(j); int ii = int(mod(x0, per.x)), jj = int(mod(y0, per.y));
      vec2 q = vec2(p.x - x0 - .5 + (r(ii, jj, 2) - .5) * .05, (p.y - y0 - .5 + (r(ii, jj, 3) - .5) * .06) * asp);
      for (int s = -1; s <= 1; s += 2) { vec2 h = ben(q, float(s), ii, jj, tykk); if (h.x > best.x) best = h; }
    }
    return best.x < 0.0 ? vec2(.0, .06) : best;
  }
  // vrangen: buer på tvers
  vec2 vrang(vec2 p, vec2 per){
    float x0 = floor(p.x), y = p.y + .5 * step(.5, 0.0), y0 = floor(y); int ii = int(mod(x0, per.x)), jj = int(mod(y0, per.y)); float u = fract(p.x) - .5, w = fract(y) - .5; float c = w - .16 * cos(u * 6.2832); float k = sqrt(max(0.0, 1.0 - pow(c / .42, 2.0)));
    return vec2(.15 + .55 * k, .28 + .30 * k + .10 * (r(ii, jj, 21) - .5));
  }`;
// nx, ny = hvor mange masker (eller ribber) teksturen har. rx, ry = hvor mange hele rapporter det er, når det ikke er det samme
const TYPER = {
  // jevn glattstrikk
  glatt: { nx: 16, ny: 22, kode: 'vec2 stoff(vec2 p){ return glatt(p, vec2(NX, NY), .245); }' },
  // ribb: RT rette masker, så en dal med vrange. p.x i rapporter
  ribb: { nx: 6, ny: 22, kode: `uniform float RT, BR; vec2 stoff(vec2 p){ float x0 = floor(p.x), u = fract(p.x), br = BR; float a = u / br; vec2 per = vec2(NX * RT, NY); float kant = smoothstep(0.0, .16, u) * smoothstep(br, br - .16, u);
      vec2 o = vec2(0.0, .04); if (u < br) { o = glatt(vec2((x0 + a) * RT, p.y), per, .245); o.x = o.x * .65 + kant * 1.9; o.y = mix(.16, mix(.485, o.y, .65), smoothstep(0.0, .45, kant)); }
      else { vec2 v = vrang(vec2((x0 + (u - br) / (1.0 - br)) * RT, p.y), per); float d = min(u - br, 1.0 - u) / (1.0 - br); v.x *= .5; v.y *= .30 + .55 * smoothstep(0.0, .5, d); o = v; } return o; }` },
  // patentstrikk: brede, flate ribber med en rad små hull i hver dal
  patent: { nx: 6, ny: 24, lys: .515, kode: `uniform float RT, BR; vec2 stoff(vec2 p){ float x0 = floor(p.x), u = fract(p.x), a = u / BR; float kant = smoothstep(0.0, .12, u) * smoothstep(BR, BR - .12, u);
      if (u < BR) { vec2 o = glatt(vec2((x0 + a) * RT, p.y), vec2(NX * RT, NY), .27); return vec2(o.x * .55 + kant * 1.6, mix(.34, .30 + .45 * o.y, smoothstep(0.0, .5, kant))); }
      float d = (u - BR) / (1.0 - BR), yy = p.y + .30 * (d - .5); int ii = int(mod(x0, NX)), jj = int(mod(floor(yy), NY)); float y = fract(yy) - .5 + (r(ii, jj, 25) - .5) * .12, hull = 1.0 - smoothstep(.45, 1.0, length(vec2((d - .5) * 1.8, y / (.33 + .06 * r(ii, jj, 23)))));
      return vec2(.75 - .70 * hull, mix(.40, .06, hull)); }` },
  // vannrette riller av små knuter, forskjøvet en halv knute for hver rille. p.y i riller
  riller: { nx: 16, ny: 10, ry: 5, lys: .427, kode: `vec2 stoff(vec2 p){ float y0 = floor(p.y), v = p.y - y0, x = p.x + .5 * mod(y0, 2.0), x0 = floor(x), u = x - x0; int ii = int(mod(x0, NX)), jj = int(mod(y0, NY)); float sk = (r(ii, jj, 27) - .5) * .10;
      float b = (v - .5 - sk * .4) / .47, c = (u - .5 + sk) / .50, ro = sqrt(max(0.0, 1.0 - pow(abs(b), 2.6))), kn = sqrt(max(0.0, 1.0 - pow(abs(c), 2.4))), e = r(ii, jj, 29) > .5 ? 1.0 : -1.0, tv = sin((u * 1.4 * e + v * 3.2 + r(ii, jj, 33)) * 6.2832) * .5 + .5;
      float to = smoothstep(.04, .16, abs(v - .52 - .05 * cos(u * 6.2832))); return vec2(ro * (.50 + .50 * kn) * 1.5 + .12 * tv * ro + .10 * to, .05 + ro * (.24 + .34 * kn) * mix(.80, 1.0, to) + .14 * (tv - .5) * ro * kn + .10 * (r(ii, jj, 31) - .5)); }` },
  // perle/struktur: annenhver rett og vrang i små ruter
  struktur: { nx: 12, ny: 24, rx: 3, ry: 4, lys: .438, kode: `vec2 stoff(vec2 p){ vec2 b = floor(vec2(p.x / 2.0, p.y / 3.0)); float rett = mod(b.x + b.y, 2.0); vec2 f = fract(vec2(p.x / 2.0, p.y / 3.0)); float k = smoothstep(0.0, .22, f.x) * smoothstep(1.0, .78, f.x) * smoothstep(0.0, .22, f.y) * smoothstep(1.0, .78, f.y);
      if (rett > .5) { vec2 g = glatt(p, vec2(NX, NY), .245); return vec2(g.x * .8 + k * 1.1, g.y); } vec2 v = vrang(p, vec2(NX, NY)); return vec2(v.x * .7, v.y * .85); }` }
};
const FYLL = 'precision highp float; out vec2 vUv; in vec3 position; in vec2 uv; void main(){ vUv = uv; gl_Position = vec4(position.xy * 2.0, 0.0, 1.0); }';
const geo = new PlaneGeometry(1, 1);
function tegnTekstur(renderer, N, frag, uniforms) {
  const rt = new WebGLRenderTarget(N, N, { format: RGBAFormat, type: UnsignedByteType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, depthBuffer: false, wrapS: RepeatWrapping, wrapT: RepeatWrapping });
  const m = new RawShaderMaterial({ glslVersion: GLSL3, blending: NoBlending, depthTest: false, depthWrite: false, vertexShader: FYLL, uniforms, fragmentShader: frag });
  const s = new Scene(), q = new Mesh(geo, m), f = renderer.getRenderTarget(); q.frustumCulled = false; s.add(q); renderer.setRenderTarget(rt); renderer.render(s, new OrthographicCamera()); renderer.setRenderTarget(f); m.dispose();
  rt.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); return rt.texture;
}
// RG = normal, B = lyshet, A = høyde. bredde/hoyde = maskens mål i mm
// andel = hvor stor del av hver ribbe som er opphøyd
export function strikketekstur(renderer, type, N, { bredde, hoyde, retter = 2, andel = 0, relieff = .5 }) {
  const t = TYPER[type], ri = type === 'ribb' || type === 'patent', rap = ri ? (andel ? retter / andel : retter + 1.15) : 1;
  const tex = tegnTekstur(renderer, N, `${HODE}
    const float NX = ${t.nx}.0, NY = ${t.ny}.0; ${BEN} ${MASKER} ${t.kode}
    uniform vec2 mm; uniform float rel;
    void main(){
      vec2 p = vUv * vec2(NX, NY), e = vec2(NX, NY) / ${N}.0; vec2 v = vec2(0.0); float hx = 0.0, hy = 0.0;
      for (int a = 0; a < 4; a++) { vec2 q = p + (vec2(float(a & 1), float(a >> 1)) - .5) * e * .5; v += stoff(q) * .25; }
      hx = stoff(p + vec2(e.x, 0.0)).x - stoff(p - vec2(e.x, 0.0)).x; hy = stoff(p + vec2(0.0, e.y)).x - stoff(p - vec2(0.0, e.y)).x;
      vec2 g = vec2(hx / (2.0 * e.x * mm.x), hy / (2.0 * e.y * mm.y)) * rel; vec3 n = normalize(vec3(-g, 1.0)); ut = vec4(n.xy * .5 + .5, clamp(v.y, 0.0, 1.0), clamp(v.x * .4, 0.0, 1.0));
    }`, { asp: { value: hoyde / bredde }, RT: { value: retter }, BR: { value: andel || (retter > 1.5 ? .66 : .62) }, mm: { value: new Vector2(bredde * rap, hoyde) }, rel: { value: relieff } });
  tex.userData.skala = new Vector2(1000 / (t.nx * bredde * rap), 1000 / (t.ny * hoyde)); tex.userData.masker = new Vector2(t.nx * (ri ? retter + 1 : 1), t.ny); tex.userData.rapport = new Vector2(t.rx || t.nx, t.ry || t.ny);
  tex.userData.lys = t.lys || .478; return tex;   // hvor lyse maskene på toppen er i snitt. Det er dette som får plaggets egen farge
}
// Teddy: krøller med mørke sprekker mellom. RG = normal, B = fiber, A = høyde
export function teddytekstur(renderer, N) {
  return tegnTekstur(renderer, N, `${HODE}
    const int C = 12;
    vec2 celle(vec2 p, int n, int s){ vec2 i = floor(p), f = p - i; float a = 9.0, b = 9.0;
      for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { ivec2 k = ivec2(mod(i + vec2(x, y), vec2(float(n)))); vec2 o = vec2(float(x), float(y)) + vec2(r(k.x, k.y, s), r(k.x, k.y, s + 1)) * .86 + .07 - f; float v = r(k.x, k.y, s + 2) * 3.1416, c = cos(v), q = sin(v); o = vec2(c * o.x + q * o.y, (c * o.y - q * o.x) * 1.30); float d = length(o) * (.86 + .28 * r(k.x, k.y, s + 3)); if (d < a) { b = a; a = d; } else if (d < b) b = d; }
      return vec2(a, b); }
    float hoy(vec2 u){
      vec2 w = vec2(vn(u * 22.0, ivec2(22), 31), vn(u * 22.0, ivec2(22), 32)) - .5, w2 = vec2(vn(u * 60.0, ivec2(60), 33), vn(u * 60.0, ivec2(60), 34)) - .5; vec2 a = celle(u * float(C) + w * .60 + w2 * .20, C, 41), b = celle(u * float(C) * 1.5 + w * .9 + w2 * .25 + 4.0, C * 3 / 2, 51);
      // runde krøller med myke sprekker. Noen sprekker er grunnere enn andre, og store krøller er delt i mindre
      float d = clamp((a.y - a.x) / .86, 0.0, 1.0), k = smoothstep(0.0, .75, b.y - b.x), h = .08 + .92 * (.55 * sqrt(max(0.0, 1.0 - (1.0 - d) * (1.0 - d))) + .45 * d), svak = .46 * smoothstep(.45, .8, vn(u * 24.0, ivec2(24), 37));
      return clamp(mix(h, .50 + .50 * h, svak) * (.80 + .20 * k) * (.86 + .28 * vn(u * 38.0, ivec2(38), 35)), 0.0, 1.0); }
    void main(){ float e = 1.5 / ${N}.0, h = hoy(vUv); vec2 g = vec2(hoy(vUv + vec2(e, 0.0)) - hoy(vUv - vec2(e, 0.0)), hoy(vUv + vec2(0.0, e)) - hoy(vUv - vec2(0.0, e))) / (2.0 * e) * (5.0 / 66.0);
      // luv: små, uryddige fibre som gjør krøllene myke i kanten
      vec2 lw = vec2(vn(vUv * 46.0, ivec2(46), 71), vn(vUv * 46.0, ivec2(46), 72)) * 7.0; float l1 = vn(vUv * 104.0 + lw, ivec2(104), 73), l2 = vn(vUv * 176.0 + lw.yx * 1.5, ivec2(176), 74), l3 = vn(vUv * vec2(330.0, 250.0), ivec2(330, 250), 63), f = clamp(.5 + (l1 - .5) * .55 + (l2 - .5) * .55 + (l3 - .5) * .45, 0.0, 1.0);
      h = clamp(h + (f - .5) * .13 * smoothstep(.02, .30, h), 0.0, 1.0); vec3 n = normalize(vec3(-g, 1.0)); ut = vec4(n.xy * .5 + .5, f, h); }`, {});
}

const STOY = `
  float hsh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float vst(vec2 p){ vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }
  // r = side ut, g = side inn, b = hvilken del, a = avstand til søm
  void les(vec4 c, out float kode, out float inni){ float k = floor(c.b * 32.0 + .1); inni = mod(k, 2.0); kode = floor(k * .5); }`;

/* Utseende: farge = [mørk, midt, lys], ribbkoder = hvilke deler som er ribb (bitmaske), se utseende.js */
export function strikk(o) {
  const lin = c => { const k = new Color(c); return new Vector3(k.r, k.g, k.b); };
  const B = o.b || o.a, C = o.c || B;
  const u = { tA: { value: o.a }, tB: { value: B }, tC: { value: C }, skA: { value: o.a.userData.skala }, skB: { value: B.userData.skala }, skC: { value: C.userData.skala }, msA: { value: o.a.userData.masker }, msB: { value: B.userData.masker }, msC: { value: C.userData.masker }, rpA: { value: o.a.userData.rapport }, rpB: { value: B.userData.rapport }, rpC: { value: C.userData.rapport }, lys: { value: new Vector3(o.a.userData.lys, B.userData.lys, C.userData.lys) }, f0: { value: lin(o.farge[0]) }, f1: { value: lin(o.farge[1]) }, f2: { value: lin(o.farge[2]) },
    mel: { value: new Vector4(...(o.melange || [0, 0, 0, 0])) }, neps: { value: new Vector4(...(o.neps || [0, .7, 1, 0])) }, nepsF: { value: lin(o.nepsfarge || '#ffffff') }, nepsG: { value: lin(o.nepsfarge2 || o.nepsfarge || '#ffffff') }, kr: { value: new Vector3(o.kontrast ?? 1, o.kontrastRibb ?? o.kontrast ?? 1, o.kontrastKrage ?? o.kontrastRibb ?? o.kontrast ?? 1) }, rel: { value: new Vector3(o.relieff ?? 1, o.relieffRibb ?? 1, o.relieffKrage ?? o.relieffRibb ?? 1) }, krageM: { value: o.c ? 4 : 0 }, ribbM: { value: o.ribb ?? 6 }, somD: { value: o.som ?? .5 }, mip: { value: .6 }, ujevn: { value: o.ujevn ?? .35 }, inniF: { value: lin(o.inni || o.farge[1]) },
    tP: { value: o.trykk?.kart || null }, pI: { value: lin(o.trykk?.farge || '#000000') }, pF: { value: new Vector4(...(o.trykk?.foran || [0, 0, 1, 1])) }, pB: { value: new Vector4(...(o.trykk?.bak || [0, 0, 1, 1])) }, pH: { value: o.trykk?.del ?? 1 }, dekket: { value: new Vector2(9, 9) } };
  const m = new MeshPhysicalMaterial({ roughness: o.ruhet ?? .92, metalness: 0, side: DoubleSide, sheen: 1, sheenRoughness: o.loRuhet ?? .45, sheenColor: new Color(o.lo || '#000000'), vertexColors: true, specularIntensity: o.glans ?? .12 });
  m.userData.u = u; m.customProgramCacheKey = () => 'strikk' + (o.trykk ? 't' : '');
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA; varying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA = uv;').replace(...DEKK_V);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vP; uniform vec2 dekket; uniform sampler2D tA, tB, tC, tP; uniform vec2 skA, skB, skC, msA, msB, msC, rpA, rpB, rpC; uniform vec3 kr, rel, lys, f0, f1, f2, nepsF, nepsG, inniF, pI; uniform vec4 mel, neps, pF, pB; uniform float ribbM, krageM, somD, mip, ujevn, pH; varying vec2 vA; vec4 gT; bool gFor; float gYtre, gAO, gSom, gRel; ${TANGENT} ${STOY}
        // hele rapporter forskyves tilfeldig, så mønsteret ikke gjentar seg synlig
        vec4 maske(sampler2D t, vec2 p, vec2 rp){ vec2 dx = dFdx(p) * mip, dy = dFdy(p) * mip; float n = vst(p * 1.7) * 7.0, k = floor(n), f = smoothstep(.3, .7, n - k); vec2 a = floor(vec2(hsh(vec2(k, 3.7)), hsh(vec2(k, 9.1))) * rp) / rp, b = floor(vec2(hsh(vec2(k + 1.0, 3.7)), hsh(vec2(k + 1.0, 9.1))) * rp) / rp; return mix(textureGrad(t, p + a, dx, dy), textureGrad(t, p + b, dx, dy), f); }`)
      .replace('#include <map_fragment>', `
        if (dekket.y < 5.0 && ((vP.y > dekket.x && vP.y < dekket.y) || (vP.y > dekket.x && abs(vP.x) > .125))) discard; ${SIDE} float kode, inn; les(vColor, kode, inn); gYtre = gFor && inn < .5 ? 1.0 : 0.0; gAO = gFor ? vColor.r : vColor.g;
        vec2 pm = vA * 2.0 - 1.0, pv = pm + (vec2(vst(pm * 260.0), vst(pm * 240.0 + 57.0)) - .5) * ujevn * .001; bool ribb = mod(floor(ribbM / exp2(kode)), 2.0) > .5, krage = mod(floor(krageM / exp2(kode)), 2.0) > .5; vec2 q = pv * (krage ? skC : ribb ? skB : skA), ms = krage ? msC : ribb ? msB : msA; vec2 px = q * ms; float fot = max(length(dFdx(px)), length(dFdy(px)));
        // begge oppslag gjøres alltid, ellers blir kantene mellom delene ujevne
        vec4 ta = maske(tA, pv * skA, rpA), tb = maske(tB, pv * skB, rpB), tc = maske(tC, pv * skC, rpC); gT = krage ? tc : ribb ? tb : ta; float vm = krage ? lys.z : ribb ? lys.y : lys.x; gRel = krage ? rel.z : ribb ? rel.y : rel.x; float krk = krage ? kr.z : ribb ? kr.y : kr.x;
        float naer = 1.0 - smoothstep(.35, 1.1, fot); vec2 id = floor(px);
        float n1 = (hsh(id) - .5) * .5 + (vst(px * vec2(1.7, 1.2) + id.yx * vec2(0.0, 3.1)) - .5) * .9, n2 = vst(vec2(px.x * .22, id.y * 7.31)) - .5, n3 = vst(px * vec2(3.1, 2.3)) - .5, n4 = vst(vec2(px.x * .05, px.y * .5) + 9.0) - .5, sky = vst(pm * 21.0) - .5;
        // ull og blandet garn: uregelmessige lyse og mørke flekker på et par masker, og enkelte lyse fibre
        float n5 = (vst(vec2(px.x * .80 + hsh(vec2(id.y, 4.0)) * 9.0, id.y * 5.17)) - .5) * .80 + (vst(px * vec2(.62, .95) + 31.0) - .5) * .42;
        float L = .5 + (gT.b - vm) * krk + naer * (n1 * mel.x + n3 * mel.z) + n2 * mel.y * mix(.35, 1.0, naer) + n4 * mel.y * .35 + n5 * mel.w * mix(.55, 1.0, naer) + sky * .03;
        L = clamp(L, 0.0, 1.0); vec3 c = L < .5 ? mix(f0, f1, L * 2.0) : mix(f1, f2, L * 2.0 - 1.0);
        if (neps.x > 0.0) { // små nupper i andre farger, spunnet inn i garnet
          for (int k = 0; k < 2; k++) { vec2 g = pm * (k == 0 ? 205.0 : 140.0) + float(k) * 17.3, gi = floor(g); float a = hsh(gi + 3.0); if (a < neps.x) { vec2 o = vec2(hsh(gi + 11.0), hsh(gi + 23.0)) * .5 + .25; float d = length((g - gi - o) * vec2(1.0, 1.0 + hsh(gi + 5.0))) / (neps.y * (.10 + .16 * hsh(gi + 31.0))); c = mix(c, a < neps.x * .5 ? nepsF : nepsG, neps.z * smoothstep(1.15, .7, d + (n3 * .5))); } } }
        ${o.trykk ? `{ bool fo = kode < .5; vec4 R = fo ? pF : pB; vec2 t = (pm - R.xy) / R.zw + .5; float tk = texture2D(tP, vec2(t.x, (1.0 - t.y) * (fo ? pH : 1.0)), log2(mip)).r; if (gYtre > .5 && (fo || (kode > 4.5 && kode < 5.5)) && all(greaterThan(t, vec2(0.0))) && all(lessThan(t, vec2(1.0)))) c = mix(c, pI * (.93 + .5 * (gT.b - vm)), tk * .96); }` : ''}
        float sd = vColor.a * 16.0; gSom = exp(-sd * sd / 1.9); 
        vec3 ci = inniF * (.82 + .5 * (gT.b - vm)); diffuseColor.rgb = mix(ci, c, gYtre) * (1.0 - somD * gSom);`)
      .replace('#include <color_fragment>', '')
      .replace('#include <normal_fragment_begin>', NORMAL0)
      .replace('#include <normal_fragment_maps>', `
        mat3 tm = ramme(-vViewPosition, normal, vA); vec3 nK = vec3(gT.xy * 2.0 - 1.0, 1.0); nK.xy *= gRel * mix(.6, 1.0, gYtre); vec3 n0 = normalize(tm * normalize(nK));
        // sømmen ligger som et lite søkk
        vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1), hs = -gSom * somD * .0011; vec3 gr = sign(det) * (dFdx(hs) * r1 + dFdy(hs) * r2); normal = normalize(n0 - clamp(gr / max(abs(det), 1e-12), vec3(-1.2), vec3(1.2)));`)
      .replace('#include <aomap_fragment>', AO_KODE('1.0'));
  };
  return m;
}
export const AO_KODE = hu => `
        float hu = ${hu}, aoK = clamp(gAO, 0.0, 1.0) * hu; vec3 al = diffuseColor.rgb;
        // lys som spretter mellom foldene tar farge av stoffet
        vec3 aoF = max(vec3(aoK), ((aoK * (2.0404 * al - .3324) + (-4.7951 * al + .6417)) * aoK + (2.7552 * al + .6903)) * aoK);
        reflectedLight.indirectDiffuse *= aoF; sheenSpecularIndirect *= aoK; reflectedLight.indirectSpecular *= aoK * aoK;
        reflectedLight.directDiffuse *= mix(.55, 1.0, hu); sheenSpecularDirect *= hu;`;

// Teddystoff: mange tynne lag utenpå hverandre, der hvert lag bare er tegnet der krøllene er høye nok.
export function teddy(o) {
  const lin = c => { const k = new Color(c); return new Vector3(k.r, k.g, k.b); };
  const u = { tT: { value: o.tekstur }, f0: { value: lin(o.farge[0]) }, f1: { value: lin(o.farge[1]) }, f2: { value: lin(o.farge[2]) }, inniF: { value: lin(o.inni) }, lo: { value: o.lengde ?? .0052 }, mip: { value: .7 }, tA: { value: o.a }, skA: { value: o.a.userData.skala }, glattM: { value: o.glatt ?? 0 } };
  const m = new MeshPhysicalMaterial({ roughness: .95, metalness: 0, side: DoubleSide, sheen: 1, sheenRoughness: .5, sheenColor: new Color(o.lys || '#1c1c20'), vertexColors: true, specularIntensity: .08 });
  m.userData.u = u; m.customProgramCacheKey = () => 'teddy';
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA; varying float vLag; attribute float lag; uniform float lo;')
      .replace('#include <begin_vertex>', 'vA = uv; float kk = floor(color.b * 32.0 + .1); bool bar = mod(kk, 2.0) > .5 && floor(kk * .5) != 2.0; vLag = bar ? 0.0 : lag; vec3 transformed = position + normal * (vLag * lo) + vec3(0.0, -.0010 * vLag * vLag, 0.0); if (bar && lag > 0.0) transformed = vec3(0.0);   // kragen har krøller på innsiden også');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform sampler2D tT, tA; uniform vec2 skA; uniform vec3 f0, f1, f2, inniF; uniform float mip; varying vec2 vA; varying float vLag; bool gFor; float gYtre, gAO, gH; vec4 gT; ${TANGENT} ${STOY}
        vec4 kroll(vec2 p){ vec2 q = p * vec2(1000.0 / 66.0); vec2 dx = dFdx(q) * mip, dy = dFdy(q) * mip; float n = vst(q * 1.3) * 6.0, k = floor(n), f = smoothstep(.35, .65, n - k); return mix(textureGrad(tT, q + vec2(hsh(vec2(k, 1.0)), hsh(vec2(k, 5.0))), dx, dy), textureGrad(tT, q + vec2(hsh(vec2(k + 1.0, 1.0)), hsh(vec2(k + 1.0, 5.0))), dx, dy), f); }`)
      .replace('#include <map_fragment>', `
        ${SIDE} float kode, inn; les(vColor, kode, inn); gYtre = gFor && (inn < .5 || kode == 2.0) ? 1.0 : 0.0; gAO = gFor ? vColor.r : vColor.g; vec2 pm = vA * 2.0 - 1.0; gT = kroll(pm + (inn > .5 ? .37 : 0.0)); gH = gT.a * (.94 + .16 * (gT.b - .5)) * (1.0 - .45 * exp(-pow(vColor.a * 16.0 / 1.6, 2.0)));
        if (vLag > 0.0 && (gH < vLag || gYtre < .5)) discard;
        float topp = clamp(gH, 0.0, 1.0), l = clamp(vLag * 1.02 + .05, 0.0, 1.0), L = clamp((.16 + .64 * smoothstep(.05, .80, l * .75 + .25 * topp)) + (gT.b - .5) * .46 + (vst(pm * 160.0) - .5) * .10, 0.0, 1.0); vec3 c = L < .5 ? mix(f0, f1, L * 2.0) : mix(f1, f2, L * 2.0 - 1.0);
        // krøllene er lyse oppe og mørkere under, og kaster litt skygge på hverandre
        float em = clamp((kroll(pm + (inn > .5 ? .37 : 0.0) + vec2(0.0, .0013)).a - gT.a) * 1.7, 0.0, 1.0); vec2 nx = gT.xy * 2.0 - 1.0; float ly = dot(vec3(nx, sqrt(max(0.0, 1.0 - dot(nx, nx)))), vec3(-.30, .78, .55));
        c *= mix(.66, 1.22, smoothstep(-.60, .95, ly)) * (1.0 - .24 * em);
        vec4 ti = texture2D(tA, pm * skA); diffuseColor.rgb = mix(inniF * (.75 + .5 * ti.b), c, gYtre);`)
      .replace('#include <color_fragment>', '')
      .replace('#include <normal_fragment_begin>', NORMAL0)
      .replace('#include <normal_fragment_maps>', `mat3 tm = ramme(-vViewPosition, normal, vA); vec3 nK = vec3((gT.xy * 2.0 - 1.0) * 1.15 * gYtre + vec2(gT.b - .5, fract(gT.b * 7.0) - .5) * .5 * gYtre, 1.0); normal = normalize(tm * normalize(nK));`)
      .replace('#include <aomap_fragment>', AO_KODE('mix(1.0, .50 + .50 * smoothstep(.0, .85, vLag + .12), gYtre)'));
  };
  return m;
}
export function lagdelt(g, n) { const i = new InstancedBufferGeometry(); i.index = g.index; for (const k in g.attributes) i.setAttribute(k, g.attributes[k]); i.instanceCount = n; i.setAttribute('lag', new InstancedBufferAttribute(new Float32Array(Array.from({ length: n }, (_, k) => k / n)), 1)); i.boundingSphere = g.boundingSphere; i.boundingBox = g.boundingBox; return i; }
