// Tegner trykket på T-skjorta: node trykk.js <mappe med skrifter> <utmappe>
// En egen, forenklet strektegning av en hjørnekafé, laget her. Hvitt = blekk, svart = uten trykk (ett kanal).
// Skrifter (alle SIL Open Font License): Leckerli One, Pacifico, Norican, Dosis og Cabin.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [, , SKRIFT = '.', UT = '.'] = process.argv;
const SKRIFTER = { Leckerli: 'Leckerli.ttf', Pacifico: 'Pacifico.ttf', Norican: 'Norican.ttf', Dosis: 'Dosis.ttf', Cabin: 'Cabin.ttf' };

function tegn(W) {                                             // kjøres i nettleseren. Målene er 864 x 1214
  const c = document.createElement('canvas'), S = W / 864; c.width = W; c.height = Math.round(1214 * S); const x = c.getContext('2d'); x.scale(S, S); x.fillStyle = '#000'; x.fillRect(0, 0, 864, 1214);
  let fro = 7; const r = () => { fro = (fro * 1103515245 + 12345) % 2147483648; return fro / 2147483648; }, BL = '#fff', PA = '#000';
  const L = (a, b, t) => a + (b - a) * t, P2 = (a, b, t) => [L(a[0], b[0], t), L(a[1], b[1], t)];
  // blekkstrek med litt ujevn bredde og hånd
  const strek = (p, w = 1.5, farge = BL, uro = .45) => { x.strokeStyle = farge; x.lineCap = x.lineJoin = 'round'; let q = [], f1 = r() * 9, f2 = r() * 9; for (let i = 0; i < p.length - 1; i++) { const l = Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]), n = Math.max(1, Math.ceil(l / 5)); for (let k = 0; k < n; k++) q.push(P2(p[i], p[i + 1], k / n)); } q.push(p[p.length - 1]);
    q = q.map(([a, b], i) => [a + Math.sin(i * .61 + f1) * uro + (r() - .5) * uro * .5, b + Math.cos(i * .53 + f2) * uro + (r() - .5) * uro * .5]); for (let i = 0; i < q.length - 1; i++) { x.lineWidth = (w * 1.3 + .25) * (.78 + .34 * Math.sin(i * .37 + f2) * .6 + .22 * r()); x.beginPath(); x.moveTo(...q[i]); x.lineTo(...q[i + 1]); x.stroke(); } };
  const flate = (p, farge = PA) => { x.fillStyle = farge; x.beginPath(); p.forEach((a, i) => i ? x.lineTo(...a) : x.moveTo(...a)); x.closePath(); x.fill(); };
  const boks = (a, b, d, h, w = 1.5, fyll) => { const p = [[a, b], [a + d, b], [a + d, b + h], [a, b + h], [a, b]]; if (fyll) flate(p, fyll); if (w) strek(p, w); };
  const bue = (cx, cy, rx, ry, a, b, n = 40) => Array.from({ length: n + 1 }, (_, i) => { const v = L(a, b, i / n) * Math.PI / 180; return [cx + Math.cos(v) * rx, cy + Math.sin(v) * ry]; });
  const ring = (cx, cy, rx, ry, w, farge) => strek(bue(cx, cy, rx, ry, 0, 360, 26), w, farge, .25);
  const skra = (p, tett, w, vinkel = 45) => { x.save(); x.beginPath(); p.forEach((a, i) => i ? x.lineTo(...a) : x.moveTo(...a)); x.closePath(); x.clip(); const X = p.map(a => a[0]), Y = p.map(a => a[1]), cx = (Math.min(...X) + Math.max(...X)) / 2, cy = (Math.min(...Y) + Math.max(...Y)) / 2, R = Math.hypot(Math.max(...X) - Math.min(...X), Math.max(...Y) - Math.min(...Y)) / 2 + 4, v = vinkel * Math.PI / 180; for (let d = -R; d < R; d += tett * (.8 + .4 * r())) strek([[cx + Math.cos(v) * -R - Math.sin(v) * d, cy + Math.sin(v) * -R + Math.cos(v) * d], [cx + Math.cos(v) * R - Math.sin(v) * d, cy + Math.sin(v) * R + Math.cos(v) * d]], w); x.restore(); };

  // ---------- huset ----------
  x.save(); x.beginPath(); x.rect(205, 386, 490, 640); x.clip();
  // gata innover til høyre: etasjer, vinduer og balkonger i perspektiv mot ett punkt
  const G = (u, v) => { const t = u / (u + (1 - u) * 2.6), X = 536 + 152 * (1 - Math.pow(1 - t, 1.0)), a = L(262, 700, (X - 536) / 152), b = L(700, 800, (X - 536) / 152); return [X, L(a, b, v)]; };
  const gf = (u0, v0, u1, v1) => [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)];
  strek([G(0, 0), G(1, 0)], 1.8); strek([G(0, .045), G(1, .045)], 1.2);
  for (const [v0, v1] of [[.09, .24], [.33, .49], [.57, .73], [.80, .93]]) {
    strek([G(0, v1 + .025), G(1, v1 + .025)], 2.2); strek([G(0, v1 + .045), G(1, v1 + .045)], 1);
    for (let i = 0; i < 9; i++) { const a = .03 + i * .108, b = a + .062, m = (a + b) / 2, q = gf(a, v0, b, v1); flate(q, i % 3 === 1 ? PA : BL); strek([...q, q[0]], 1.3); strek([G(m, v0), G(m, v1)], 1.1, i % 3 === 1 ? BL : PA); strek([G(a, L(v0, v1, .35)), G(b, L(v0, v1, .35))], .9, i % 3 === 1 ? BL : PA); if (i % 3 === 1) skra(q, 4, .9, 60);
      const d = gf(a - .012, v1 - .045, b + .012, v1 + .02); flate(d, PA); strek([...d, d[0]], 1.1); for (let k = 1; k < 5; k++) strek([P2(d[0], d[1], k / 5), P2(d[3], d[2], k / 5)], .8); }
  }
  for (let i = 0; i < 6; i++) { const a = .30 + i * .12, p = G(a, 0), q = G(a + .05, 0); flate([[p[0], p[1] + 2], [p[0], p[1] - 26 + i * 3], [q[0], q[1] - 24 + i * 3], [q[0], q[1] + 2]], PA); strek([[p[0], p[1]], [p[0], p[1] - 26 + i * 3], [q[0], q[1] - 24 + i * 3], [q[0], q[1]]], 1.3); }
  // veggen til venstre
  strek([[268, 386], [268, 652]], 1.6); strek([[290, 386], [290, 655]], 1); for (let y = 398; y < 650; y += 21) strek([[268, y], [(y / 21 | 0) % 2 ? 290 : 281, y]], 1);
  for (const [y, h] of [[396, 98], [537, 112]]) { boks(205, y, 38, h, 1.6); strek([[238, y], [238, y + h]], 1); strek([[228, y + 4], [222, y + h * .62]], 1); skra([[205, y + 4], [226, y + 4], [220, y + h * .6], [205, y + h * .6]], 5, .9, 70); const t = y + h - 36; flate([[205, t], [245, t], [245, t + 38], [205, t + 38]], PA); boks(205, t, 40, 37, 1.6); for (let i = 208; i < 244; i += 6) strek([[i, t + 3], [i, t + 34]], .9); for (const i of [214, 232]) ring(i, t + 18, 7, 9, 1); }
  strek([[205, 512], [268, 512]], 1.4); strek([[205, 520], [268, 519]], 1);
  // hjørnet: to etasjer med franske vinduer
  const vindu = (a, b, d, h) => { boks(a - 6, b - 7, d + 12, h + 8, 1.4); boks(a, b, d, h, 1.7); const m = a + d / 2; for (const [s, e] of [[a + 3, m - 1.5], [m + 1.5, a + d - 3]]) { boks(s, b + 4, e - s, h - 6, 1.1); strek([[s, b + h * .33], [e, b + h * .33]], 1.1); strek([[s, b + h * .64], [e, b + h * .64]], 1); const l = s < m - 5; flate(l ? [[s + 1, b + 5], [s + 8, b + 5], [s + 3, b + h * .55], [s + 1, b + h * .7]] : [[e - 1, b + 5], [e - 8, b + 5], [e - 3, b + h * .55], [e - 1, b + h * .7]], BL); } strek([[a + d * .62, b + h * .58], [a + d * .80, b + h * .38]], .9); };
  vindu(324, 390, 52, 86); vindu(417, 390, 56, 86); vindu(316, 533, 56, 112); vindu(417, 533, 60, 112);
  // balkongen
  const rek = (cy, rx = 119, ry = 13, a = 4, b = 176) => bue(408, cy, rx, ry, a, b); flate([...rek(456), ...rek(512).reverse()], PA);
  strek(rek(453), 2.8); strek(rek(460), 1.1); strek(rek(499), 1.4); for (let i = 0; i <= 40; i++) { const v = L(6, 174, i / 40) * Math.PI / 180, X = 408 + Math.cos(v) * 119, Y = Math.sin(v) * 13; strek([[X, 460 + Y], [X, 499 + Y]], i % 8 ? 1 : 2, BL, .2); if (i % 4 === 2) ring(X, 480 + Y, 4.2, 7, 1); }
  flate([...rek(505, 124, 15), ...rek(518, 118, 15).reverse()], BL); strek(rek(512, 124, 15), .9, PA); strek(rek(524, 112, 14, 10, 170), 1.2);
  for (const [X, Y] of [[298, 522], [376, 535], [396, 536], [500, 529], [516, 524]]) { flate([[X - 5, Y], [X + 6, Y], [X + 5, Y + 14], [X + 1, Y + 26], [X - 3, Y + 15]], BL); strek([[X, Y + 3], [X, Y + 16]], .9, PA); }
  // gjerdene foran vinduene i andre etasje
  for (const [a, d] of [[297, 80], [411, 80]]) { const b = 598, h = 45; flate([[a, b], [a + d, b], [a + d, b + h], [a, b + h]], PA); strek([[a - 2, b], [a + d + 2, b]], 3); strek([[a, b + 6], [a + d, b + 6]], 1); strek([[a - 1, b + h], [a + d + 1, b + h]], 2.4); for (let i = 0; i <= 10; i++) { const X = a + d * i / 10; strek([[X, b], [X, b + h]], i % 5 ? .9 : 1.8, BL, .2); if (i < 10 && i % 2 === 0) { ring(X + d / 10, b + 17, 5.4, 7, 1.1); ring(X + d / 10, b + 33, 5.4, 6.5, 1.1); } } }
  // blomsterampel
  strek([[539, 640], [524, 640], [522, 628]], 1.8); flate([[508, 622], [536, 622], [531, 646], [522, 655], [513, 646]], BL); for (let i = 0; i < 46; i++) { const v = r() * 6.28, q = Math.sqrt(r()), X = 523 + Math.cos(v) * q * 23, Y = 607 + Math.sin(v) * q * 15; x.fillStyle = r() < .72 ? BL : PA; x.beginPath(); x.ellipse(X, Y, 2.2 + r() * 2.6, 1.4 + r() * 1.6, r() * 3, 0, 7); x.fill(); }
  // gesimsen over kafeen
  const ges = d => [[205, 664 + d], [262, 660 + d], [290, 655 + d], [340, 652 + d], [420, 651 + d], [500, 654 + d], [548, 664 + d], [600, 690 + d], [652, 727 + d], [690, 755 + d]]; flate([...ges(0), ...ges(24).reverse()], PA); strek(ges(0), 2.4); strek(ges(6), 1); strek(ges(12), 3); strek(ges(20), 1.1);
  // ---------- kafeen ----------
  strek([[205, 733], [252, 731]], 1.2); strek([[205, 740], [252, 738]], 1); boks(222, 762, 32, 172, 1.4); boks(228, 772, 20, 96, 1); boks(228, 880, 20, 46, 1); strek([[233, 800], [242, 784]], .9); strek([[233, 812], [243, 794]], .9);
  boks(258, 756, 38, 196, 1.6, PA); boks(265, 768, 24, 106, 1.1); boks(265, 886, 24, 56, 1.1);
  boks(298, 756, 196, 128, 2.4, PA); boks(303, 761, 186, 118, 1.1);
  // inne i kafeen
  strek([[303, 846], [489, 846]], 1.1); for (const X of [318, 330, 462, 476]) boks(X, 822 + (X % 3) * 3, 8, 24 - (X % 3) * 3, 1); boks(310, 850, 172, 22, 1); for (let X = 322; X < 480; X += 14) strek([[X, 850], [X, 872]], .8);
  strek([[366, 761], [366, 780]], 1.2); flate([[356, 792], [360, 781], [372, 781], [376, 792]], BL); x.fillStyle = BL; x.beginPath(); x.ellipse(366, 804, 11, 13, 0, 0, 7); x.fill(); strek(bue(366, 804, 6, 8, 200, 330), 1.2, PA); strek([[362, 806], [370, 806]], 1.2, PA);
  for (const [X, Y, h] of [[362, 846, 30], [415, 850, 22], [330, 846, 16]]) { for (let i = -4; i <= 4; i++) strek(bue(X + i * 3.2, Y, Math.abs(i) * 2.2 + 1, h - Math.abs(i) * 2, 270, i < 0 ? 200 : 340, 8), 2); flate([[X - 9, Y], [X + 9, Y], [X + 6, Y + 14], [X - 6, Y + 14]], PA); strek([[X - 9, Y], [X + 9, Y], [X + 6, Y + 14], [X - 6, Y + 14], [X - 9, Y]], 1.3); }
  boks(452, 792, 27, 20, 1.5, PA); strek([[456, 806], [462, 799], [467, 804], [475, 797]], 1); boks(446, 768, 8, 12, 1.2); for (let i = 0; i < 4; i++) { strek([[318 + i * 2, 784 + i * 5], [322 + i * 2, 770 + i * 4]], .8); ring(320 + i * 9, 830, 3, 4, .9); }
  for (const X of [344, 391, 438]) { flate([[X - 2.6, 758], [X + 2.6, 758], [X + 2.6, 882], [X - 2.6, 882]], BL); strek([[X, 760], [X, 881]], 1.1, PA, .15); }
  for (const [a, b] of [[402, 772], [410, 776], [352, 800], [452, 822], [312, 806]]) strek([[a, b + 26], [a + 17, b]], .9);
  // sidevinduet
  const sv = [[507, 762], [552, 770], [552, 872], [507, 882]]; flate(sv, PA); strek([...sv, sv[0]], 2.2); strek([[512, 768], [547, 775], [547, 867], [512, 876], [512, 768]], 1); boks(515, 798, 11, 14, 1.2); boks(531, 790, 12, 15, 1.2); for (let i = 0; i < 40; i++) { x.fillStyle = r() < .75 ? BL : PA; x.beginPath(); x.ellipse(515 + r() * 30, 832 + r() * 22, 3.2 * r() + 1.4, 2.2 * r() + 1, r() * 3, 0, 7); x.fill(); } flate([[517, 854], [543, 854], [540, 870], [520, 872]], PA); strek([[517, 854], [543, 854], [540, 870], [520, 872], [517, 854]], 1.3);
  // terrassen innover: mørke stoler og stolper under markisene
  flate([[556, 770], [686, 800], [686, 824], [640, 862], [556, 880]], PA); for (let i = 0; i < 15; i++) { const t = 1 - Math.pow(1 - i / 15, 1.6), X = L(566, 682, t), a = L(772, 802, t), b = L(886, 824, t); flate([[X, a], [X + L(6, 1.6, t), a], [X + L(6, 1.6, t), b], [X, b]], BL); if (i % 2) for (let k = 0; k < 9; k++) { x.fillStyle = BL; x.beginPath(); x.ellipse(X + L(12, 3, t) + r() * L(8, 2, t), L(a, b, .12 + .3 * r()), L(4, 1.4, t), L(3, 1.2, t), r() * 3, 0, 7); x.fill(); } }
  for (let i = 0; i < 17; i++) { const t = 1 - Math.pow(1 - i / 17, 1.5), X = L(592, 681, t), Y = L(950, 832, t), k = L(1, .20, t); strek([[X - 16 * k, Y - 84 * k + 18 * t], [X - 12 * k, Y - 36 * k], [X + 14 * k, Y - 34 * k], [X + 17 * k, Y - 82 * k + 18 * t], [X - 16 * k, Y - 84 * k + 18 * t]], 3.4 * k + 1); strek([[X - 11 * k, Y - 36 * k], [X - 17 * k, Y]], 2.8 * k + .8); strek([[X + 12 * k, Y - 36 * k], [X + 18 * k, Y - 4 * k]], 2.8 * k + .8); skra([[X - 15 * k, Y - 80 * k + 18 * t], [X + 15 * k, Y - 80 * k + 18 * t], [X + 13 * k, Y - 36 * k], [X - 11 * k, Y - 36 * k]], 4 * k + 1, 1.6 * k + .5, i % 2 ? 40 : 130); }
  // markisene
  const mark = (p, n, v) => { flate(p, PA); strek([...p, p[0]], 2); for (let i = 1; i < n; i++) strek([P2(p[0], p[1], i / n), P2(p[3], p[2], i / n)], .9); const q = [P2(p[3], p[2], 0), P2(p[3], p[2], 1)], R = []; for (let i = 0; i <= n * 2; i++) { const t = i / (n * 2), a = P2(q[0], q[1], t); R.push([a[0], a[1] + (i % 2 ? v + 5 : v)]); } flate([q[0], q[1], ...R.slice().reverse()], PA); strek([q[0], ...R, q[1]], 1.5); };
  mark([[553, 698], [604, 716], [654, 742], [560, 733]], 5, 11); mark([[610, 722], [646, 746], [674, 766], [632, 757]], 4, 7); mark([[648, 750], [668, 768], [686, 782], [660, 776]], 3, 5);
  flate([[498, 682], [553, 698], [560, 733], [520, 748]], BL); strek([[504, 690], [546, 726]], 1.2, PA); strek([[512, 688], [552, 716]], 1.2, PA); mark([[278, 681], [494, 681], [510, 742], [256, 742]], 9, 12);
  flate([[246, 700], [274, 679], [256, 742], [248, 726]], BL);
  // sokkelen
  flate([[258, 884], [552, 884], [548, 950], [262, 954]], PA); strek([[258, 885], [505, 885], [553, 876]], 2.6); strek([[258, 891], [505, 892], [552, 883]], 1); boks(300, 899, 92, 40, 1.2); boks(400, 899, 92, 40, 1.2); strek([[258, 948], [500, 949], [556, 936]], 2.2); strek([[506, 892], [506, 946]], 1.5);
  // bord og stoler foran
  const stol = (X, Y, k = 1, s = 1) => { const T = (a, b) => [X + a * k * s, Y + b * k], rygg = [T(-19, -56), T(-17, -68), T(-8, -74), T(8, -74), T(17, -68), T(19, -56), T(15, -34), T(-15, -34)]; flate(rygg, PA); strek([...rygg, rygg[0]], 2.6 * k); for (let i = -2; i <= 2; i++) strek([T(i * 5.6, -72 + Math.abs(i)), T(i * 5, -35)], 1 * k + .3); for (let i = 0; i < 3; i++) strek([T(-17, -63 + i * 9), T(17, -63 + i * 9)], .8 * k + .2); flate([T(-17, -34), T(17, -34), T(19, -26), T(-19, -26)], BL); for (const [a, b] of [[-15, -20], [15, 20]]) strek([T(a, -28), T(b, 2)], 2.8 * k); strek([T(-16, -12), T(16, -12)], 1.6 * k); };
  const side = (X, Y, s, k = 1) => { const T = (a, b) => [X + a * k * s, Y + b * k]; const p = [T(-19, -72), T(-11, -75), T(-4, -38), T(-12, -34)]; flate(p, PA); strek([...p, p[0]], 2.4 * k); skra(p, 4, 1, 50); strek([T(-12, -36), T(16, -35)], 3.4 * k); strek([T(-9, -34), T(-16, 2)], 2.6 * k); strek([T(14, -34), T(19, 0)], 2.6 * k); strek([T(2, -34), T(-4, -4)], 1.8 * k); strek([T(6, -34), T(10, -6)], 1.8 * k); strek([T(-12, -16), T(16, -16)], 1.3 * k); };
  const bord = (X, Y, b, h) => { strek([[X, Y], [X, Y + h]], 4.4); strek([[X - 17, Y + h + 5], [X - 6, Y + h - 5], [X, Y + h - 9], [X + 7, Y + h - 5], [X + 18, Y + h + 4]], 3); const p = bue(X, Y, b, 6, 0, 360); flate(p, PA); strek(p, 2.2); strek(bue(X, Y + 3.5, b, 6, 8, 172), 1.4); };
  stol(365, 958, 1); stol(446, 959, 1); side(246, 962, 1, 1); bord(271, 899, 31, 58); side(303, 960, -1, .98); boks(262, 884, 6, 9, 1.2, PA); boks(276, 885, 6, 8, 1.2, PA);
  side(524, 962, 1, 1.02); bord(556, 897, 33, 62); side(590, 966, -1, 1.02); boks(546, 882, 6, 9, 1.2, PA); boks(563, 883, 6, 8, 1.2, PA);
  // lykt og fortau
  strek([[677, 800], [677, 703]], 1.8); flate([[673, 703], [681, 703], [683, 690], [677, 682], [671, 690]], BL); strek([[677, 676], [677, 684]], 1.6);
  for (const [a, b, d, e] of [[222, 968, 252, 962], [238, 980, 330, 978], [262, 990, 300, 989], [318, 984, 420, 988], [352, 972, 410, 970], [470, 975, 508, 972], [430, 994, 520, 992], [502, 1003, 640, 1008], [540, 986, 632, 990], [600, 972, 668, 955], [642, 962, 652, 948], [566, 1000, 552, 1010], [622, 1002, 612, 990], [470, 1003, 486, 992], [650, 935, 682, 905], [660, 950, 676, 930], [288, 972, 318, 970]]) strek([[a, b], [(a + d) / 2, (b + e) / 2 + 1], [d, e]], 1.3);
  x.restore();
  // huset er litt slitt i trykket øverst
  x.globalCompositeOperation = 'source-over'; for (let i = 0; i < 90; i++) { x.fillStyle = PA; x.beginPath(); x.ellipse(210 + r() * 480, 385 + r() * r() * 7, 3 + r() * 9, .6 + r() * 1.6, 0, 0, 7); x.fill(); }

  // ---------- tekstene ----------
  const skriv = (t, font, X, Y, { b, rot = 0, skrå = 0, sy = 1, tykk = 0, omriss, skygge = 0, avst = 0 } = {}) => { x.save(); x.translate(X, Y); x.rotate(rot * Math.PI / 180); x.transform(1, 0, Math.tan(skrå * Math.PI / 180), 1, 0, 0); x.font = font; if (avst) x.letterSpacing = avst + 'px'; const w = x.measureText(t).width, k = b ? b / w : 1; x.scale(k, k * sy); x.lineJoin = 'round'; x.fillStyle = x.strokeStyle = BL;
    if (omriss) { for (let i = skygge; i > 0; i -= .5) { x.lineWidth = omriss * 2; x.strokeText(t, i, i); } x.lineWidth = omriss * 2; x.strokeText(t, 0, 0); x.fillStyle = PA; x.fillText(t, 0, 0); } else { if (tykk) { x.lineWidth = tykk; x.strokeText(t, 0, 0); } x.fillText(t, 0, 0); } x.restore(); };
  // navnet: stor L for seg, så resten, som er litt mindre og stiger mot høyre
  skriv('L', '300px Leckerli', 58, 428, { b: 212, rot: -13, skrå: -9, sy: 1.14, tykk: 3 }); skriv('uca', '200px Leckerli', 268, 286, { b: 322, rot: -15, skrå: -7, sy: 1.18, tykk: 5 }); skriv('s', '200px Pacifico', 606, 212, { b: 104, rot: -10, skrå: -12, sy: 1.34, tykk: 5 });
  flate([[593, 28], [612, 30], [604, 78], [592, 79]], BL); strek([[600, 34], [599, 72]], 14, BL, 0);
  skriv('ALWAYS A', '600 48px Dosis', 550, 326, { b: 178, rot: 1.5, tykk: .9, avst: 1.5 }); skriv('GOOD TIME', '600 48px Dosis', 613, 393, { b: 186, rot: 1.2, tykk: .9, avst: 1.5 });
  skriv('Drinks', '90px Norican', 152, 1085, { b: 246, rot: 1, tykk: .8 }); skriv('TO GO', '700 64px Cabin', 416, 1083, { b: 208, omriss: 1.7, skygge: 3, avst: 3 });
  flate([[662, 1049], [712, 1049], [712, 1033], [750, 1059], [712, 1087], [712, 1070], [662, 1070]], BL); skriv('247 W 29TH ST', '700 34px Cabin', 331, 1136, { b: 238, omriss: 1.2, skygge: 2, avst: 2 }); skriv('NYC', '700 34px Cabin', 418, 1177, { b: 66, omriss: 1.2, skygge: 2, avst: 2 });
  return c.toDataURL('image/webp', .86);
}
(async () => {
  const b = await chromium.launch(), p = await b.newPage(); p.on('pageerror', e => console.log('ERR', e.message));
  const css = Object.entries(SKRIFTER).map(([n, f]) => `@font-face{font-family:${n};font-weight:100 900;src:url(data:font/ttf;base64,${fs.readFileSync(path.join(SKRIFT, f)).toString('base64')})}`).join('');
  await p.setContent(`<style>${css}</style>` + Object.keys(SKRIFTER).map(n => `<p style="font:700 20px ${n}">Luca’s 247</p>`).join('')); await p.evaluate(() => document.fonts.ready);
  for (const [n, w] of [['4k', 2048], ['2k', 1024]]) { const d = await p.evaluate(tegn, w), f = path.join(UT, `luca-trykk-${n}.webp`); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); console.log(f, fs.statSync(f).size); }
  await b.close();
})();
