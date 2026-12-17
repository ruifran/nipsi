"use strict";
/* Zeichnet die Insel von der Seite. Alles entsteht aus kleinen Rechtecken auf
   einer 360 Pixel hohen Leinwand, die dann vergrössert wird. */

const W = 1200, H = 360, HORIZONT = 248;
const Z = { geboren: false, natur: [], werke: [], gelaende: null, v: 0, gv: 0 };
const leinwand = document.getElementById("welt");
const aus = leinwand.getContext("2d");
const bild = document.createElement("canvas");
let c = bild.getContext("2d");
const bodenBild = document.createElement("canvas"), bc = bodenBild.getContext("2d");
const dunkel = document.createElement("canvas"), dc = dunkel.getContext("2d");
bodenBild.width = W; bodenBild.height = H;
// Die Welt hat feste Grenzen: Von RAND_L bis RAND_R ist immer alles im Bild, nur das Wesen bewegt sich.
// Einzig im Hochformat wäre das zu klein. Dort steht ein fester Ausschnitt, den man selbst verschiebt.
const RAND_L = 150, RAND_R = 1140;
let VB = 600, VH = H, OBEN = 0, ganz = true, massstab = 2, kamera = 300, kameraZiel = null, wx = 520, wy = 200;
// Lupe: Man kann näher heranschauen. Gezoomt wird nur das fertige Bild, die Welt selbst bleibt gleich.
let zoom = 1, zoomZiel = 1, zmx = 0, zmy = 0, folgt = false;
const ZOOM_MAX = 6;
let partikel = [], blitz = 0, flutGlatt = 90, blitzNr = null, einschlag = null;

const hash = (n) => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
const misch = (a, b, t) => a + (b - a) * t;
const klemm = (v, a, b) => Math.max(a, Math.min(b, v));
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const rgb = (f, a = 1) => `rgba(${f[0] | 0},${f[1] | 0},${f[2] | 0},${a})`;
const ton = (h, d) => { const f = hex(h); return rgb(f.map((v) => klemm(d > 0 ? v + (255 - v) * d : v * (1 + d), 0, 255))); };
const mf = (a, b, t) => a.map((v, i) => misch(v, b[i], t));

function groesse() {
  const r = leinwand.getBoundingClientRect(), dpr = Math.min(3, devicePixelRatio || 1);
  leinwand.width = Math.round(r.width * dpr); leinwand.height = Math.round(r.height * dpr);
  const neu = r.width >= 640 || r.width > r.height;
  if (neu !== ganz && !neu) kamera = wx - r.width / (r.height / H) / 2;
  ganz = neu;
  massstab = ganz ? Math.min(r.width / (RAND_R - RAND_L), r.height / H) : r.height / H;
  VB = Math.min(W, Math.ceil(r.width / massstab));
  VH = Math.max(H, Math.ceil(r.height / massstab)); OBEN = VH - H;   // zusätzlicher Himmel über der Szene
  if (ganz) kamera = (RAND_L + RAND_R - VB) / 2;
  bild.width = dunkel.width = VB; bild.height = dunkel.height = VH;
  aus.imageSmoothingEnabled = false;
}

/* ---------- Pixelformen ---------- */
function R(x, y, b, h, f) { c.fillStyle = f; c.fillRect(Math.round(x), Math.round(y), Math.round(b), Math.round(h)); }
function ell(x, y, rx, ry, f, von = -1, bis = 1, k = c) {
  k.fillStyle = f;
  for (let j = Math.round(-ry); j <= Math.round(ry); j++) {
    const t = j / (ry + .4);
    if (t < von || t > bis) continue;
    const b = Math.round(rx * Math.sqrt(Math.max(0, 1 - t * t)));
    if (b > 0) k.fillRect(Math.round(x) - b, Math.round(y) + j, b * 2, 1);
  }
}
function strich(x0, y0, x1, y1, f, d = 1) {
  c.fillStyle = f;
  const n = Math.max(1, Math.ceil(Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0))));
  for (let i = 0; i <= n; i++)
    c.fillRect(Math.round(misch(x0, x1, i / n) - d / 2), Math.round(misch(y0, y1, i / n) - d / 2), d, d);
}

/* ---------- Himmel ---------- */
const HIMMEL = [ // Stunde, oben, Mitte, Horizont
  [0, "#0d1530", "#17264a", "#27406a"], [4.8, "#131d3d", "#2a3560", "#57557f"],
  [6.2, "#3c5688", "#b07f93", "#f0b184"], [8, "#4d8fbd", "#8fbfcf", "#dfe3cd"],
  [13, "#3f89bd", "#83bcd2", "#cfe5dc"], [18, "#4a7fae", "#a9b6b8", "#eed3a0"],
  [20, "#3d4a80", "#b8697a", "#f39a62"], [21.5, "#1c2750", "#41406f", "#8d5f78"], [24, "#0d1530", "#17264a", "#27406a"]];
function himmelfarben(st, grau) {
  let i = 0; while (HIMMEL[i + 1][0] < st) i++;
  const a = HIMMEL[i], b = HIMMEL[i + 1], t = (st - a[0]) / (b[0] - a[0]);
  return [1, 2, 3].map((k) => {
    const f = mf(hex(a[k]), hex(b[k]), t), m = (f[0] + f[1] + f[2]) / 3;
    return mf(f, [m * .82, m * .88, m * .95], grau);
  });
}
const licht = (st) => klemm(Math.min((st - 4.8) / 2.2, (21.6 - st) / 2.2), 0, 1);   // 0 Nacht, 1 Tag

function himmel(t, st, we, F) {
  for (let y = -OBEN; y < HORIZONT; y += 2) {       // Bänder mit leichtem Raster an den Übergängen
    const p = (y + OBEN) / (HORIZONT + OBEN), f = p < .5 ? mf(F[0], F[1], p * 2) : mf(F[1], F[2], (p - .5) * 2);
    c.fillStyle = rgb(f); c.fillRect(0, y, VB, 2);
  }
  const nacht = 1 - licht(st), truebe = { klar: 0, wind: .3, wolkig: .6 }[we.art] ?? .95;
  if (nacht > .1) for (let i = 0; i < 130 + OBEN / 2; i++) {
    const x = (hash(i) * W * 1.1 - kamera * .04) % W, y = hash(i + 500) * (190 + OBEN) - OBEN;
    const a = nacht * (1 - truebe) * (.35 + .65 * Math.abs(Math.sin(t * (.3 + hash(i + 9)) + i)));
    if (x >= 0 && x < VB && a > .03) { c.fillStyle = `rgba(235,240,255,${a})`; c.fillRect(x | 0, y | 0, hash(i + 77) > .92 ? 2 : 1, 1); }
  }
  const s = (st - 5.5) / 15.5;
  if (s > -.03 && s < 1.03) {
    const x = VB * (.08 + .84 * s), y = HORIZONT + 8 - Math.sin(Math.PI * klemm(s, 0, 1)) * (205 + OBEN * .75);
    c.globalAlpha = 1 - truebe * .85;
    ell(x, y, 30, 30, "rgba(255,236,180,.10)"); ell(x, y, 21, 21, "rgba(255,236,180,.16)");
    ell(x, y, 12, 12, "#fff1c4"); c.globalAlpha = 1;
  }
  const m = ((st + 24 - 19.5) % 24) / 11.5;
  if (m < 1) {
    const x = VB * (.1 + .8 * m), y = HORIZONT - Math.sin(Math.PI * m) * (190 + OBEN * .75);
    c.globalAlpha = klemm(nacht * 1.5, 0, 1) * (1 - truebe * .85);
    ell(x, y, 20, 20, "rgba(200,215,245,.09)"); ell(x, y, 9, 9, "#e4e8f0");
    ell(x - 3, y - 2, 2, 2, "#c5cbd9"); ell(x + 3, y + 3, 1.6, 1.6, "#c5cbd9"); c.globalAlpha = 1;
  }
}
function wolken(t, we, F) {
  const n = { klar: 3, wind: 7, wolkig: 12, nebel: 6, regen: 18, sturm: 23 }[we.art], dk = { regen: -.25, sturm: -.45 }[we.art] || 0;
  for (let i = 0; i < n; i++) {
    const g = 14 + hash(i * 3) * 26, sp = W + 300;
    const x = ((hash(i + 40) * sp + t * (2 + we.wind * 14) * (.5 + hash(i) * .7) - kamera * .12) % sp + sp) % sp - 150;
    if (x > VB + 90) continue;
    const y = 26 - OBEN * .7 + hash(i + 90) * (105 + OBEN * .7), hell = mf(F[2], [255, 255, 255], .5 + dk), tief = mf(F[1], [255, 255, 255], .14 + Math.max(0, dk));
    const a = 1;
    for (const [f, dy] of [[rgb(dk ? mf(tief, [40, 48, 60], -dk) : tief, a), 3], [rgb(dk ? mf(hell, [60, 68, 80], -dk * 1.4) : hell, a), 0]])
      for (let j = 0; j < 5; j++) ell(x + (j - 2) * g * .62, y + dy + Math.abs(j - 2) * 2.5, g * (.75 - Math.abs(j - 2) * .14), g * (.36 - Math.abs(j - 2) * .07), f);
  }
}
function ferne(F) {
  for (const [par, h, f, s] of [[.08, 34, .62, 3], [.16, 20, .42, 8]]) {
    c.fillStyle = rgb(mf([38, 62, 78], F[2], f));
    for (let x = 0; x < VB; x += 2) {
      const k = (x + kamera * par) / 60 + s;
      const y = h * (Math.sin(k) * .5 + Math.sin(k * 2.3 + s) * .3 + Math.sin(k * 5.1) * .07) - 4;
      if (y > 0) c.fillRect(x, HORIZONT - Math.round(y), 2, Math.round(y));
    }
  }
}

/* ---------- Boden und Meer ---------- */
function malBoden() {
  bc.clearRect(0, 0, W, H);
  const g = Z.gelaende;
  for (let x = 0; x < W; x++) {
    const y = H - g[x], sand = x < 425 || g[x] < 100, uebergang = !sand && x < 460 && hash(x) > (x - 425) / 35;
    const SAND = [[213, 190, 140], [190, 163, 116], [150, 124, 92]], ERDE = [[124, 88, 64], [100, 72, 57], [74, 59, 54]];
    for (let yy = y; yy < H; yy++) {
      const t = yy - y, n = hash(x * .37 + yy * 91.7), n2 = hash(Math.floor(x / 7) + Math.floor((yy + Math.sin(x / 40) * 6) / 5) * 57);
      const erde = (x < 1060 && g[x] < 235 && hash(Math.floor(x / 2) * 3.1 + Math.floor(yy / 2) * 17.3) > (x - 420 - Math.sin(yy / 9) * 8) / 44) ? SAND : ERDE;
      let f = t < 16 + n * 6 ? erde[0] : t < 48 + n * 10 ? erde[1] : erde[2];
      const l = 1 + (n2 - .5) * .13 + (n > .96 ? -.12 : 0);
      bc.fillStyle = rgb(f.map((v) => v * l)); bc.fillRect(x, yy, 1, 1);
    }
    if (!sand && !uebergang) {
      const d = 5 + hash(x * 3.3) * 4;
      bc.fillStyle = x > 1072 ? "#6f8058" : "#5c8a4c"; bc.fillRect(x, y, 1, d);
      bc.fillStyle = "#83ad5d"; bc.fillRect(x, y, 1, 2);
      if (hash(x * 7.7) > .62) { bc.fillStyle = hash(x) > .5 ? "#83ad5d" : "#6c9a52"; const h = 1 + hash(x * 1.9) * 4; bc.fillRect(x, y - h, 1, h); }
    } else { bc.fillStyle = "#e6d3a2"; bc.fillRect(x, y, 1, 2); }
  }
}
const oben = (x) => H - (Z.gelaende ? Z.gelaende[klemm(x | 0, 0, W - 1)] : 90);
/* Das Meer kommt nur so weit, wie es über das Gelände fliessen kann (hinter einem Damm bleibt es trocken) */
let paesse = null;
function rechnePaesse() {
  const g = Z.gelaende, n = g.length, l = new Array(n); let m = -1e9;
  for (let i = 0; i < n; i++) { m = Math.max(m, g[i]); l[i] = m; }
  paesse = new Array(n); m = -1e9;
  for (let i = n - 1; i >= 0; i--) { m = Math.max(m, g[i]); paesse[i] = Math.min(m, l[i]); }
}
const stauBei = (x) => { for (const s of Z.stau || []) if (x >= s[0] && x <= s[1]) return s[2]; return null; };
/* Wasseroberfläche bei x (in Bildzeilen), oder null, wenn dort kein Wasser steht */
function wasserOben(x) {
  const i = klemm(x | 0, 0, W - 1), s = stauBei(i), meer = !paesse || paesse[i] < flutGlatt;
  const h = Math.max(meer ? flutGlatt : -1e9, s ?? -1e9);
  return h > -1e8 ? H - h : null;
}

function meerHinten(t, F, we) {
  const L = H - flutGlatt;
  for (let y = HORIZONT; y < H; y += 3) {
    const p = (y - HORIZONT) / (H - HORIZONT);
    c.fillStyle = rgb(mf(mf(F[2], [48, 118, 138], .5), [22, 62, 88], p)); c.fillRect(0, y, VB, 3);
  }
  for (let i = 0; i < 46; i++) {
    const y = HORIZONT + 2 + hash(i) * Math.max(6, L - HORIZONT + 6), x = (hash(i + 30) * W + t * (3 + hash(i) * 5) - kamera * .5) % W;
    c.fillStyle = `rgba(230,245,240,${.1 + .16 * Math.abs(Math.sin(t + i))})`; c.fillRect(x < 0 ? x + W : x, y, 5 + hash(i + 4) * 14, 1);
  }
}
function meerVorne(t, we) {
  if (!Z.gelaende) return;
  const hub = 1 + we.wind * 3.2;
  for (let sx = 0; sx < VB; sx++) {
    const x = sx + Math.floor(kamera);
    const i = klemm(x, 0, W - 1), s = stauBei(i);
    let y;
    if (!paesse || paesse[i] < flutGlatt) y = Math.round(H - Math.max(flutGlatt, s ?? -1e9) + Math.sin(x / 17 + t * 1.3) * hub * .5 + Math.sin(x / 7.3 - t * 1.9) * hub * .3);
    else if (s !== null) y = Math.round(H - s + Math.sin(x / 9 + t * .8) * .4);     // stehendes Wasser ist ruhig
    else continue;
    const b = oben(x);
    if (b <= y) continue;
    c.fillStyle = "rgba(38,108,130,.62)"; c.fillRect(sx, y, 1, b - y + 4);
    c.fillStyle = "rgba(18,58,86,.30)"; c.fillRect(sx, y + 16, 1, Math.max(0, b - y - 12));
    c.fillStyle = b - y < 5 ? "rgba(245,250,245,.9)" : "rgba(205,232,228,.6)"; c.fillRect(sx, y, 1, b - y < 5 ? 2 : 1);
  }
}

/* ---------- Pflanzen und Fundsachen ---------- */
const wiege = (t, x, we, s = 1) => Math.sin(t * (1.1 + we.wind) + x * .05) * (.4 + we.wind * 2.4) * s;
function malNatur(n, t, we) {
  const x = n.x - kamera, y = oben(n.x) + 1, g = n.g, v = hash(n.v);
  if (x < -60 || x > VB + 60) return;
  if (n.art === "baum" && n.verkohlt) {   // vom Blitz getroffen
    const h = 10 + g * (44 + v * 26);
    strich(x, y, x + 1, y - h * .62, "#2b2522", 2 + Math.round(g * 3)); strich(x, y, x, y - h * .55, "#4a3c34", 1);
    strich(x + 1, y - h * .42, x + 9 * (v > .5 ? 1 : -1), y - h * .6, "#2b2522", 2); strich(x, y - h * .3, x - 7 * (v > .5 ? 1 : -1), y - h * .44, "#2b2522", 1);
    return;
  }
  if (n.art === "baum") {
    const h = 10 + g * (44 + v * 26), nadel = hash(n.v + 3) > .55, s = wiege(t, n.x, we, g);
    strich(x, y, x + s * .4, y - h * .7, "#5f4433", 1 + Math.round(g * 4));
    if (g > .3) strich(x - 1, y, x - 1 + s * .4, y - h * .6, "#7d5b42", 1);
    if (nadel) for (let i = 0; i < 5; i++) {
      const yy = y - h * (.28 + i * .19), b = g * (19 - i * 3.6);
      for (let j = 0; j < h * .24; j++) { const k = b * (1 - j / (h * .26)); R(x + s * (.3 + i * .17) - k, yy - j, k * 2, 1, j < 3 ? "#2c5547" : i % 2 ? "#3b6b53" : "#427559"); }
    } else {
      const kr = g * (14 + v * 8), k = x + s, ky = y - h * .86;
      for (const [f, d] of [["#3a6545", 3], ["#4f8050", 0], ["#73a05c", -4]]) {
        const m = d === -4 ? .55 : 1;
        ell(k - kr * .62, ky + 4 + d, kr * .68 * m, kr * .55 * m, f); ell(k + kr * .6, ky + 3 + d, kr * .7 * m, kr * .56 * m, f); ell(k, ky - kr * .35 + d, kr * .9 * m, kr * .7 * m, f);
      }
    }
  } else if (n.art === "busch") {
    const b = 3 + g * 11, s = wiege(t, n.x, we, .5);
    ell(x + s, y - b * .5, b, b * .62, "#3f6b45"); ell(x - 3 + s, y - b * .72, b * .62, b * .4, "#63924f");
    if (g > .5) for (let i = 0; i < n.vorrat * 3; i++) R(x + s + (hash(n.v + i) - .5) * b * 1.5, y - b * (.25 + hash(n.v + i * 7) * .7), 2, 2, "#c34a55");
  } else if (n.art === "blume") {
    const h = 3 + g * 9, s = wiege(t, n.x, we), f = ["#e2b84a", "#d7708f", "#ece7dc", "#8a7cc9", "#e08850"][n.v % 5];
    strich(x, y, x + s, y - h, "#5a8a48"); R(x + 1, y - h * .4, 2, 1, "#5a8a48");
    if (g > .4) { R(x + s - 2, y - h - 1, 5, 1, f); R(x + s, y - h - 3, 1, 5, f); R(x + s - 1, y - h - 2, 3, 3, f); R(x + s, y - h - 1, 1, 1, "#fff3c0"); }
  } else if (n.art === "schilf") {
    for (let i = 0; i < 2 + n.vorrat; i++) { const h = g * (12 + hash(n.v + i) * 13), s = wiege(t, n.x + i * 9, we, 1.4); strich(x + i * 3 - 5, y, x + i * 3 - 5 + s, y - h, i % 2 ? "#93a05a" : "#7d8b4c"); if (i % 2) R(x + i * 3 - 5 + s, y - h - 4, 2, 5, "#8a6138"); }
  } else if (n.art === "pilz") {
    const h = 2 + g * 5, f = n.v % 3 ? "#b4553f" : "#c99b4d"; R(x - 1, y - h, 3, h, "#e6dcc6"); ell(x + .5, y - h, 2 + g * 4, 1 + g * 3, f, -1, .1);
    if (g > .5) { R(x - 2, y - h - 2, 1, 1, "#f5ead8"); R(x + 2, y - h - 1, 1, 1, "#f5ead8"); }
  } else if (n.art === "stein") {
    const b = 5 + v * 7; ell(x, y - b * .35, b, b * .55, "#6f757b"); ell(x - 1, y - b * .5, b * .7, b * .34, "#949a9e"); if (v > .5) R(x - b * .5, y - 3, b * .6, 1, "#6c8a58");
  } else if (n.art === "feuer") {
    strich(x - 7, y - 1, x + 6, y - 3, "#5b3e2d", 2); strich(x + 7, y - 1, x - 6, y - 3, "#6f4b35", 2);
    const g2 = .5 + g * .5;
    for (const [f, m] of [["#d4552f", 1], ["#f09a3c", .7], ["#ffe08a", .4]]) for (let i = -5; i <= 5; i++) {
      const h = (15 - Math.abs(i) * 2.2) * m * g2 * (.75 + .35 * Math.sin(t * 11 + i * 1.7 + m * 4)); if (h > 0 && Math.abs(i) <= 6 * m) R(x + i, y - 3 - h, 1, h, f);
    }
    if (Math.random() < .12) partikel.push({ x: n.x, y: y - 14, vx: we.wind * 12, vy: -14, l: 2.4, a: 2.4, f: "160,160,165", g: 2 });
  } else if (n.art === "strandgut") {
    ell(x, y - 3, 8, 4, "#4c6a52"); R(x - 5, y - 7, 8, 5, "#8f6f4c"); R(x - 5, y - 7, 8, 1, "#b39266"); R(x + 4, y - 5, 4, 2, "#78a8a6"); if (Math.sin(t * 3 + n.x) > .9) R(x + 1, y - 10, 1, 3, "#fff");
  } else if (n.art === "kiste") {
    R(x - 7, y - 12, 14, 12, "#a87949"); R(x - 7, y - 12, 14, 2, "#cc9d66"); R(x - 7, y - 6, 14, 1, "#7d5733"); R(x - 1, y - 12, 2, 12, "#c34a55"); R(x - 4, y - 14, 8, 2, "#c34a55");
  } else if (n.art === "grab") {      // ein Stein mit einer Blume davor
    R(x - 5, y - 13, 10, 13, "#8e8e88"); R(x - 4, y - 15, 8, 2, "#8e8e88"); R(x - 5, y - 13, 10, 1, "#b0b0aa"); R(x + 4, y - 13, 1, 13, "#6c6c66");
    R(x - 2, y - 10, 4, 1, "#5d5d58"); R(x - 1, y - 12, 2, 5, "#5d5d58"); R(x + 7, y - 4, 1, 4, "#5f9a63"); R(x + 6, y - 6, 3, 2, "#e8d36a");
  } else if (n.art === "spur") {      // was es selbst erfunden und hinterlassen hat
    const f = /^#[0-9a-f]{6}$/i.test(n.farbe || "") ? n.farbe : "#c9b48a", d = ton(f, -.3), v = hash(n.v);
    if (n.form === "haufen") { ell(x, y - 3, 7, 4, d); ell(x - 1, y - 5, 5, 3, f); R(x - 2, y - 8, 3, 2, ton(f, .2)); }
    else if (n.form === "kreis") { for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; R(x + Math.cos(a) * 9, y - 1 - Math.abs(Math.sin(a)) * 2, 3, 2, i % 2 ? f : d); } }
    else if (n.form === "kerbe") { R(x - 1, y - 6, 2, 6, d); R(x - 3, y - 7, 6, 1, f); R(x + 3, y - 4, 1, 4, d); }
    else if (n.form === "linie") { for (let i = -10; i <= 10; i += 2) R(x + i, oben(n.x + i) - 1, 2, 1, i % 4 ? f : d); }
    else if (n.form === "punkt") { R(x - 1, y - 3, 3, 3, f); R(x, y - 4, 1, 1, ton(f, .3)); }
    else { R(x - 1, y - 14, 2, 14, d); R(x - 4, y - 14, 8, 2, f); R(x + (v > .5 ? 2 : -4), y - 10, 3, 3, f); }
  } else if (n.art === "zettel") {
    R(x - 4, y - 10, 8, 10, "#f2ead6"); R(x - 2, y - 8, 4, 1, "#8b8474"); R(x - 2, y - 6, 5, 1, "#8b8474"); R(x - 2, y - 4, 3, 1, "#8b8474"); R(x + 2, y - 10, 2, 2, "#cfc4a8");
  }
}

/* ---------- Werke des Wesens ---------- */
function malWerk(o) {
  const x0 = o.x - o.b / 2 - kamera, y0 = H - o.basis + 1;
  if (x0 > VB + 10 || x0 + o.b < -10) return;
  const n = Math.ceil(o.teile.length * o.fertig);
  o.teile.slice(0, n).forEach((p) => {
    const x = x0 + p.x, y = y0 - p.y, f = p.farbe;
    if (p.form === "kreis") {
      ell(x + p.b / 2, y - p.h / 2, p.b / 2, p.h / 2, ton(f, -.28)); ell(x + p.b / 2 - .6, y - p.h / 2 - .8, p.b / 2 - 1, p.h / 2 - 1, f);
      if (p.b > 8) ell(x + p.b * .38, y - p.h * .66, p.b * .18, p.h * .13, ton(f, .3));
    } else if (p.form === "dreieck") {
      for (let j = 0; j < p.h; j++) { const b = Math.max(1, p.b * (1 - j / p.h)); R(x + (p.b - b) / 2, y - j - 1, b, 1, j % 4 === 3 ? ton(f, -.14) : f); R(x + (p.b - b) / 2, y - j - 1, 1, 1, ton(f, .25)); R(x + (p.b + b) / 2 - 1, y - j - 1, 1, 1, ton(f, -.3)); }
    } else if (p.form === "linie") {
      strich(x, y, x + p.b, y - p.h, ton(f, -.25), 2); strich(x, y - 1, x + p.b, y - p.h - 1, f, 1);
    } else if (p.form === "bogen") {
      const d = Math.max(2, p.b * .16);
      for (let j = 0; j < p.h; j++) { const a = Math.sqrt(Math.max(0, 1 - (j / p.h) ** 2)), i = j < p.h - d ? Math.sqrt(Math.max(0, 1 - (j / (p.h - d)) ** 2)) : 0, ra = p.b / 2 * a, ri = (p.b / 2 - d) * i; R(x + p.b / 2 - ra, y - j - 1, ra - ri, 1, f); R(x + p.b / 2 + ri, y - j - 1, ra - ri, 1, ton(f, -.18)); }
    } else {
      R(x, y - p.h, p.b, p.h, f);
      if (p.b > 4 && p.h > 4) {
        for (let j = 4; j < p.h - 1; j += 5) R(x, y - j, p.b, 1, ton(f, -.12));
        for (let j = 4, r = 0; j < p.h + 3; j += 5, r++) for (let i = 4 + (r % 2) * 5; i < p.b - 1; i += 10) R(x + i, y - Math.min(j + 4, p.h), 1, Math.min(4, p.h - j), ton(f, -.12));
      }
      if (p.b > 2 && p.h > 1) { R(x, y - p.h, p.b, 1, ton(f, .25)); R(x + p.b - 1, y - p.h, 1, p.h, ton(f, -.3)); }
    }
  });
}

/* ---------- Das Wesen ---------- */
function malWesen(t) {
  const w = Z.wesen, k = w.koerper, G = { klein: .82, mittel: 1, gross: 1.28 }[k.groesse];
  const schlaf = w.zustand === "schlaf", a = w.aktion, geht = a && !a.da && Math.abs(a.x - wx) > 2 && !schlaf;
  const arbeit = a && a.da, d = w.blick, f = k.farbe, dun = ton(f, -.3), hell = ton(f, .18);
  let X = wx - kamera, Y = wy;
  if (Z.alter < 12) { // Ei
    const r = Math.sin(t * 9) * (Z.alter > 5 ? 2 : .5); ell(X + r, Y - 11, 9, 12, "#cfc6ae"); ell(X + r - 1, Y - 12, 7, 9, "#eee6d0");
    for (let i = 0; i < 5; i++) R(X + r - 5 + hash(i) * 10, Y - 18 + hash(i + 5) * 12, 2, 2, f);
    if (Z.alter > 8) strich(X + r - 6, Y - 12, X + r + 5, Y - 10, "#7b705c"); return;
  }
  const schritt = geht ? t * 9 : 0, atem = Math.sin(t * (schlaf ? 1.2 : 2.2)) * (schlaf ? 1 : .6);
  const huepf = geht ? Math.abs(Math.sin(schritt)) * 2 : a && a.art === "spielen" && a.da ? Math.abs(Math.sin(t * 6)) * 9 : w.gerufen && !schlaf ? Math.abs(Math.sin(t * 5)) * 3 : 0;
  const buck = arbeit && ["bauen", "umbauen", "aufstellen", "graben", "sammeln", "abreissen", "pflanzen", "aufschuetten", "experimentieren"].includes(a.art) ? Math.abs(Math.sin(t * 6)) * 2 : 0;
  const rx = { rund: 10, lang: 13.5, tropfen: 9, zottig: 11 }[k.koerper] * G, ry = { rund: 9.5, lang: 7.5, tropfen: 11, zottig: 10 }[k.koerper] * G;
  const bein = schlaf ? 0 : 5 * G, cy = Y - bein - ry + (schlaf ? 2 : 0) - huepf + buck, RY = ry * (schlaf ? .78 : 1) + atem * .5;
  ell(X, oben(wx) + 1, rx * .9, 1.6, "rgba(20,25,30,.25)");
  // Schwanz
  const wd = Math.sin(t * 3) * 2, sx = X - d * rx * .85;
  if (k.schwanz === "kurz") ell(sx - d * 2, cy + 1, 3 * G, 3 * G, hell);
  if (k.schwanz === "lang") { strich(sx, cy + 2, sx - d * 9 * G, cy - 4 + wd, dun, 3); strich(sx - d * 9 * G, cy - 4 + wd, sx - d * 12 * G, cy - 12 + wd, dun, 2); }
  if (k.schwanz === "buschig") { ell(sx - d * 6 * G, cy - 4 + wd * .5, 6 * G, 8 * G, dun); ell(sx - d * 6 * G, cy - 6 + wd * .5, 4 * G, 5 * G, f); ell(sx - d * 7 * G, cy - 10 + wd * .5, 2.5 * G, 3 * G, k.bauchfarbe); }
  if (k.schwanz === "flosse") for (let i = 0; i < 9 * G; i++) R(sx - d * i - (d > 0 ? 1 : 0), cy - i * .9 + wd * .3, 1.5, i * 1.6 + 2, i > 6 ? hell : dun);
  // Beine
  if (!schlaf) { const n = +k.beine; for (let i = 0; i < n; i++) { const p = n === 2 ? (i - .5) * .9 : (i / (n - 1) - .5) * 1.5, h = geht ? Math.max(0, Math.sin(schritt + i * Math.PI)) * 2.5 : 0; R(X + p * rx - 1.5, cy + ry * .6, 3, Y - cy - ry * .6 - h, dun); R(X + p * rx - 1.5 + (d > 0 ? 0 : -1), Y - 2 - h, 4, 2, dun); } }
  // Ohren und Kopfschmuck hinter dem Körper
  const kx = X + d * rx * .25, ky = cy - RY;
  for (const s of [-1, 1]) {
    const ox = kx + s * rx * .48, z = s * (schlaf ? 1 : 0);
    if (k.ohren === "spitz") for (let j = 0; j < 8 * G; j++) R(ox - (8 * G - j) * .32, ky + 4 - j, (8 * G - j) * .64, 1, j < 4 && s === d ? k.bauchfarbe : f);
    if (k.ohren === "rund") { ell(ox, ky + 1, 4 * G, 4 * G, dun); ell(ox, ky + 1, 2 * G, 2 * G, k.bauchfarbe); }
    if (k.ohren === "lang") { strich(ox, ky + 4, ox + s * 1.5 + z * 4, ky - 11 * G + (schlaf ? 8 : 0) + wd * .4, f, 4); strich(ox, ky + 2, ox + s * 1.2 + z * 3, ky - 8 * G + (schlaf ? 6 : 0) + wd * .4, k.bauchfarbe, 1); }
    if (k.ohren === "blatt") { ell(ox + s * 4, ky + 1, 5 * G, 2.6 * G, "#6c9a52"); R(ox, ky + 1, 7 * s, 1, "#4a7440"); }
    if (k.kopfschmuck === "hoerner") { strich(ox * .6 + kx * .4, ky + 2, ox * .6 + kx * .4 + s * 3, ky - 5 * G, "#e5d8bd", 2); R(ox * .6 + kx * .4 + s * 2, ky - 7 * G, 1, 3, "#bfae8e"); }
    if (k.kopfschmuck === "fuehler") { strich(kx + s * 2, ky + 1, kx + s * 6, ky - 8 * G + wd * .5, dun, 1); ell(kx + s * 6, ky - 8 * G + wd * .5, 1.8, 1.8, "#f0cf6a"); }
    if (k.kopfschmuck === "geweih") { strich(kx + s * 3, ky + 2, kx + s * 7, ky - 8 * G, "#8c6a48", 2); strich(kx + s * 5, ky - 4, kx + s * 10, ky - 6 * G, "#8c6a48", 1); strich(kx + s * 7, ky - 8 * G, kx + s * 5, ky - 12 * G, "#8c6a48", 1); }
  }
  // Körper
  if (k.koerper === "zottig") for (let i = 0; i < 22; i++) { const q = i / 22 * 6.283; strich(X + Math.cos(q) * rx * .85, cy + Math.sin(q) * RY * .85, X + Math.cos(q) * (rx + 2 + hash(i) * 2), cy + Math.sin(q) * (RY + 1 + hash(i + 3) * 2), i > 2 && i < 11 ? dun : f, 2); }
  ell(X, cy, rx, RY, dun); ell(X, cy - 1, rx - .6, RY - 1, f);
  if (k.koerper === "tropfen") for (let j = 0; j < 7 * G; j++) R(X - (7 * G - j) * .5, cy - RY - j + 3, 7 * G - j, 1, f);
  ell(X - d * rx * .15, cy - RY * .55, rx * .5, RY * .22, hell);
  ell(X + d * rx * .22, cy + RY * .42, rx * .58, RY * .46, k.bauchfarbe);
  if (k.muster === "streifen") for (let i = 0; i < 3; i++) R(X - d * rx * (.2 + i * .25), cy - RY * .75 + i * 2, 2, RY * .8, dun);
  if (k.muster === "flecken") for (let i = 0; i < 5; i++) ell(X - d * rx * (hash(i + 2) * .8 - .1), cy - RY * .6 + hash(i + 8) * RY * .9, 1.6, 1.4, dun);
  if (k.muster === "sterne") for (let i = 0; i < 5; i++) { const px = X - d * rx * (hash(i + 2) * .8 - .1), py = cy - RY * .6 + hash(i + 8) * RY * .9; R(px - 1, py, 3, 1, "#f6edc9"); R(px, py - 1, 1, 3, "#f6edc9"); }
  if (k.kopfschmuck === "pilz") { R(kx - 1, ky - 3, 3, 5, "#e6dcc6"); ell(kx, ky - 4, 6 * G, 4 * G, "#b4553f", -1, .1); R(kx - 3, ky - 6, 1, 1, "#fff"); R(kx + 2, ky - 5, 1, 1, "#fff"); }
  if (k.kopfschmuck === "bluete") { for (let i = 0; i < 5; i++) ell(kx + Math.cos(i * 1.257) * 3, ky - 1 + Math.sin(i * 1.257) * 3, 2, 2, "#e08aa4"); ell(kx, ky - 1, 1.6, 1.6, "#f3cf63"); }
  // Gesicht
  const blinzeln = schlaf || t % 4.3 < .13, gr = k.augen === "gross" ? 2.6 : 1.6, augen = k.augen === "drei" ? [-.02, .3, .62] : [.08, .6], ay = cy - RY * .18;
  augen.forEach((e, i) => { const ex = X + d * rx * e, ey = ay - (k.augen === "drei" && i === 1 ? 3 : 0);
    if (blinzeln) R(ex - 2, ey, 4, 1, "#2a2530"); else { if (k.augen === "gross") ell(ex, ey, 3.4, 3.4, "#f7f3e8"); ell(ex + d * (k.augen === "gross" ? .8 : 0), ey, gr, gr, "#2a2530"); R(ex - 1 + d, ey - 1, 1, 1, "#fff"); } });
  const mx = X + d * rx * .36, my = cy + RY * .16;
  if (w.laune > 62) { R(mx - 2, my, 1, 1, "#2a2530"); R(mx - 1, my + 1, 3, 1, "#2a2530"); R(mx + 2, my, 1, 1, "#2a2530"); } else if (w.laune < 35) { R(mx - 1, my, 3, 1, "#2a2530"); R(mx - 2, my + 1, 1, 1, "#2a2530"); R(mx + 2, my + 1, 1, 1, "#2a2530"); } else R(mx - 1, my, 3, 1, "#2a2530");
  // Kleine Zeichen statt Sprechblasen
  const zy = ky - 18 * G - Math.sin(t * 2) * 1.5;
  if (schlaf) for (let i = 0; i < 3; i++) { const p = (t * .4 + i / 3) % 1; c.globalAlpha = 1 - p; const zx = X + d * 8 + p * 12, z = zy + 12 - p * 18; R(zx, z, 4, 1, "#eef2f5"); R(zx + 2, z + 1, 1, 1, "#eef2f5"); R(zx + 1, z + 2, 1, 1, "#eef2f5"); R(zx, z + 3, 4, 1, "#eef2f5"); c.globalAlpha = 1; }
  else if (w.gerufen) { R(X - 1, zy - 5, 3, 7, "#f6cf62"); R(X - 1, zy + 4, 3, 3, "#f6cf62"); }
  else if (Z.gehirn.denkt || (!a && Math.sin(t * .5) > .6)) for (let i = 0; i < 3; i++) R(X - 6 + i * 5, zy + (Math.floor(t * 3) % 3 === i ? -2 : 0), 2, 2, "#eef2f5");
  if (buck && Math.random() < .2) partikel.push({ x: wx + d * rx, y: Y - 2, vx: (Math.random() - .5) * 30, vy: -22, l: .6, a: .6, f: "200,178,140", g: 1, fall: 70 });
}

/* In der Gesamtansicht wäre es zu klein: auf eigener Leinwand zeichnen und scharf vergrössern. */
const wesenBild = document.createElement("canvas"), wc = wesenBild.getContext("2d");
wesenBild.width = wesenBild.height = 120;
function malWesenGross(t) {
  if (Z.wesen.zustand === "tot") return;
  const f = ganz ? Math.max(1, 1.5 - (zoom - 1) * .5) : 1, haupt = c, X = Math.round(wx - kamera), Y = Math.round(wy);
  wc.setTransform(1, 0, 0, 1, 0, 0); wc.clearRect(0, 0, 120, 120); wc.setTransform(1, 0, 0, 1, 60 - X, 100 - Y);
  c = wc; malWesen(t); c = haupt;
  c.imageSmoothingEnabled = false;
  c.drawImage(wesenBild, X - 60 * f, Y - 100 * f, 120 * f, 120 * f);
}

/* ---------- Träume ---------- */
// Kleine Bilder aus 7x7 Punkten: 1, 2, 3 sind die Farben in TRAUMFARBE
const TRAUMBILD = {
  meer: ["#7fb3d6", ".......|.......|.11..11|1..11..|.......|.11..11|1..11.."],
  welle: ["#8cc4e0", "..111..|.1...1.|1..11.1|..1..1.|.1.....|1......|1111111"],
  fisch: ["#e8a46a#2a2530", ".......|..1111.|1111121|.111111|1.1111.|.......|......."],
  stern: ["#f3dc8a", "...1...|...1...|1111111|.11111.|..111..|.11.11.|.1...1."],
  mond: ["#efe6bf", "..111..|.11....|11.....|11.....|11.....|.11....|..111.."],
  sonne: ["#f3c45e", "1..1..1|.11111.|.11111.|1111111|.11111.|.11111.|1..1..1"],
  wolke: ["#dfe6ea", ".......|..11...|.1111..|111111.|1111111|.......|......."],
  regen: ["#dfe6ea#8cc4e0", "..11...|.1111..|1111111|.......|2.2.2..|.2.2.2.|2.2.2.."],
  blitz: ["#f6e27a", "...11..|..11...|.11....|11111..|...11..|..11...|.11...."],
  baum: ["#7fb37a#a07850", "..111..|.11111.|1111111|.11111.|...2...|...2...|...2..."],
  blume: ["#e08aa4#f3cf63#7fb37a", ".1.1...|..2....|.1.1...|..3....|..3.3..|..33...|..3...."],
  stein: ["#a4a4a0", ".......|.......|..111..|.11111.|1111111|1111111|......."],
  feuer: ["#f08a4a#f6d26a", "...1...|..11...|..121..|.1221..|.12221.|1122211|.11111."],
  muschel: ["#efc9b4", "...1...|..111..|.11111.|1.1.1.1|1.1.1.1|.11111.|..111.."],
  beere: ["#b04a6a#7fb37a", "....2..|...2...|.11.11.|1111111|1111111|.11.11.|......."],
  pilz: ["#c45a44#efe6d6", "..111..|.11111.|1121211|.......|..222..|..222..|..222.."],
  vogel: ["#dfe6ea", ".......|1.....1|.1...1.|..1.1..|...1...|.......|......."],
  haus: ["#c9805a#e6d6b4", "...1...|..111..|.11111.|1111111|.22222.|.22.22.|.22.22."],
  zettel: ["#eee6d2#9a9488", ".11111.|.12221.|.11111.|.12221.|.11111.|.12211.|.11111."],
  kiste: ["#a07850#d0a878", "1111111|1222221|1111111|1222221|1222221|1222221|1111111"],
  auge: ["#dfe6ea#5a8ab0", ".......|..111..|.1...1.|1..2..1|.1...1.|..111..|......."],
  herz: ["#e0708a", ".......|.11.11.|1111111|1111111|.11111.|..111..|...1..."],
  spirale: ["#d2c4f4", ".11111.|1.....1|1.111.1|1.1.1.1|1.1...1|1.11111|1......"],
  leiter: ["#c8a070", "1.....1|1111111|1.....1|1111111|1.....1|1111111|1.....1"],
};
function malTraumbild(name, x, y, u) {
  if (name.startsWith("werk:")) {   // ein Werk von heute, verkleinert
    const o = Z.werke.find((w) => w.id === +name.slice(5)); if (!o) return;
    const m = 7 * u / Math.max(o.b, o.h, 10);
    for (const p of o.teile) {
      const px = x + (p.x + (Math.max(o.b, o.h) - o.b) / 2) * m, py = y + 7 * u - p.y * m, b = Math.max(1, p.b * m), h = Math.max(1, p.h * m);
      if (p.form === "kreis") ell(px + b / 2, py - h / 2, b / 2, h / 2, p.farbe);
      else if (p.form === "dreieck") for (let j = 0; j < h; j++) { const bb = Math.max(1, b * (1 - j / h)); R(px + (b - bb) / 2, py - j - 1, bb, 1, p.farbe); }
      else if (p.form === "linie") strich(px, py, px + b, py - h, p.farbe, 1);
      else if (p.form === "bogen") { R(px, py - h, b, Math.max(1, h * .25), p.farbe); R(px, py - h, Math.max(1, b * .2), h, p.farbe); R(px + b - Math.max(1, b * .2), py - h, Math.max(1, b * .2), h, p.farbe); }
      else R(px, py - h, b, h, p.farbe);
    }
    return;
  }
  const t = TRAUMBILD[name]; if (!t) return;
  const farben = t[0].match(/#[0-9a-f]{6}/g);
  t[1].split("|").forEach((zeile, j) => { for (let i = 0; i < 7; i++) { const z = zeile[i]; if (z && z !== ".") R(x + i * u, y + j * u, u, u, farben[+z - 1] || farben[0]); } });
}
// Über dem schlafenden Wesen: eine Traumwolke, in der die Bilder der Nacht langsam wechseln
function malTraum(t) {
  const w = Z.wesen, tr = w && w.traum;
  if (!tr || w.zustand !== "schlaf" || !tr.bilder.length || Z.alter < 12) return;
  const f = ganz ? Math.max(1, 1.5 - (zoom - 1) * .5) : 1, u = f > 1.25 ? 2 : 1, d = w.blick, X = Math.round(wx - kamera), Y = Math.round(wy);
  const G = { klein: .82, mittel: 1, gross: 1.28 }[w.koerper.groesse];
  const bx = X - d * 22 * f, by = Y - (40 * G + 26) * f + Math.sin(t * .7) * 1.5 * f, r = 7 * u + 4;
  const ein = 1;
  c.globalAlpha = .9;
  for (let i = 0; i < 3; i++) { const p = (i + 1) / 4; ell(misch(X - d * 4 * f, bx, p), misch(Y - 26 * G * f, by + r, p), 1 + i * f * .7, 1 + i * f * .7, "rgba(235,240,248,.4)"); }
  for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2 + t * .15; ell(bx + Math.cos(a) * r * .95, by + Math.sin(a) * r * .72, r * .5, r * .42, "rgba(235,240,248,.24)"); }
  ell(bx, by, r * 1.05, r * .85, "rgba(24,30,60,.5)");
  const dauer = 4.5, n = tr.bilder.length, k = Math.floor(t / dauer) % n, p = (t / dauer) % 1;
  c.globalAlpha = ein * klemm(Math.min(p * 4, (1 - p) * 4), 0, 1) * .95;
  malTraumbild(tr.bilder[k], bx - 3.5 * u, by - 3.5 * u - p * 2 * f, u);
  c.globalAlpha = 1;
}

/* ---------- Seltenes am Himmel ---------- */
let schnuppen = [];
function himmelswunder(t, st, dt) {
  const b = Z.besonders || {}, nacht = 1 - licht(st);
  if (b.nordlicht && nacht > .3) {   // Vorhänge aus grünem und violettem Licht
    c.globalCompositeOperation = "lighter";
    for (let x = 0; x < VB; x += 4) {     // gröbere Streifen: sieht ähnlich aus, kostet ein Sechstel
      const wx_ = x + kamera * .05, a = (Math.sin(wx_ * .011 + t * .25) + Math.sin(wx_ * .027 - t * .4) * .6 + 1.2) / 3.2;
      const top = 30 - OBEN * .4 + Math.sin(wx_ * .006 + t * .1) * 18, len = 60 + a * 80;
      for (let y = 0; y < len; y += 6) { const f = Math.min(1, y / 12) * (1 - y / len) * a * nacht * .5; c.fillStyle = `rgba(${y < len * .3 ? "170,120,230" : "90,240,160"},${f})`; c.fillRect(x, top + y, 4, 6); }
    }
    c.globalCompositeOperation = "source-over";
  }
  if (b.sternschnuppen && nacht > .5 && Math.random() < dt * .8) schnuppen.push({ x: Math.random() * VB, y: Math.random() * 90 - OBEN, l: 1, s: .5 + Math.random() * .5 });
  for (const p of schnuppen) {
    p.l -= dt * 1.6; p.x += 160 * dt * p.s; p.y += 60 * dt * p.s;
    for (let i = 0; i < 14; i++) { c.fillStyle = `rgba(240,245,255,${Math.max(0, p.l) * (1 - i / 14) * .9})`; c.fillRect(p.x - i * 2.6 | 0, p.y - i | 0, i < 2 ? 2 : 1, 1); }
  }
  schnuppen = schnuppen.filter((p) => p.l > 0);
  if (b.regenbogen && nacht < .6) {    // Bogen über dem Meer, nach links offen
    const cx = 330 - kamera, cy = HORIZONT + 30, r0 = 150, farben = ["#d9534f", "#e8913a", "#e9cf4a", "#6fb35a", "#4f8fcf", "#7a5bb5"];
    c.globalAlpha = .28 * (1 - nacht);
    farben.forEach((f, i) => { const r = r0 - i * 3; for (let a = Math.PI; a <= Math.PI * 2; a += .012) R(cx + Math.cos(a) * r * 1.3, cy + Math.sin(a) * r, 2, 3, f); });
    c.globalAlpha = 1;
  }
  if (einschlag && t - einschlag.t < .45) {   // der Blitz selbst, kurz und gezackt
    let x = einschlag.x - kamera, y = -OBEN; const ziel = oben(einschlag.x) - 40;
    c.fillStyle = "#f4f6ff"; let k = 0;
    while (y < ziel && k++ < 400) { R(x, y, 2, 3, "#f4f6ff"); y += 3; x += (hash(einschlag.nr * 31 + k) - .5) * 5; }
  }
}

/* ---------- Wetter vorne, Licht ---------- */
function wetterVorne(t, we, dt) {
  if (we.art === "regen" || we.art === "sturm") {
    const n = (we.art === "sturm" ? 260 : 130) * VB * VH / 216000, s = we.wind * 9;
    c.fillStyle = "rgba(200,222,232,.42)";
    for (let i = 0; i < n; i++) { const p = (hash(i) + t * (1.5 + hash(i + 3) * .5)) % 1, x = (hash(i + 7) * (VB + 80) + p * s * 8) % (VB + 80) - 40; for (let j = 0; j < 4; j++) c.fillRect(x + j * s * .25 | 0, p * VH - OBEN + j * 2 | 0, 1, 2); }
    if (we.art === "sturm" && Math.random() < dt * .12) blitz = 1;
  }
  if (we.art === "nebel") for (let i = 0; i < 9; i++) { const x = ((hash(i) * (VB + 400) + t * (4 + hash(i) * 5)) % (VB + 400)) - 200; ell(x, 190 + hash(i + 5) * 90, 150, 22 + hash(i) * 16, "rgba(214,224,226,.13)"); }
  for (const p of partikel) { p.l -= dt; p.x += p.vx * dt; p.y += p.vy * dt; if (p.fall) p.vy += p.fall * dt; c.fillStyle = `rgba(${p.f},${klemm(p.l / p.a, 0, 1) * .6})`; c.fillRect(p.x - kamera | 0, p.y | 0, p.g, p.g); }
  partikel = partikel.filter((p) => p.l > 0).slice(-150);
}
function lichtquelle(x, y, r, a = 1) {
  const g = dc.createRadialGradient(x, y, 1, x, y, r); g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(.4, `rgba(0,0,0,${a * .55})`); g.addColorStop(1, "rgba(0,0,0,0)");
  dc.fillStyle = g; dc.fillRect(x - r, y - r, r * 2, r * 2);
}
function nachtlicht(t, st, we) {
  const a = (1 - licht(st)) * .56 + ({ regen: .12, sturm: .24 }[we.art] || 0);
  const Q = [];
  for (const n of Z.natur) if (n.art === "feuer") Q.push([n.x, oben(n.x) - 9, 92 * (.8 + n.g * .2) + Math.sin(t * 9) * 4, "255,150,60"]);
  for (const o of Z.werke) if (o.leuchtet && o.fertig >= 1) Q.push([o.x, H - o.basis - o.h * .6, 50 + o.b * .7, "255,205,120"]);
  if (Z.wesen.leuchtet) Q.push([wx, wy - 12, 52, "130,240,190"]);
  for (const g of Z.andere || []) if (g.leuchtet && POS[g.wid]) Q.push([POS[g.wid].x, POS[g.wid].y - 12, 52, "130,240,190"]);
  if (a > .02) {
    dc.globalCompositeOperation = "source-over"; dc.clearRect(0, 0, VB, VH); dc.fillStyle = `rgba(13,20,48,${a})`; dc.fillRect(0, 0, VB, VH);
    dc.globalCompositeOperation = "destination-out";
    for (const q of Q) lichtquelle(q[0] - kamera, q[1] + OBEN, q[2], .95);
    if (Z.alter >= 0 && Z.wesen.zustand !== "tot") lichtquelle(wx - kamera, wy - 12 + OBEN, 34, .35);
    for (const g of Z.andere || []) if (POS[g.wid]) lichtquelle(POS[g.wid].x - kamera, POS[g.wid].y - 12 + OBEN, 34, .35);
    c.drawImage(dunkel, 0, -OBEN);
  }
  c.globalCompositeOperation = "lighter";
  for (const q of Q) { const x = q[0] - kamera, g = c.createRadialGradient(x, q[1], 1, x, q[1], q[2] * .8); g.addColorStop(0, `rgba(${q[3]},${.08 + a * .2})`); g.addColorStop(1, `rgba(${q[3]},0)`); c.fillStyle = g; c.fillRect(x - q[2], q[1] - q[2], q[2] * 2, q[2] * 2); }
  if (!(1 - licht(st) < .75) && ["klar", "wind"].includes(we.art)) for (let i = 0; i < 12; i++) { // Glühwürmchen
    const x = 560 + hash(i) * 480 + Math.sin(t * .4 + i * 2) * 18 - kamera, y = oben(x + kamera) - 12 - hash(i + 4) * 34 + Math.sin(t * .7 + i) * 6, l = Math.max(0, Math.sin(t * 1.3 + i * 1.9)); if (l > .2) { c.fillStyle = `rgba(215,240,120,${l * .8})`; c.fillRect(x | 0, y | 0, 2, 2); } }
  c.globalCompositeOperation = "source-over";
  if (blitz > 0) { c.fillStyle = `rgba(235,242,255,${blitz * .5})`; c.fillRect(0, -OBEN, VB, VH); blitz -= .06; }
}

/* ---------- Ablauf ---------- */
let letzte = 0, empfangen = 0;
/* Weitere Wesen: eigene, geglättete Positionen */
const POS = {};
function bewege(w, p, dt) {
  const a = w.aktion;
  let x = p.x, y = p.y;
  if (a && !a.da && w.zustand !== "schlaf") x += klemm(a.x - x, -26 * dt, 26 * dt);
  x += (w.x - x) * Math.min(1, dt * (Math.abs(w.x - x) > 80 ? 30 : 1.2));
  // Boden, Wasseroberfläche, beim Tauchen der Meeresgrund, beim Klettern oben auf Baum oder Werk
  const taucht = a && a.da && a.art === "tauchen", hoch = w.hoehe || 0;
  const wo = wasserOben(x);
  const ziel = hoch > 0 ? oben(x) + 1 - hoch : taucht ? oben(x) + 1 : Math.min(oben(x) + 1, wo === null ? 1e9 : wo + 8);
  y += (ziel - y) * Math.min(1, dt * (taucht || hoch ? 2.5 : 14));
  if (taucht && Math.random() < .25) partikel.push({ x: x + (Math.random() - .5) * 8, y: y - 14, vx: (Math.random() - .5) * 6, vy: -30, l: 1.2, a: 1.2, f: "210,235,245", g: 2 });
  return { x, y };
}
/* Ein anderes Wesen zeichnen: kurz an die Stelle des Hauptwesens setzen */
function alsWesen(g, fn) {
  const p = POS[g.wid]; if (!p) return;
  const w0 = Z.wesen, x0 = wx, y0 = wy, a0 = Z.alter;
  Z.wesen = g; wx = p.x; wy = p.y; Z.alter = 999;
  try { fn(); } finally { Z.wesen = w0; wx = x0; wy = y0; Z.alter = a0; }
}
/* Sprechblasen über den Wesen, als Text im Fenster (scharf, auch klein) */
const blasen = {};
let rahmen = null;      // einmal pro Bild messen statt für jede Blase
function sprechblasen() {
  const da = new Set();
  rahmen = leinwand.getBoundingClientRect();
  const alle = Z.geboren && Z.wesen ? [[Z.wesen, wx, wy], ...(Z.andere || []).filter((g) => POS[g.wid]).map((g) => [g, POS[g.wid].x, POS[g.wid].y])] : [];
  for (const [g, x, y] of alle) {
    if (!g.sagt || g.zustand === "tot") continue;
    const id = g.wid || "w1"; da.add(id);
    let b = blasen[id];
    if (!b) { b = blasen[id] = document.createElement("div"); b.className = "blase"; document.body.append(b); }
    if (b.textContent !== g.sagt) b.textContent = g.sagt;
    const s = bildschirmPunkt(x, y - 46);
    b.style.left = Math.round(s.x) + "px"; b.style.top = Math.round(s.y) + "px";
    b.hidden = s.x < -40 || s.x > innerWidth + 40;
  }
  for (const id of Object.keys(blasen)) if (!da.has(id)) { blasen[id].remove(); delete blasen[id]; }
}
// Strom sparen: Pixelbilder brauchen keine 60 Bilder pro Sekunde. 20 reichen, ohne Fokus 12.
// Ist das Fenster versteckt, wird gar nicht gezeichnet (die Insel lebt im Server weiter).
let naechstesBild = 0, versteckt = false, zeichnet = false;
function inselSichtbar(sichtbar) {
  versteckt = !sichtbar;
  if (sichtbar && !zeichnet) { zeichnet = true; letzte = performance.now() / 1000; requestAnimationFrame(szene); }
  if (sichtbar && typeof weiterFragen === "function") weiterFragen();
}
window.inselSichtbar = inselSichtbar;
document.addEventListener("visibilitychange", () => inselSichtbar(!document.hidden));
function szene(ms) {
  if (versteckt) { zeichnet = false; return; }
  const fps = document.hasFocus() ? 20 : 12;
  // Nicht bei jedem Bildschirmbild aufwachen (60 bis 120 Mal pro Sekunde), sondern erst kurz vor dem nächsten Bild
  if (ms < naechstesBild) { setTimeout(() => requestAnimationFrame(szene), Math.max(0, naechstesBild - ms - 2)); return; }
  naechstesBild = ms + 1000 / fps - 4;
  const t = ms / 1000, dt = Math.min(.1, t - letzte); letzte = t;
  const st = Z.geboren ? (Z.stunde + (performance.now() - empfangen) / 3.6e6 * (86400 / Z.taglaenge)) % 24 : 19.6;
  const we = Z.wetter || { art: "klar", wind: .2, naesse: 0 };
  flutGlatt += ((Z.flut || 92) - flutGlatt) * Math.min(1, dt * 2);
  if (Z.geboren && Z.wesen) {
    const p = bewege(Z.wesen, { x: wx, y: wy }, dt); wx = p.x; wy = p.y;
    for (const g of Z.andere || []) POS[g.wid] = bewege(g, POS[g.wid] || { x: g.x, y: wy }, dt);
    if (!ganz && kameraZiel !== null) { kamera += (kameraZiel - kamera) * Math.min(1, dt * 5); if (Math.abs(kameraZiel - kamera) < 1) kameraZiel = null; }
  }
  kamera = klemm(kamera, 0, Math.max(0, W - VB));
  const echt = kamera; kamera = Math.round(kamera);
  const grau = { regen: .65, sturm: .85, wolkig: .4, nebel: .6, wind: .15 }[we.art] || 0, F = himmelfarben(st, grau);
  c.setTransform(1, 0, 0, 1, 0, OBEN);
  himmel(t, st, we, F); himmelswunder(t, st, dt); wolken(t, we, F); ferne(F); meerHinten(t, F, we);
  if (Z.gelaende) {
    for (const n of Z.natur) if (n.art === "baum" || n.art === "schilf") malNatur(n, t, we);
    for (const o of Z.werke) malWerk(o);
    c.drawImage(bodenBild, -kamera, 0);
    for (const n of Z.natur) if (n.art !== "baum" && n.art !== "schilf") malNatur(n, t, we);
    for (const g of Z.andere || []) alsWesen(g, () => { malWesenGross(t); malTraum(t); });
    malWesenGross(t);
    malTraum(t);
    meerVorne(t, we);
  }
  if (Z.geboren) { wetterVorne(t, we, dt); nachtlicht(t, st, we); }
  kamera = echt;
  aus.imageSmoothingEnabled = false;
  const lw = leinwand.clientWidth, links = Math.max(0, (lw - VB * massstab) / 2) * leinwand.width / lw;
  const dw = VB * massstab * leinwand.width / lw, dh = leinwand.height;
  zoom += (zoomZiel - zoom) * Math.min(1, dt * 8); if (Math.abs(zoomZiel - zoom) < .003) zoom = zoomZiel;
  if (zoom > 1.003) {
    if (folgt && Z.wesen) { const k = Math.min(1, dt * 4); zmx += (wx - echt - zmx) * k; zmy += (wy + OBEN - 16 - zmy) * k; }
    const sw = VB / zoom, sh = VH / zoom;
    zmx = klemm(zmx, sw / 2, VB - sw / 2); zmy = klemm(zmy, sh / 2, VH - sh / 2);
    aus.drawImage(bild, zmx - sw / 2, zmy - sh / 2, sw, sh, links, 0, dw, dh);
  } else aus.drawImage(bild, 0, 0, VB, VH, links, 0, dw, dh);
  sprechblasen();
  requestAnimationFrame(szene);
}
function uebernimm(d) {
  const neu = !Z.geboren && d.geboren, gv = Z.gv;
  Object.assign(Z, d); empfangen = performance.now();
  const bz = d.besonders && d.besonders.blitz;
  if (bz && blitzNr !== null && bz.nr !== blitzNr) { blitz = 1.4; einschlag = { x: bz.x, nr: bz.nr, t: performance.now() / 1000 }; }
  if (d.besonders) blitzNr = bz ? bz.nr : (blitzNr ?? -1);
  if (neu) { wx = d.wesen.x; if (!ganz) kamera = wx - VB / 2; flutGlatt = d.flut; }
  if (d.gelaende && d.gv !== gv) { malBoden(); rechnePaesse(); }
}
/* Zoomen um einen Punkt (Bildschirmkoordinaten), oder auf das Wesen, wenn keiner angegeben ist */
function zoome(neu, px, py) {
  neu = klemm(neu, 1, ZOOM_MAX);
  if (zoom <= 1.003) { zmx = VB / 2; zmy = VH / 2; }
  if (px === undefined) {
    if (neu > 1 && !folgt) { folgt = true; zmx = wx - Math.round(kamera); zmy = wy + OBEN - 16; }
    zoomZiel = neu; if (neu === 1) folgt = false; return;
  }
  const r = leinwand.getBoundingClientRect(), dw = VB * massstab, links = Math.max(0, (r.width - dw) / 2);
  const u = klemm((px - r.left - links) / dw, 0, 1), v = klemm((py - r.top) / r.height, 0, 1);
  const bx = zmx + (u - .5) * VB / zoom, by = zmy + (v - .5) * VH / zoom;
  zoom = zoomZiel = neu;
  zmx = bx - (u - .5) * VB / neu; zmy = by - (v - .5) * VH / neu;
  if (neu === 1) folgt = false;
}
/* Bildschirmpunkt -> Punkt in der Szene (x wie die Welt, y von oben, Boden bei H - Höhe) */
function weltPunkt(px, py) {
  const r = leinwand.getBoundingClientRect(), dw = VB * massstab, links = Math.max(0, (r.width - dw) / 2);
  const u = (px - r.left - links) / dw, v = (py - r.top) / r.height;
  let bx = u * VB, by = v * VH;
  if (zoom > 1.003) { bx = zmx + (u - .5) * VB / zoom; by = zmy + (v - .5) * VH / zoom; }
  return { x: bx + Math.round(kamera), y: by - OBEN };
}
/* Punkt in der Szene -> Bildschirmpunkt (für Sprechblasen) */
function bildschirmPunkt(x, y, r = rahmen || leinwand.getBoundingClientRect()) {
  const dw = VB * massstab, links = Math.max(0, (r.width - dw) / 2);
  let u = (x - Math.round(kamera)) / VB, v = (y + OBEN) / VH;
  if (zoom > 1.003) { u = (x - Math.round(kamera) - zmx) / (VB / zoom) + .5; v = (y + OBEN - zmy) / (VH / zoom) + .5; }
  return { x: r.left + links + u * dw, y: r.top + v * r.height };
}
/* Welches Wesen steht hier? */
function wesenBei(p) {
  const alle = Z.geboren && Z.wesen ? [[Z.wesen, wx, wy], ...(Z.andere || []).filter((g) => POS[g.wid]).map((g) => [g, POS[g.wid].x, POS[g.wid].y])] : [];
  let best = null, bd = 99;
  for (const [g, x, y] of alle) {
    if (g.zustand === "tot") continue;
    const d = Math.abs(p.x - x);
    if (d < 12 && p.y > y - 34 && p.y < y + 4 && d < bd) { best = g; bd = d; }
  }
  return best;
}
/* Welches Werk liegt unter diesem Punkt? Das kleinste, das ihn enthält (gestapelte zuerst) */
function werkBei(p) {
  let best = null;
  for (const o of Z.werke || []) {
    const unten = H - o.basis + 1, rand = 3;
    if (p.x >= o.x - o.b / 2 - rand && p.x <= o.x + o.b / 2 + rand && p.y <= unten + rand && p.y >= unten - o.h - rand) {
      if (!best || o.b * o.h < best.b * best.h) best = o;
    }
  }
  return best;
}
function schiebe(dx, dy) {   // Bildschirmpixel
  if (zoomZiel <= 1) return false;
  folgt = false; zmx -= dx / (massstab * zoom); zmy -= dy / (massstab * zoom); return true;
}
addEventListener("resize", groesse);
groesse();
zeichnet = true;
requestAnimationFrame(szene);
