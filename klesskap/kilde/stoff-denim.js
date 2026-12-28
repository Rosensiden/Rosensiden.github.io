// Denim, kordfløyel, tråd og merker til buksene.
import {
  WebGLRenderTarget, Scene, OrthographicCamera, Mesh, PlaneGeometry, RawShaderMaterial, MeshPhysicalMaterial, Color, Vector2, Vector3, Vector4, DoubleSide, CanvasTexture, SRGBColorSpace,
  RGBAFormat, UnsignedByteType, RepeatWrapping, LinearFilter, LinearMipmapLinearFilter, NoBlending, GLSL3, ShaderChunk
} from 'three';

// Hvert snitt har sitt eget ark med mønsterdeler (bredde og høyde i meter). bx = der linningen begynner, y = der hempene ligger
export const SNITT = { jeans: { x: 1.4826667, y: 1.112 }, kord: { x: 1.5266667, y: 1.145, bx: 1.4635, hy: 1.0570 } };
const FYLL = 'out vec2 vUv; in vec3 position; in vec2 uv; void main(){ vUv = uv; gl_Position = vec4(position.xy * 2.0, 0.0, 1.0); }';
const flateGeo = new PlaneGeometry(1, 1);
// Hvilken side av stoffet vi ser. De smaleste trekantene kan være snudd etter uttynningen, så normalen avgjør i tvilstilfeller.
export const SIDE = 'gFor = gl_FrontFacing || dot(vNormal, vViewPosition) > 0.0;';
export const NORMAL0 = ShaderChunk.normal_fragment_begin.replaceAll('gl_FrontFacing', 'gFor');

// Kypervev 3/1 tegnet tråd for tråd på skjermkortet: RG = normal, B = lyshet, A = tykke og tynne tråder.
const REN = 144, INN = 100, REN_MM = .377, INN_MM = .54;
export function vevtekstur(renderer, N) {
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

// Kordfløyel: 32 riller à 2,25 mm med lodne topper og mørke daler. Samme kanaler som veven over.
const RILLER = 32, RILLE = 2.25;
export function kordtekstur(renderer, N) {
  const rt = new WebGLRenderTarget(N, N, { format: RGBAFormat, type: UnsignedByteType, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, depthBuffer: false, wrapS: RepeatWrapping, wrapT: RepeatWrapping });
  const m = new RawShaderMaterial({ glslVersion: GLSL3, blending: NoBlending, depthTest: false, depthWrite: false, vertexShader: 'precision highp float;' + FYLL, uniforms: {}, fragmentShader: `
    precision highp float; precision highp int; in vec2 vUv; out vec4 ut; const float NR = ${RILLER}.0;
    uint hs(uint x){ x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
    float r(int a, int b, int c){ return float(hs(uint(a + 4096) * 73856093U ^ uint(b + 4096) * 19349663U ^ uint(c + 7) * 83492791U) >> 8) / 16777215.0; }
    float vn(vec2 p, ivec2 per, int s){ vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); ivec2 a = ivec2(mod(i, vec2(per))), b = ivec2(mod(i + 1.0, vec2(per)));
      return mix(mix(r(a.x, a.y, s), r(b.x, a.y, s), f.x), mix(r(a.x, b.y, s), r(b.x, b.y, s), f.x), f.y); }
    // p.x i riller, p.y i samme mål langs rillen
    vec2 kord(vec2 p){
      float x = p.x + (vn(vec2(p.x * .5, p.y * .25), ivec2(16, 8), 1) - .5) * .22, id = floor(x); int ii = int(mod(id, NR)); float c = (x - id - .5) * 2.0;
      float br = .80 + .12 * (vn(vec2(float(ii), p.y * .5), ivec2(32, 16), 2) - .5) + .10 * (vn(vec2(float(ii) + .5, p.y * 3.0), ivec2(32, 96), 3) - .5);
      float dott = vn(p * vec2(9.0, 5.0), ivec2(288, 160), 4), dott2 = vn(p * vec2(17.0, 8.0) + 3.3, ivec2(544, 256), 5), grov = vn(vec2(float(ii), p.y * 1.25), ivec2(32, 40), 6), flekk = vn(p * vec2(.5, .375), ivec2(16, 12), 7);
      float a = abs(c) / br, k = pow(max(0.0, 1.0 - pow(min(a, 1.0), 2.6)), .62), h = k * (.88 + .10 * grov) + k * (.13 * (dott - .5) + .10 * (dott2 - .5));
      float dal = 1.0 - smoothstep(0.0, .34, k), tv = .5 + .5 * sin(p.y * 6.2832 * 5.0);
      float l = .10 + .05 * tv * dal + .50 * smoothstep(.10, .92, k) + k * (.34 * (dott - .5) + .24 * (dott2 - .5) + .26 * (grov - .5) + .22 * (flekk - .5)) + .09 * k * smoothstep(.35, .9, a);
      return vec2(h, l); }
    void main(){
      vec2 p = vUv * NR, e = vec2(NR / ${N}.0); vec2 v = vec2(0.0); float hx = 0.0, hy = 0.0;
      for (int a = 0; a < 4; a++) { vec2 q = p + (vec2(float(a & 1), float(a >> 1)) - .5) * e * .5; v += kord(q) * .25; }
      hx = kord(p + vec2(e.x, 0.0)).x - kord(p - vec2(e.x, 0.0)).x; hy = kord(p + vec2(0.0, e.y)).x - kord(p - vec2(0.0, e.y)).x;
      vec3 n = normalize(vec3(-vec2(hx, hy) / (2.0 * e * ${RILLE}) * vec2(.62, .34), 1.0));
      ut = vec4(n.xy * .5 + .5, clamp(v.y, 0.0, 1.0), clamp(.5 + (vn(vUv * 4.0, ivec2(4), 20) - .5) * .7 + (vn(vUv * 11.0, ivec2(11), 21) - .5) * .5, 0.0, 1.0)); }` });
  const s = new Scene(), q = new Mesh(flateGeo, m); q.frustumCulled = false; s.add(q); renderer.setRenderTarget(rt); renderer.render(s, new OrthographicCamera()); renderer.setRenderTarget(null); m.dispose();
  return rt.texture;
}

// Deler av et plagg eller av figuren som er helt dekket av noe annet, tegnes ikke. vP er stedet i rommet, i meter.
export const DEKK_V = ['#include <project_vertex>', '#include <project_vertex>\n vP = (modelMatrix * vec4(transformed, 1.0)).xyz;'];
export const TANGENT = `
  mat3 ramme(vec3 p, vec3 n, vec2 uv){ vec3 a = dFdx(p), b = dFdy(p); vec2 c = dFdx(uv), d = dFdy(uv); vec3 bp = cross(b, n), ap = cross(n, a);
    vec3 T = bp * c.x + ap * d.x, B = bp * c.y + ap * d.y; float m = max(dot(T, T), dot(B, B)); float s = m == 0.0 ? 0.0 : inversesqrt(m); return mat3(T * s, B * s, n); }`;

export function denim(tx, vev, snitt = SNITT.jeans) {
  const kord = !!snitt.bx, rute = kord ? [RILLER * RILLE, RILLER * RILLE] : [REN * REN_MM, INN * INN_MM];
  const u = { tSlit: { value: tx.slit }, tNx: { value: tx.nx }, tNy: { value: tx.ny }, tHul: { value: tx.hul }, tVask: { value: tx.vask }, tVev: { value: vev }, vevSkala: { value: new Vector2(snitt.x * 1000 / rute[0], snitt.y * 1000 / rute[1]) },
    rampe: { value: [0, 1, 2, 3, 4].map(() => new Vector3()) }, felt: { value: new Vector2(1, 0) }, mengde: { value: new Vector4(0, 1, 1, 1) }, inni: { value: new Color() }, mip: { value: .6 }, kutt: { value: 9 } };
  const m = new MeshPhysicalMaterial({ roughness: .95, metalness: 0, side: DoubleSide, sheen: 1, sheenRoughness: .5, sheenColor: new Color('#ffffff'), vertexColors: true, specularIntensity: .10 });
  m.userData.u = u; m.customProgramCacheKey = () => kord ? 'kord' : 'denim';
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA; varying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA = uv;').replace(...DEKK_V);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vP; uniform float kutt; uniform sampler2D tSlit, tNx, tNy, tHul, tVask, tVev; uniform vec2 vevSkala, felt; uniform vec4 mengde; uniform vec3 rampe[5], inni; uniform float mip; varying vec2 vA;
        vec4 gVev; bool gFor; float gHul, gYtre, gLys; ${TANGENT}
        float hsh(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float vst(vec2 p){ vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f); return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }
        // forskyv veven i hele rapporter, så mønsteret aldri gjentar seg synlig
        vec2 rapport(float k){ ${kord ? `return vec2(floor(hsh(vec2(k, 3.7)) * ${RILLER}.0) / ${RILLER}.0, hsh(vec2(k, 9.1)));` : `float a = floor(hsh(vec2(k, 3.7)) * 144.0), b = floor(hsh(vec2(k, 9.1)) * 25.0) * 4.0; return vec2(a / ${REN}.0, (a + b) / ${INN}.0);`} }
        vec4 vevUt(vec2 p){ vec2 dx = dFdx(p) * mip, dy = dFdy(p) * mip; float n = vst(p * 2.3) * 9.0, k = floor(n), f = smoothstep(.25, .75, n - k); return mix(textureGrad(tVev, p + rapport(k), dx, dy), textureGrad(tVev, p + rapport(k + 1.0), dx, dy), f); }
        vec3 farge(float w){ float x = clamp(w, 0.0, 1.0) * 4.0; vec3 c = mix(rampe[0], rampe[1], clamp(x, 0.0, 1.0)); c = mix(c, rampe[2], clamp(x - 1.0, 0.0, 1.0)); c = mix(c, rampe[3], clamp(x - 2.0, 0.0, 1.0)); return mix(c, rampe[4], clamp(x - 3.0, 0.0, 1.0)); }`)
      .replace('#include <map_fragment>', `
        if (vP.y > kutt) discard; ${SIDE} gYtre = gFor ? 1.0 : 0.0;
        vec2 pv = vec2(vA.x, 1.0 - vA.y) * vevSkala;
        ${kord ? `vec2 pm = pv * ${(RILLER * RILLE / 1000).toFixed(4)}; bool snu = pm.x > ${snitt.bx} || (pm.y > ${snitt.hy.toFixed(4)} && (pm.x < .32 || (pm.x > .735 && pm.x < .815))); if (snu) pv = pv.yx; // rillene går på tvers av linningen og langs hempene` : ''}
        gVev = vevUt(pv); float vm = textureLod(tVev, vec2(.5), 12.0).b; gHul = texture2D(tHul, vA).r;
        float slub = texture2D(tVev, pv * vec2(.21, .13) + .37).a - .5, slub2 = texture2D(tVev, pv * vec2(.47, .31) + .11).a - .5;
        float grunn = dot(texture2D(tVask, vA).rg, felt), sl = texture2D(tSlit, vA, log2(mip)).r - .5;
        gLys = mengde.x + .5 + (grunn - .5) * mengde.y + sl * mengde.z + (slub * .032 + slub2 * .036 + (gVev.b - vm) * 1.22) * mengde.w;
        vec3 c = farge(gLys); c = pow(c, vec3(2.2));
        vec3 ci = inni * (.80 + .55 * (gVev.b - vm) + slub * .2);
        diffuseColor.rgb = mix(ci, c, gYtre);`)
      .replace('#include <normal_fragment_begin>', NORMAL0)
      .replace('#include <color_fragment>', `float gAO = mix(vColor.g, vColor.r, gYtre);`)
      .replace('#include <normal_fragment_maps>', `
        mat3 tb = ramme(-vViewPosition, normal, vA * vec2(1.0, 1.0)); 
        vec2 nS = vec2(texture2D(tNx, vA).r, texture2D(tNy, vA).r) * 2.0 - 1.0, nV = (gVev.xy * 2.0 - 1.0);${kord ? ' if (snu) nV = -nV.yx;' : ''}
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
export function traad(tett) {
  const u = { traadF: { value: new Color() }, kutt: { value: 9 } };
  const m = new MeshPhysicalMaterial({ roughness: .75, specularIntensity: .35, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, vertexColors: true });
  m.userData.u = u; m.customProgramCacheKey = () => tett ? 'tett' : 'sting';      // to ulike leggere av samme kode
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vA; varying vec3 vP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA = uv;').replace(...DEKK_V);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vP; uniform float kutt; uniform vec3 traadF; varying vec2 vA; vec3 gN; ${TANGENT}
        float hs1(float n){ return fract(sin(n * 91.345) * 47453.5453); }`)
      .replace('#include <map_fragment>', 'if (vP.y > kutt) discard;' + (tett ? `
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
        float A = a + sk * (1.0 - a); diffuseColor.rgb = mix(traadF * .10, tf, a / max(A, .001)); diffuseColor.a = A;`))
      .replace('#include <color_fragment>', 'float gAO = vColor.r;')
      .replace('#include <normal_fragment_maps>', 'normal = normalize(ramme(-vViewPosition, normal, vA * vec2(1.0, .00186)) * gN);')
      .replace('#include <aomap_fragment>', 'reflectedLight.indirectDiffuse *= gAO; reflectedLight.indirectSpecular *= gAO * gAO;');
  };
  return m;
}

export function skilt(tegn, w, h, farge = true) { const c = document.createElement('canvas'); c.width = w; c.height = h; tegn(c.getContext('2d', { willReadFrequently: false }), w, h); const t = new CanvasTexture(c); if (farge) t.colorSpace = SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t; }
const slump = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
export function laertekstur(v) {
  return skilt((x, w, h) => {
    x.fillStyle = v.laer; x.fillRect(0, 0, w, h); const r = slump(7);
    for (let i = 0; i < 5200; i++) { x.fillStyle = r() > .5 ? 'rgba(255,236,204,.030)' : 'rgba(40,20,0,.034)'; const a = r() * 16 + 1.5; x.beginPath(); x.ellipse(r() * w, r() * h, a, a * (.15 + r() * .5), r() * 3, 0, 7); x.fill(); }
    x.strokeStyle = 'rgba(50,25,5,.13)'; for (let i = 0; i < 90; i++) { x.lineWidth = r() * 1.5; const a = r() * w, b = r() * h; x.beginPath(); x.moveTo(a, b); x.quadraticCurveTo(a + r() * 60 - 30, b + r() * 60, a + r() * 120 - 60, b + r() * 110); x.stroke(); }
    x.strokeStyle = 'rgba(255,240,215,.16)'; for (let i = 0; i < 60; i++) { x.lineWidth = r() * 1.3; const a = r() * w, b = r() * h; x.beginPath(); x.moveTo(a, b); x.lineTo(a + r() * 80 - 40, b + r() * 40 - 20); x.stroke(); }
    let g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, 'rgba(40,20,0,.28)'); g.addColorStop(.06, 'rgba(40,20,0,0)'); g.addColorStop(.93, 'rgba(40,20,0,0)'); g.addColorStop(1, 'rgba(40,20,0,.25)'); x.fillStyle = g; x.fillRect(0, 0, w, h);
    x.fillStyle = v.trykk; x.globalAlpha = .84; x.textAlign = 'center';
    if (v.lapp === 'enkel') { x.font = `700 ${h * .15}px "Arial Narrow",Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .50, w * .66); x.font = `600 ${h * .062}px Arial,sans-serif`; x.fillText('SINCE 1990', w / 2, h * .64, w * .3); }
    else {
    x.font = `700 ${h * .135}px "Arial Narrow",Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .23, w * .74);
    x.font = `600 ${h * .056}px Arial,sans-serif`; x.fillText('JEANS', w / 2, h * .42); x.fillText('INTELLIGENCE', w / 2, h * .495); x.fillText('SINCE 1990', w / 2, h * .645, w * .3); x.font = `600 ${h * .04}px Arial,sans-serif`; x.globalAlpha = .6; x.fillText('RELAXED FIT · CHRIS', w / 2, h * .85, w * .6); }
    x.globalAlpha = .9; x.setLineDash([15, 6]); x.lineCap = 'round'; x.strokeStyle = 'rgba(30,14,0,.45)'; x.lineWidth = 7; x.strokeRect(17, 19, w - 32, h - 32); x.strokeStyle = v.trykk; x.lineWidth = 4; x.strokeRect(16, 16, w - 32, h - 32);
  }, 960, 768);
}
export const merketekstur = (under = 'JEANS INTELLIGENCE') => skilt((x, w, h) => {
  // vevd merke med taggete sidekanter
  x.clearRect(0, 0, w, h); x.fillStyle = '#efeeea'; x.beginPath(); x.moveTo(6, 0); x.lineTo(w - 6, 0); for (let i = 0; i <= h; i += 7) x.lineTo(w - (i / 7 % 2 ? 1 : 9), i); x.lineTo(w - 6, h); x.lineTo(6, h); for (let i = h; i >= 0; i -= 7) x.lineTo(Math.round(i / 7) % 2 ? 1 : 9, i); x.closePath(); x.fill();
  x.globalCompositeOperation = 'source-atop'; for (let i = 0; i < h; i += 4) { x.fillStyle = i % 8 ? 'rgba(0,0,0,.05)' : 'rgba(255,255,255,.35)'; x.fillRect(0, i, w, 2); } for (let i = 0; i < w; i += 5) { x.fillStyle = 'rgba(0,0,0,.028)'; x.fillRect(i, 0, 2, h); }
  x.fillStyle = 'rgba(60,60,70,.16)'; x.fillRect(0, 0, 13, h); x.fillRect(w - 13, 0, 13, h);
  x.fillStyle = '#1b1c1f'; x.textAlign = 'center'; x.font = `800 ${h * .25}px "Arial Narrow",Arial,sans-serif`; x.fillText('JACK & JONES', w / 2, h * .52, w * .66); x.font = `600 ${h * .115}px Arial,sans-serif`; x.fillText(under, w / 2, h * .74, w * .46);
}, 768, 266);
// Preget på knappen: ring med bokstaver, brukes som høydekart
export const pregtekstur = () => skilt((x, w) => {
  x.fillStyle = '#808080'; x.fillRect(0, 0, w, w); x.translate(w / 2, w / 2); const r = slump(11); for (let i = 0; i < 1500; i++) { x.fillStyle = r() > .5 ? 'rgba(255,255,255,.05)' : 'rgba(0,0,0,.05)'; x.beginPath(); x.arc((r() - .5) * w, (r() - .5) * w, r() * 5, 0, 7); x.fill(); }
  x.fillStyle = '#fff'; x.font = `800 ${w * .092}px Arial,sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; const t = '· JACK & JONES · JEANS '; for (let i = 0; i < t.length; i++) { x.save(); x.rotate(i / t.length * Math.PI * 2); x.translate(0, -w * .335); x.fillText(t[i], 0, 0); x.restore(); }
}, 512, 512, false);

