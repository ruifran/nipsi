"use strict";
// Im kleinen Fenster der Mac-App zeigt sich die Bedienung erst, wenn die Maus darüber ist.
if (navigator.userAgent.includes("InselFenster")) document.body.classList.add("fenster");
const $ = (i) => document.getElementById(i);
const el = (tag, klasse, text) => { const e = document.createElement(tag); if (klasse) e.className = klasse; if (text != null) e.textContent = text; return e; };
async function hole(pfad, daten) {
  const r = await fetch(pfad, daten && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(daten) });
  if (r.status === 401) location.reload();
  return r.json();
}
let meldeUhr;
function melde(t) { $("meldung").textContent = t; $("meldung").hidden = false; clearTimeout(meldeUhr); meldeUhr = setTimeout(() => ($("meldung").hidden = true), 4200); }

/* ---------- Laufender Zustand ---------- */
const TUN = { sterben: _t("nimmt Abschied"), bleiben: _t("bleibt doch"), schwimmen: _t("schwimmt"), tauchen: _t("taucht"), klettern: _t("klettert"), ablegen: _t("legt etwas hin"), gehen: _t("ist unterwegs"), sammeln: _t("sammelt"), essen: _t("isst"), schlafen: _t("legt sich hin"), ruhen: _t("tut nichts"), betrachten: _t("schaut sich etwas an"),
  spielen: _t("spielt"), bauen: _t("baut"), umbauen: _t("baut um"), abreissen: _t("macht etwas kaputt"), aufstellen: _t("stellt etwas auf"), graben: _t("gräbt"), aufschuetten: _t("schüttet Erde auf"),
  pflanzen: _t("pflanzt"), feuer: _t("macht Feuer"), experimentieren: _t("probiert etwas aus"), untersuchen: _t("untersucht einen Fund"), benennen: _t("denkt sich einen Namen aus"),
  zettel: _t("schreibt einen Zettel"), verwandeln: _t("verändert sich"), reden: _t("redet"), helfen: _t("hilft"), geben: _t("schenkt etwas"),
  nehmen: _t("nimmt etwas weg"), bitten: _t("bittet um etwas"), zeigen: _t("zeigt etwas"), kuscheln: _t("ist jemandem nahe"), aergern: _t("ärgert jemanden") };
const tutText = (w) => w.zustand === "tot" ? _t("ist gestorben") : w.zustand === "schlaf" ? (w.traum ? _t("träumt") : _t("schläft")) : w.aktion ? (TUN[w.aktion.art] || _t("tut etwas Eigenes")) : _t("schaut umher");
const WETTER = { klar: _t("klar"), wolkig: _t("bewölkt"), regen: _t("Regen"), sturm: _t("Sturm"), nebel: _t("Nebel"), wind: _t("windig") };
let verbunden = true;
let fragt = false, ruhig = 0;
async function frage() {
  if (fragt) return;
  fragt = true;
  try {
    const d = await hole(`/api/zustand?v=${Z.v}&gv=${Z.gv}`);
    ruhig = d.v === Z.v && d.gv === Z.gv && !(d.wesen && d.wesen.aktion) ? ruhig + 1 : 0;
    if (!verbunden) { verbunden = true; melde(_t("Wieder verbunden")); }
    uebernimm(d);
    $("geburt").hidden = d.geboren; $("kopf").hidden = $("leiste").hidden = $("lupe").hidden = !d.geboren;
    if (d.geboren) {
      const w = d.wesen, n = w.name || _t("Noch ohne Namen");
      $("name").textContent = n;
      const st = Math.floor(d.stunde), mi = Math.floor(d.stunde * 60 % 60);
      $("zeit").textContent = `${_t("Tag")} ${d.tag}, ${String(st).padStart(2, "0")}:${String(mi).padStart(2, "0")}, ${_EN ? _w(d.wetter.art) : WETTER[d.wetter.art]}${d.besonders && d.besonders.trocken ? _t(", Trockenzeit") : ""}. ${d.flut_text}.`;
      $("tun").textContent = w.zustand === "tot" ? _t("ist gestorben. Auf der Insel ist es still.") : d.alter < 12 ? _t("Im Ei bewegt sich etwas") : w.zustand === "schlaf" ? (w.traum ? _t("träumt") : _t("schläft")) : w.aktion ? (TUN[w.aktion.art] || _t("tut etwas Eigenes")) : d.gehirn.denkt ? _t("überlegt") : _t("schaut umher");
      $("neu").hidden = !d.ungelesen; $("neu").textContent = d.ungelesen;
      $("folgen").hidden = !$("senden").hidden || (zoomZiel > 1 ? folgt || w.zustand === "tot" : ganz || (wx > kamera && wx < kamera + VB));
      $("folgen").textContent = zoomZiel > 1 ? _t("Folgen") : _t("Zum Wesen");
    } else if (!$("zuege").children.length) zuege();
  } catch (e) { if (verbunden) { verbunden = false; melde(_t("Keine Verbindung zur Insel")); } }
  fragt = false;
  // Versteckt: nicht mehr fragen, beim Zeigen geht es sofort weiter (weiterFragen)
  // Tut sich auf der Insel länger nichts, fragt die Ansicht seltener (die Bewegung rechnet sie selbst weiter)
  fragUhr = versteckt ? null : setTimeout(frage, (document.hasFocus() ? 700 : 1500) * (ruhig > 3 ? 2 : 1));
}
let fragUhr = null;
function weiterFragen() { if (fragUhr) clearTimeout(fragUhr); fragUhr = null; frage(); }

/* ---------- Umherschauen ---------- */
let zug = null;
leinwand.addEventListener("pointerdown", (e) => { zug = { x: e.clientX, y: e.clientY, k: kamera, x0: e.clientX, y0: e.clientY, t: performance.now() }; leinwand.setPointerCapture(e.pointerId); });
leinwand.addEventListener("pointermove", (e) => {
  if (!zug) return;
  if (zoomZiel > 1) { schiebe(e.clientX - zug.x, e.clientY - zug.y); zug.x = e.clientX; zug.y = e.clientY; return; }
  if (!ganz && Math.abs(e.clientX - zug.x) > 5) { kameraZiel = null; kamera = zug.k - (e.clientX - zug.x) / massstab; }
});
leinwand.addEventListener("pointerup", (e) => {
  const z = zug; zug = null;
  if (z && Math.hypot(e.clientX - z.x0, e.clientY - z.y0) < 6 && performance.now() - z.t < 500) klick(e.clientX, e.clientY);
});
leinwand.addEventListener("pointercancel", () => (zug = null));

/* ---------- Werke anklicken: was ist das? ---------- */
const karte = el("div"); karte.id = "karte"; karte.hidden = true; document.body.append(karte);
let karteFuer = null;
function wesenKarte(g, px, py) {
  karteFuer = "w:" + (g.wid || "w1");
  karte.replaceChildren();
  const zu = el("button", "", "×"); zu.setAttribute("aria-label", _t("Schliessen")); zu.onclick = () => { karte.hidden = true; karteFuer = null; };
  karte.append(zu, el("h3", "", g.name || _t("Noch ohne Namen")), el("p", "", gross(tutText(g)) + (g.gefuehl && g.zustand === "wach" ? _t(", wirkt ") + g.gefuehl : "") + "."));
  if (g.gedanke) karte.append(el("p", "leise", _t("Denkt: «") + g.gedanke + "»"));
  if (g.sagt) karte.append(el("p", "leise", _t("Sagt: «") + g.sagt + "»"));
  balken(karte, _t("Laune"), g.laune); balken(karte, _t("Satt"), g.satt); balken(karte, _t("Energie"), g.energie);
  const b = el("button", "", _t("Innenleben")); b.onclick = () => { karte.hidden = true; karteFuer = null; wer = g.wid || ""; oeffne("innen"); };
  const t = el("button", "", _t("Tagebuch")); t.onclick = () => { karte.hidden = true; karteFuer = null; wer = g.wid || ""; oeffne("tagebuch"); };
  const r = el("div", "reihe"); r.append(b, t); karte.append(r);
  karte.hidden = false;
  const k = karte.getBoundingClientRect();
  karte.style.left = Math.max(8, Math.min(innerWidth - k.width - 8, px - k.width / 2)) + "px";
  karte.style.top = Math.max(8, Math.min(innerHeight - k.height - 90, py - k.height - 16)) + "px";
}
async function klick(px, py) {
  const wg = wesenBei(weltPunkt(px, py));
  if (wg) { if (karteFuer === "w:" + (wg.wid || "w1") && !karte.hidden) { karte.hidden = true; karteFuer = null; } else wesenKarte(wg, px, py); return; }
  const o = werkBei(weltPunkt(px, py));
  if (!o) { karte.hidden = true; karteFuer = null; return; }
  if (karteFuer === o.id && !karte.hidden) { karte.hidden = true; karteFuer = null; return; }
  karteFuer = o.id;
  let s;
  try { s = await hole("/api/werk?id=" + o.id); } catch (x) { return; }
  if (karteFuer !== o.id || !s || s.fehler) return;
  karte.replaceChildren();
  const zu = el("button", "", "×"); zu.setAttribute("aria-label", _t("Schliessen")); zu.onclick = () => { karte.hidden = true; karteFuer = null; };
  karte.append(zu, el("h3", "", s.name));
  if (s.text) karte.append(el("p", "", s.text));
  if (s.gedanke) karte.append(el("p", "leise", _t("Gedacht dabei: «") + s.gedanke + "»"));
  const fakten = [];
  fakten.push((s.fertig < 1 ? _t("Noch im Bau (") + Math.round(s.fertig * 100) + " %)" : !s.stoffe.length && s.eingebaut.length ? _t("Aufgestellt") : _t("Gebaut")) +
              (s.von ? _t(" von ") + s.von : "") + (s.tag ? _t(" an Tag ") + s.tag : "") + (s.umgebaut ? _t(", umgebaut an Tag ") + s.umgebaut : ""));
  fakten.push(_t("Steht ") + (s.auf ? _t("auf «") + s.auf + "»" : _t("auf dem Boden")) + " (" + s.ort + "), " + s.breite + _t(" breit, ") + s.hoehe + _t(" hoch") +
              (s.ueber_boden > s.hoehe + 2 ? _t(", oben ") + s.ueber_boden + _t(" über dem Boden") : ""));
  if (s.traegt.length) fakten.push(_t("Darauf: ") + s.traegt.map((n) => "«" + n + "»").join(", "));
  if (s.stoffe.length) fakten.push(_t("Material: ") + s.stoffe.join(", "));
  if (s.eingebaut.length) fakten.push(_t("Eingebaut: ") + s.eingebaut.map((n) => "«" + n + "»").join(", "));
  if (s.leuchtet) fakten.push(_t("Es leuchtet in der Nacht."));
  if (s.wackelig) fakten.push(_t("Es wirkt wackelig."));
  const ul = el("ul"); fakten.forEach((f) => ul.append(el("li", "", f))); karte.append(ul);
  if (s.erwaehnt.length) {
    karte.append(el("p", "leise", _t("Im Tagebuch:")));
    s.erwaehnt.forEach((e) => karte.append(el("p", "zitat", _t("Tag") + " " + e.tag + ": " + e.text)));
  }
  karte.hidden = false;
  const r = karte.getBoundingClientRect();
  karte.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, px - r.width / 2)) + "px";
  karte.style.top = Math.max(8, Math.min(innerHeight - r.height - 90, py - r.height - 16)) + "px";
}
addEventListener("keydown", (e) => { if (e.key === "Escape") { karte.hidden = true; karteFuer = null; } });
/* Lupe: Zwei Finger auseinander (oder ctrl + Mausrad), Doppelklick, + und - */
let geste = 0;
leinwand.addEventListener("gesturestart", (e) => { geste = 1; e.preventDefault(); });
leinwand.addEventListener("gesturechange", (e) => { zoome(zoomZiel * e.scale / geste, e.clientX, e.clientY); geste = e.scale; e.preventDefault(); });
leinwand.addEventListener("gestureend", (e) => { geste = 0; e.preventDefault(); });
leinwand.addEventListener("dblclick", (e) => { zoomZiel > 1 ? zoome(1) : zoome(3, e.clientX, e.clientY); });
leinwand.addEventListener("wheel", (e) => {
  if (e.ctrlKey) { e.preventDefault(); if (!geste) zoome(zoomZiel * Math.exp(-e.deltaY * .01), e.clientX, e.clientY); return; }
  if (schiebe(-e.deltaX, -e.deltaY)) { e.preventDefault(); return; }
  if (ganz) return; kameraZiel = null; kamera += (Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY) / massstab; e.preventDefault(); }, { passive: false });
$("zrein").onclick = () => zoome(Math.max(2, zoomZiel * 1.6));
$("zraus").onclick = () => zoome(zoomZiel / 1.6 < 1.3 ? 1 : zoomZiel / 1.6);
addEventListener("keydown", (e) => {
  if ((e.target.closest && e.target.closest("input, textarea, select")) || e.metaKey) return;
  if (e.key === "+" || e.key === "=") $("zrein").click();
  else if (e.key === "-") $("zraus").click();
  else if (e.key === "0") zoome(1);
});
$("folgen").onclick = () => { if (zoomZiel > 1) { folgt = true; $("folgen").hidden = true; return; } kameraZiel = klemm(wx - VB / 2, 0, W - VB); $("folgen").hidden = true; };

/* ---------- Kontakt ---------- */
const SENDEN = { ruf: [_t("Ein kurzer Ruf vom Himmel"), _t("He, schau mal hoch!")], zettel: [_t("Ein Zettel, den es irgendwann findet"), _t("Was baust du da eigentlich?")], geschenk: [_t("Was soll vom Himmel fallen?"), _t("eine rote Laterne")] };
let art = null;
for (const b of document.querySelectorAll("[data-senden]")) b.onclick = () => {
  art = b.dataset.senden; $("sendetitel").textContent = SENDEN[art][0]; $("sendetext").placeholder = SENDEN[art][1]; $("sendetext").value = "";
  $("senden").hidden = false; $("folgen").hidden = true; $("sendetext").focus();
};
$("abbruch").onclick = () => ($("senden").hidden = true);
$("senden").onsubmit = async (e) => {
  e.preventDefault(); const text = $("sendetext").value.trim(); if (!text) return;
  const mitte = kamera + VB / 2 + (Math.random() - .5) * 60;
  const a = await hole("/api/" + art, { text, x: ganz ? undefined : mitte });
  $("senden").hidden = true;
  melde(a.fehler || a.hinweis || { ruf: _t("Gerufen"), zettel: _t("Der Zettel liegt auf der Insel"), geschenk: _t("Es ist gelandet") }[art]);
};

/* ---------- Blätter ---------- */
let offen = null;
for (const b of document.querySelectorAll("[data-blatt]")) b.onclick = () => oeffne(offen === b.dataset.blatt ? null : b.dataset.blatt);
$("zu").onclick = () => oeffne(null);
addEventListener("keydown", (e) => { if (e.key === "Escape") { oeffne(null); $("senden").hidden = true; } });
let innenTeil = "jetzt";   // welcher Reiter im Innenleben offen ist
let wer = "";       // welches Wesen Tagebuch und Innenleben zeigen ("" = das Hauptwesen)
async function oeffne(n) {
  offen = n; $("blatt").hidden = !n;
  for (const b of document.querySelectorAll("[data-blatt]")) b.classList.toggle("an", b.dataset.blatt === n);
  if (!n) return;
  const k = $("inhalt"); k.replaceChildren(); k.scrollTop = 0;
  if (n === "einst") return einstellungen(k);
  const d = await hole("/api/buch?wer=" + encodeURIComponent(wer)); if (offen !== n) return;
  if (n !== "post" && d.wesen_liste && d.wesen_liste.length > 1) {   // mehrere Wesen: auswählen
    const r = el("div", "wer");
    for (const x of d.wesen_liste) { const b = el("button", x.wid === d.wid ? "an" : "", x.name); b.onclick = () => { wer = x.wid; oeffne(n); }; r.append(b); }
    k.append(r);
  }
  BLATT[n](k, d);
}
const wesenMit = (wid) => (Z.wesen && (Z.wesen.wid === wid || !wid) ? Z.wesen : (Z.andere || []).find((g) => g.wid === wid)) || Z.wesen;
const gross = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const SCHOEN = { ordnungssinn: _t("Ordnungssinn"), zerstoerungslust: _t("Zerstörungslust"), aufschuetten: _t("Aufschütten") };
const titel = (s) => _EN ? gross(_w("tun:" + s) !== "tun:" + s ? _w("tun:" + s) : _w(s)) : SCHOEN[s] || gross(s);
function liste(k, t, eintraege, leer) {
  k.append(el("h3", "", t)); if (!eintraege.length) return k.append(el("p", "leise", leer));
  const u = el("ul"); eintraege.forEach((x) => u.append(el("li", "", x))); k.append(u);
}
function balken(k, t, v) { const z = el("div", "balken"), b = el("b"); b.style.width = klemm(v, 0, 100) + "%"; const s = el("span"); s.append(b); z.append(el("span", "", t), s); k.append(z); }
const BLATT = {
  tagebuch(k, d) {
    k.append(el("h2", "", d.wesen_liste && d.wesen_liste.length > 1 ? _t("Tagebuch von ") + d.name : _t("Tagebuch"))); let tag = null;
    for (const e of d.tagebuch.slice().reverse()) {
      if (e.tag !== tag) { tag = e.tag; k.append(el("div", "tagtitel", _t("Tag") + " " + tag)); }
      if (e.art === "rueckblick") k.append(el("div", "leise", _t("Rückblick auf frühere Tage")), el("p", "tag rueckblick", e.text));
      else if (e.art === "traum") k.append(el("p", "traum", _t("Im Traum: ") + e.text));
      else k.append(["tag", "geburt"].includes(e.art) ? el("p", "tag", e.text) : el("p", "klein", `${e.uhr}  ${e.text}`));
    }
  },
  innen(k, d) {
    const w = wesenMit(d.wid);
    k.append(el("h2", "", d.wesen_liste && d.wesen_liste.length > 1 ? _t("Innenleben von ") + d.name : _t("Innenleben")));
    // Reiter statt einer langen Liste. Leere Abschnitte fallen weg.
    const teile = { jetzt: _t("Jetzt"), gelernt: _t("Gelernt"), gemuet: _t("Gemüt"), andere: _t("Die anderen"), leben: _t("Leben"), pruefung: _t("Prüfung") };
    if (!(d.beziehungen && d.beziehungen.length)) delete teile.andere;
    if (!teile[innenTeil]) innenTeil = "jetzt";
    const r = el("div", "wer reiter");
    for (const [t, n] of Object.entries(teile)) { const b = el("button", t === innenTeil ? "an" : "", n); b.onclick = () => { innenTeil = t; oeffne("innen"); }; r.append(b); }
    const f = el("div"); k.append(r, f);
    const nur = (t, e) => e.length && liste(f, t, e, "");
    if (innenTeil === "jetzt") {
      if (w.gedanke && w.zustand === "tot") f.append(el("div", "leise", _t("Sein letzter Gedanke")), el("p", "tag", w.gedanke));
      else if (w.gedanke && w.zustand === "schlaf") f.append(el("div", "leise", _t("Vor dem Einschlafen dachte es")), el("p", "tag", w.gedanke));
      else if (w.gedanke) f.append(el("p", "tag", w.gedanke));
      if (w.vorhaben) f.append(el("p", "klein", _t("Vorhaben: ") + w.vorhaben));
      if (w.traum && w.traum.text) f.append(el("p", "traum", _t("Im Traum: ") + w.traum.text));
      balken(f, _t("Energie"), w.energie); balken(f, _t("Satt"), w.satt); balken(f, _t("Laune"), w.laune); balken(f, _t("Langeweile"), w.langeweile);
      if (d.beziehungen && d.beziehungen.length) balken(f, _t("Einsamkeit"), d.einsamkeit);
      if (d.beduerfnisse && d.beduerfnisse.length) { f.append(el("h3", "", _t("Was ihm gerade fehlt"))); for (const b of d.beduerfnisse) balken(f, gross(b.text), b.drang); }
      nur(_t("Was es sich wünscht"), (d.wuensche || []).filter((x) => x.stand === "offen").map((x) => `${x.text} (${_t("seit Tag")} ${x.seit})`));
      if (d.plan) f.append(el("h3", "", _t("Plan aus einem klaren Traum")), el("p", "klein", d.plan));
      liste(f, _t("Was es bei sich hat"), [...Object.entries(d.inventar).filter((x) => x[1] > 0).map(([s, n]) => `${n} ${gross(_w(s))}`), ...d.dinge], _t("Nichts."));
    } else if (innenTeil === "gelernt") {
      liste(f, _t("Was es gelernt hat"), d.erkenntnisse.slice().sort((a, b) => b.sicher - a.sicher).map((e) => e.text), _t("Noch nichts. Schlüsse zieht es nachts."));
      nur(_t("Worin es besser wird"), Object.entries(d.koennen).filter((x) => x[1] > 0).sort((a, b) => b[1] - a[1]).map(([n, s]) => `${titel(n)}, ${_t("Stufe")} ${s}`));
      nur(_t("Neue Stoffe, die es entdeckt hat"), Object.entries(d.rezepte).map(([n, v]) => `${gross(_w(n))} ${_t("aus")} ${v}`));
      nur(_t("Was es selbst erfunden hat"), (d.eigene || []).sort((a, b) => b.n - a.n).map((e) => `${e.name}: ${e.beschreibung}${e.n > 1 ? " (" + e.n + _t("-mal") + ")" : ""}`));
      const wz = new Map();      // pro Ding zusammengefasst: «Hammer hilft beim Bauen und Umbauen»
      for (const t of d.werkzeuge || []) { const s = `${t.ding}\u0000${t.half ? "hilft" : "hilft nicht"}`; if (!wz.has(s)) wz.set(s, []); wz.get(s).push(_tun(t.aktion)); }
      const kurzname = (n) => { const k = n.replace(/ mit Teile von «[^»]*»/g, "").replace(/«([^»]*)»/g, "$1"); return k.length > 60 ? k.slice(0, 58) + "…" : k; };
      const und = (l) => l.length > 1 ? l.slice(0, -1).join(", ") + _t(" und ") + l[l.length - 1] : l[0];
      nur(_t("Was es mit seinen Dingen herausgefunden hat"), [...wz].map(([s, a]) => { const [ding, hilft] = s.split("\u0000"); return `${kurzname(ding)} ${_t(hilft + " beim")} ${und(a)}`; }));
      nur(_t("Was nicht ging"), (d.fehlschlaege || []).slice(0, 8).map((f2) => `${_w(f2.name)}: ${f2.grund} (${_t("Tag")} ${f2.tag}${f2.n > 1 ? ", " + f2.n + _t("-mal") : ""})${f2.geklappt ? _t(" Später hat es geklappt.") : ""}`));
    } else if (innenTeil === "gemuet") {
      const g = Object.entries(d.bauchgefuehl).filter((x) => x[1].n > 1).sort((a, b) => b[1].wert - a[1].wert);
      const ng = (d.neigungen || []).slice().sort((a, b) => b.wert - a.wert);
      liste(f, _t("Was es mag"), [...g.filter((x) => x[1].wert > 1).slice(0, 5).map((x) => titel(x[0])), ...ng.filter((x) => x.s > 0).map((x) => gross(x.text))], _t("Das findet es gerade heraus."));
      nur(_t("Was es nicht mag"), [...g.filter((x) => x[1].wert < -.5).slice(-4).map((x) => titel(x[0])), ...ng.filter((x) => x.s < 0).reverse().map((x) => gross(x.text))]);
      nur(_t("Wie sich seine Vorlieben verändert haben"), (d.wandel || []).slice(0, 6).map((x) => `${_t("Tag")} ${x.tag}: ${x.text}`));
      f.append(el("h3", "", _t("Charakter"))); for (const [n, v] of Object.entries(d.eigenschaften)) balken(f, titel(n), v);
    } else if (innenTeil === "andere") {
      if (d.trauer) f.append(el("p", "klein", _t("Es trauert um ") + d.trauer.um + "."));
      for (const b of d.beziehungen) {
        const box = el("div", "beziehung");
        box.append(el("p", "tag", b.name + (b.tot ? _t(" (gestorben an Tag ") + b.tot + ")" : "") + ": " + b.gefuehl + "."));
        if (b.eindruck) box.append(el("p", "klein", _t("Eindruck: ") + b.eindruck));
        balken(box, _t("Zuneigung"), (b.zuneigung + 100) / 2); balken(box, _t("Vertrauen"), b.vertrauen);
        if (b.aerger > 3) balken(box, _t("Ärger"), b.aerger);
        if (b.vermissen > 10) balken(box, _t("Vermissen"), b.vermissen);
        if (b.erlebt.length || b.gespraech.length) {
          const z = el("details", "klein"); z.append(el("summary", "", _t("Was sie erlebt und gesagt haben")));
          b.erlebt.forEach((e) => z.append(el("p", "klein", `${_t("Tag")} ${e.tag}: ${e.text}`)));
          b.gespraech.forEach((g2) => z.append(el("p", "klein", `${g2.von}: «${g2.text}»`)));
          box.append(z);
        }
        f.append(box);
      }
    } else if (innenTeil === "leben") {
      if (d.erinnerungen && d.erinnerungen.length) {
        f.append(el("h3", "", _t("Woran es sich erinnert")));
        for (const e of d.erinnerungen.slice().sort((a, b) => b.kraft - a.kraft).slice(0, 8)) {
          const p = el("p", "klein", `${e.text} `); p.append(el("small", "", `${_t("Tag")} ${e.tag}`)); p.style.opacity = Math.max(.45, Math.min(1, e.kraft / 6)); f.append(p);
        }
      }
      if (d.rueckblicke && d.rueckblicke.length) { f.append(el("h3", "", _t("Wie es sich verändert hat"))); for (const x of d.rueckblicke.slice(-3).reverse()) f.append(el("p", "klein", `${_t("Tag")} ${x.tag}: ${x.text}`)); }
      nur(_t("Frühere Wünsche"), (d.wuensche || []).filter((x) => x.stand !== "offen").slice(0, 6).map((x) => `${x.text} (${{ erfuellt: _t("erfüllt"), aufgegeben: _t("losgelassen"), verblasst: _t("verblasst") }[x.stand]}, ${_t("Tag")} ${x.ende})`));
      const kp = w.koerper || {}, KN = { koerper: _t("Körper"), ohren: _t("Ohren"), schwanz: _t("Schwanz"), kopfschmuck: _t("Kopf"), beine: _t("Beine"), augen: _t("Augen"), muster: _t("Muster"), groesse: _t("Grösse") };
      nur(_t("Sein Körper"), Object.entries(KN).filter(([m]) => kp[m]).map(([m, n]) => `${_EN ? gross(_w("merkmal:" + m)) : n}: ${_EN ? _w("form:" + kp[m]) : { hoerner: _t("Hörner"), fuehler: _t("Fühler"), bluete: _t("Blüte") }[kp[m]] || kp[m]}`));
      nur(_t("Wer vorher hier lebte"), (d.vorfahren || []).map((v) => `${v.name}, ${_t("Tag")} ${v.bis - v.von + 1 > 1 ? v.von + _t(" bis ") + v.bis : v.von}, ${v.grund}`));
      if (!f.children.length) f.append(el("p", "leise", _t("Noch ist nicht viel geschehen.")));
    } else pruefbericht(f, d);
  },
  post(k, d) {
    k.append(el("h2", "", _t("Post")));
    if (!d.post.length) k.append(el("p", "leise", _t("Noch keine Zettel. Ob es zurückschreibt, entscheidet es selbst.")));
    for (const p of d.post.slice().reverse()) { const b = el("div", "brief" + (p.von === "mensch" ? " ich" : ""), p.text); b.append(el("small", "", `${p.von === "mensch" ? _t("Du") : p.wer || Z.wesen.name || _t("Das Wesen")}, ${_t("Tag")} ${p.tag}, ${p.uhr}` +
      (p.von === "mensch" && p.zettel ? (p.gefunden ? _t(". Gefunden und gelesen: ") + p.gefunden : _t(". Liegt noch ungelesen auf der Insel")) : ""))); k.append(b); }
    hole("/api/gelesen", {});
  } };

/* ---------- Prüfbericht: nur für dich, die Wesen sehen ihn nie ---------- */
const AMPEL = { gruen: _t("alles gut"), gelb: _t("auffällig"), rot: _t("Fehler") };
function ampelPunkt(a) { const s = el("span", "ampel " + a); s.title = AMPEL[a] || a; return s; }
function zeigeBericht(k, b) {
  const t = el("p", "tag"); t.append(ampelPunkt(b.ampel), ` ${b.bis_jetzt ? _t("Tag") + " " + b.tag + _t(" bis jetzt") : _t("Tag") + " " + b.tag}: ${b.zusammenfassung || !b.modell ? AMPEL[b.ampel] || b.ampel : _t("nur teilweise geprüft")}`); k.append(t);
  if (b.zusammenfassung) k.append(el("p", "klein", b.zusammenfassung));
  for (const p of b.punkte || []) { const z = el("p", "klein"); z.append(ampelPunkt(p.ampel), ` ${p.thema}: ${p.text}`); k.append(z); }
  if (b.vorschlaege && b.vorschlaege.length) liste(k, _t("Vorschläge"), b.vorschlaege.map((v) => `${v.text} (${v.wo === "welt" ? _t("liegt an den Regeln der Welt") : _t("liegt am Modell")})`), "");
  if (b.harte && b.harte.length) { k.append(el("div", "leise", _t("Ohne Modell festgestellt"))); for (const h of b.harte) { const z = el("p", "klein"); z.append(ampelPunkt(h.ampel), " " + h.text); k.append(z); } }
  k.append(el("p", "leise", (b.modell ? _t("Geprüft von ") + b.modell + ". " : "") + (b.fehler ? _t("Hinweis: ") + b.fehler : "") + (b.hinweis || "")));
}
function pruefbericht(k, d) {
  k.append(el("h3", "", _t("Prüfbericht")), el("p", "leise", _t("Nach jedem Inseltag liest ein Modell den Tag nach und sucht Schlaufen, Fehler und Widersprüche. Nur du siehst das, die Wesen nie. Ein Gutachter kann sich auch irren.")));
  if (d.pruefung === _t("aus")) k.append(el("p", "leise", _t("Die Tagesprüfung ist in den Einstellungen ausgeschaltet.")));
  const st = d.pruef_status || {};
  if (st.laeuft) k.append(el("p", "klein", st.text + " …"));
  else if (st.text) k.append(el("p", "fehler", st.text));
  if (st.bericht) { const box = el("div", "beziehung"); zeigeBericht(box, st.bericht); k.append(box); }
  const b = d.pruefberichte || [];
  if (!b.length && !st.bericht) k.append(el("p", "leise", _t("Noch kein Bericht. Der erste kommt, wenn ein Inseltag fertig ist.")));
  if (b.length) { const box = el("div", "beziehung"); zeigeBericht(box, b[0]); k.append(box); }
  if (b.length > 1) {
    k.append(el("div", "leise", _t("Frühere Tage")));
    for (const x of b.slice(1)) {
      const z = el("details", "klein"), s = el("summary"); s.append(ampelPunkt(x.ampel), ` ${_t("Tag")} ${x.tag}: ${AMPEL[x.ampel] || x.ampel}`); z.append(s); zeigeBericht(z, x); k.append(z);
    }
  }
  const knopf = el("button", "", _t("Den heutigen Tag bis jetzt prüfen"));
  knopf.disabled = !!st.laeuft;
  knopf.onclick = async () => { const r = await hole("/api/pruefen", {}); melde(r.fehler || r.hinweis); knopf.disabled = true; };
  k.append(knopf);
}

/* ---------- Einstellungen ---------- */
function feld(k, t, e, hilfe) { const l = el("label", "feld", t); l.append(e); if (hilfe) l.append(el("small", "", hilfe)); k.append(l); return e; }
function auswahl(optionen, wert) { const s = el("select"); for (const [v, t] of optionen) { const o = el("option", "", t); o.value = v; s.append(o); } s.value = wert; return s; }
async function einstellungen(k) {
  const c = await hole("/api/einstellungen"); if (offen !== "einst") return;
  k.append(el("h2", "", _t("Einstellungen")));
  const haupt = k;
  const abschnitt = (t, auf) => { const x = el("details", "abschnitt"); x.open = !!auf; x.append(el("summary", "", t)); haupt.append(x); return x; };
  k = abschnitt(_t("Gehirn"), true);
  const g = Z.gehirn;
  if (g && g.anbieter !== "instinkt") {
    const vor = g.vor == null ? "" : g.vor < 90 ? _t(" Zuletzt vor einem Moment.") : " " + _tf("Zuletzt vor %s Minuten.", Math.round(g.vor / 60));
    k.append(g.ok === false ? el("p", "fehler", _t("Das Gehirn antwortet gerade nicht, der Instinkt übernimmt. ") + g.text)
      : g.spar === 2 ? el("p", "leise", _t("Akku fast leer oder Energiesparmodus: Gerade denkt nur der Instinkt."))
      : el("p", "leise", (g.ok ? _t("Das Gehirn antwortet.") + vor : _t("Seit dem Start der App hat es noch nicht nachgedacht. Das kommt gleich."))
        + (g.spar === 1 ? _t(" Am Akku denkt es seltener (höchstens einmal pro Minute).") : "")));
  }
  const mo = feld(k, _t("Wie es denkt"), auswahl([["gemischt", _t("Gemischt: lokal, ab und zu Cloud")], ["lokal", _t("Nur lokal")], ["cloud", _t("Nur Cloud")]], c.modus || "gemischt"),
    _t("Gemischt: Das Alltagsgehirn denkt laufend, das zweite Gehirn kommt nur ein paar Mal am Tag. Nur lokal: Es geht nie etwas in die Cloud. Nur Cloud: Jeder Gedanke geht an das zweite Gehirn, das kostet bei jedem Gedanken."));
  k.append(el("h3", "", _t("Alltagsgehirn, meist lokal")));
  const klein = gehirnfelder(k, c, c, "haupt", _t("Gehirn für den Alltag"), _t("Nur Instinkt, kein LLM"));
  k.append(el("h3", "", _t("Zweites Gehirn, meist Cloud")), el("p", "leise", _t("Schaut ein paar Mal pro Tag vorbei: für klare Träume mit grösseren Plänen und für aufwendige Bauwerke. Im Modus «Nur Cloud» denkt es auch im Alltag.")));
  const gs = c.gross.status, wann = gs.zeit ? new Date(gs.zeit * 1000).toLocaleString(_EN ? "en-GB" : "de-CH", { weekday: "short", hour: "2-digit", minute: "2-digit" }) : "";
  if (gs.ok === false) k.append(el("p", "fehler", _tf("Letzter Besuch (%s, %s) ist misslungen: ", wann, _t(gs.wofuer)) + gs.text));
  else if (gs.ok) k.append(el("p", "leise", _tf("Letzter Besuch: %s, für %s. Hat geklappt.", wann, gs.wofuer === "Traum" ? _t("einen klaren Traum") : _t("ein Bauwerk"))));
  else if (c.gross.anbieter !== "instinkt") k.append(el("p", "leise", _t("Seit dem letzten Start der App war es noch nicht an der Reihe.")));
  const gg = gehirnfelder(k, c.gross, c, "gross", _t("Gehirn"), _t("Keines"));
  const gz = feld(k, _t("Besuche pro Tag, höchstens"), auswahl([[2, "2"], [4, "4"], [8, "8"], [16, "16"]], c.gross_pro_tag), _t("Mehr Anfragen werden nie gestellt, auch nicht bei Fehlern."));
  k = abschnitt(_t("Zeit, Wetter und Strom"));
  const tl = feld(k, _t("Ein Tag auf der Insel dauert"), auswahl([[1800, _t("30 Minuten")], [7200, _t("2 Stunden")], [21600, _t("6 Stunden")], [86400, _t("24 Stunden, wie draussen")]], c.taglaenge));
  const dp = feld(k, _t("Pause zwischen zwei Gedanken"), auswahl([[15, _t("15 Sekunden")], [60, _t("1 Minute")], [180, _t("3 Minuten")], [600, _t("10 Minuten")]], c.denkpause), _t("Längere Pausen sparen Strom und bei Cloud-Diensten Geld."));
  const ws = c.wetter_status || {};
  const wt = feld(k, _t("Wetter"), auswahl([["zufall", _t("Zufällig, die Insel würfelt")], ["winterthur", _t("Wie draussen in ") + c.wetter_ort]], c.wetter || "zufall"),
    (c.wetter === "winterthur" ? (ws.ok ? _t("Zuletzt geholt: ") + ws.text + ". " : ws.ok === false ? _t("Gerade kein Internet, die Insel würfelt selbst. ") : "") : "") +
    _t("Holt alle 30 Minuten das Wetter bei Open-Meteo, nur mit den Koordinaten des Orts. Passt am besten zu «24 Stunden, wie draussen»."));
  const pr = feld(k, _t("Tagesprüfung"), auswahl([["an", _t("An: jeder Inseltag wird nachgelesen")], [_t("aus"), _t("Aus")]], c.pruefung || "an"),
    _t("Nach jedem Inseltag sucht die Insel nach Schlaufen und Fehlern. Ein Modell liest nur mit, wenn etwas auffällt, sonst höchstens einmal am Tag. Mit Cloud-Gehirn prüft das zweite Gehirn, bei «Nur lokal» das lokale. Den Bericht siehst du im Innenleben."));
  const st = c.strom || {}, stufe = [_t("wie eingestellt"), _t("sparsamer (mindestens 1 Minute Pause)"), _t("nur nach Instinkt, bis wieder Strom da ist")][c.sparstufe || 0];
  const ak = feld(k, _t("Akku-Modus"), auswahl([["an", _t("An: am Akku sparsamer")], [_t("aus"), _t("Aus: immer wie eingestellt")]], c.akkumodus || "an"),
    _tf("Gerade %s: Die Wesen denken %s.", (st.quelle === "akku" ? _t("am Akku") + (st.prozent != null ? " (" + st.prozent + " %)" : "") : st.quelle === "netz" ? _t("am Strom") : _t("unbekannt")) + (st.sparmodus ? _t(", Energiesparmodus") : ""), stufe));
  for (const [s, v] of [[tl, c.taglaenge], [dp, c.denkpause]]) if (s.selectedIndex < 0) { const o = el("option", "", v + _t(" Sekunden")); o.value = v; s.append(o); s.value = v; }
  k = abschnitt(_t("Sprache / Language"));
  const sl = feld(k, _t("Sprache"), auswahl([["de", "Deutsch"], ["en", "English"]], c.sprache || "de"), _t("Die Sprache der Ansicht und wie die Wesen denken und schreiben. Was schon geschrieben ist, bleibt, wie es ist."));
  const r = el("div", "reihe"), sp = el("button", "haupt", _t("Speichern")); r.append(sp); haupt.append(r);
  sp.onclick = async () => {
    const x1 = klein(), x2 = gg();
    if ([x1, x2].some((x) => x.anbieter !== "instinkt" && !x.modell.trim())) return melde(_t("Es fehlt noch ein Modell"));
    if (mo.value === "cloud" && x2.anbieter === "instinkt") return melde(_t("Für «Nur Cloud» braucht es ein zweites Gehirn"));
    const x = await hole("/api/einstellungen", { ...x1, gross: x2, modus: mo.value, wetter: wt.value, pruefung: pr.value, akkumodus: ak.value, gross_pro_tag: +gz.value, taglaenge: +tl.value, denkpause: +dp.value, sprache: sl.value }); melde(x.fehler || _t("Gespeichert")); oeffne(null);
    if (!x.fehler && sl.value !== (window.SPRACHE || "de")) setTimeout(() => location.reload(), 600);
  };
  k = abschnitt(_t("Insel und Wesen"));
  k.append(el("h3", "", _t("Ein weiteres Wesen")), el("p", "leise", _t("Ein weiteres Wesen wird an den Strand gespült. Es kennt hier niemanden. Was zwischen ihnen entsteht, ergibt sich von selbst. Jedes Wesen denkt mit demselben Gehirn, mehr Wesen heisst also mehr Fragen an das Modell.")));
  const db = el("button", "", _t("Ein weiteres Wesen auf die Insel bringen")); db.onclick = () => { oeffne(null); if (!$("zuege").children.length) zuege(); else wuerfle(); dazuModus(true); }; k.append(db);
  k.append(el("h3", "", _t("Neu anfangen")), el("p", "leise", _t("Die jetzige Insel wird als Datei aufbewahrt, ein neues Ei liegt bereit.")));
  const nb = el("button", "", _t("Neue Insel")); nb.onclick = () => { oeffne(null); Z.neustart = true; if (!$("zuege").children.length) zuege(); $("geburt").hidden = false; neuModus(); }; k.append(nb);
}
function gehirnfelder(k, c, alle, rolle, name, keines) {
  const a = feld(k, name, auswahl([["instinkt", keines], ["ollama", "Ollama"], ["openai", _t("OpenAI-kompatibel, lokal oder Cloud")], ["mistral", "Mistral"], ["anthropic", "Claude"]], c.anbieter));
  const rest = el("div"); k.append(rest);
  const url = feld(rest, _t("Adresse"), el("input"), _t("Ein anderer Computer im Heimnetz geht auch, zum Beispiel http://192.168.1.20:11434")); url.value = c.url;
  const key = feld(rest, _t("API-Schlüssel"), el("input"), c.hat_schluessel ? _t("Ein Schlüssel ist gespeichert. Leer lassen, um ihn zu behalten.") : _t("Nur für Cloud-Dienste. Bleibt auf dem Computer, auf dem die Insel läuft.")); key.type = "password"; key.autocomplete = "off";
  const modell = feld(rest, _t("Modell"), el("input")); modell.value = c.modell; modell.setAttribute("list", "modelle-" + rolle); const dl = el("datalist"); dl.id = "modelle-" + rolle; rest.append(dl);
  const suche = el("button", "", _t("Verfügbare Modelle anzeigen")); suche.type = "button"; const test = el("button", "", _t("Jetzt testen")); test.type = "button";
  const knoepfe = el("div", "reihe"), gefunden = el("div", "reihe"); knoepfe.append(suche, test); rest.append(knoepfe, gefunden);
  const zeige = () => { rest.hidden = a.value === "instinkt"; key.parentElement.hidden = a.value === "ollama"; }; zeige();
  a.onchange = () => { zeige(); url.value = alle.standard_url[a.value]; modell.value = ""; gefunden.replaceChildren(); };
  const werte = () => ({ anbieter: a.value, url: url.value, modell: modell.value, schluessel: key.value });
  test.onclick = async () => {
    gefunden.replaceChildren(el("span", "leise", _t("Frage läuft …")));
    const r = await hole("/api/test", rolle === "gross" ? { rolle, gross: werte() } : werte());
    gefunden.replaceChildren(r.fehler ? el("p", "fehler", r.fehler) : el("p", "klein", _tf("Antwort nach %s Sekunden: «%s» Es funktioniert.", r.sekunden, r.satz || "…")));
  };
  suche.onclick = async () => {
    gefunden.replaceChildren(el("span", "leise", _t("Suche läuft …"))); const r = await hole("/api/modelle", rolle === "gross" ? { rolle, gross: werte() } : werte()); gefunden.replaceChildren();
    if (r.fehler) return gefunden.append(el("p", "fehler", r.fehler)); if (!r.modelle.length) gefunden.append(el("p", "leise", _t("Keine Modelle gefunden.")));
    r.modelle.slice(0, 60).forEach((m) => { const b = el("button", "", m); b.type = "button"; b.onclick = () => (modell.value = m); gefunden.append(b); });
  };
  return werte;
}

/* ---------- Geburt ---------- */
const ZUEGE = { neugier: [_t("gleichgültig"), _t("neugierig")], mut: [_t("ängstlich"), _t("furchtlos")], verspieltheit: [_t("ernst"), _t("verspielt")], ordnungssinn: [_t("chaotisch"), _t("ordentlich")], geselligkeit: [_t("gern allein"), _t("gesellig")], sturheit: [_t("wankelmütig"), _t("stur")], zerstoerungslust: [_t("behutsam"), _t("macht gern kaputt")], schwermut: [_t("unbeschwert"), _t("schwermütig")] };
function zuege() {
  for (const [n, [l, r]] of Object.entries(ZUEGE)) { const z = el("div", "zug"), i = el("input"); i.type = "range"; i.min = 0; i.max = 100; i.name = n; i.setAttribute("aria-label", `${_t(l)}${_t(" bis ")}${_t(r)}`); z.append(el("span", "", _t(l)), i, el("span", "", _t(r))); $("zuege").append(z); }
  wuerfle();
}
function wuerfle() { for (const i of $("zuege").querySelectorAll("input")) i.value = Math.round(50 + (Math.random() + Math.random() - 1) * 62); $("g-farbe").value = ["#4aa39b", "#d98243", "#7d66ad", "#5f9a63", "#4c79ab", "#d38aa2", "#d9b64a"][Math.random() * 7 | 0]; }
$("wuerfeln").onclick = wuerfle;
let neuAnfangen = false;
function neuModus() {  // Formular offen halten, bis entschieden ist
  neuAnfangen = true; let b = $("doch"); if (!b) { b = el("button", "", _t("Doch nicht")); b.type = "button"; b.id = "doch"; $("geburt").append(b); }
  b.onclick = () => { neuAnfangen = false; $("geburt").hidden = true; b.remove(); };
}
new MutationObserver(() => { if (neuAnfangen && $("geburt").hidden) $("geburt").hidden = false; }).observe($("geburt"), { attributes: true, attributeFilter: ["hidden"] });
let dazu = false;
const GEBURT_TEXT = [$("geburt").querySelector("h1").textContent, $("geburt").querySelector("p").textContent, $("geburt").querySelector(".haupt").textContent];
function dazuModus(an) {
  dazu = an; const f = $("geburt");
  f.querySelector("h1").textContent = an ? _t("Ein weiteres Wesen") : GEBURT_TEXT[0];
  f.querySelector("p").textContent = an ? _t("Bestimme, wer an den Strand gespült wird. Wie es mit den anderen auskommt, entscheidet es selbst.") : GEBURT_TEXT[1];
  f.querySelector(".haupt").textContent = an ? _t("An den Strand bringen") : GEBURT_TEXT[2];
  $("g-name").value = ""; $("g-text").value = "";
  if (an) { neuModus(); $("geburt").hidden = false; $("doch").onclick = () => { neuAnfangen = false; dazuModus(false); $("geburt").hidden = true; $("doch").remove(); }; }
}
$("geburt").onsubmit = async (e) => {
  e.preventDefault(); const eig = {}; for (const i of $("zuege").querySelectorAll("input")) eig[i.name] = +i.value;
  if (dazu) {
    if (!$("g-name").value.trim()) return melde(_t("Gib ihm einen Namen, damit die anderen es ansprechen können"));
    const r = await hole("/api/gefaehrte", { name: $("g-name").value, beschreibung: $("g-text").value, farbe: $("g-farbe").value, eigenschaften: eig });
    if (r.fehler) return melde(r.fehler);
    neuAnfangen = false; if ($("doch")) $("doch").remove(); dazuModus(false); $("geburt").hidden = true; Z.v = 0;
    return melde(_t("Es ist am Strand angekommen"));
  }
  const r = await hole("/api/geburt", { name: $("g-name").value, beschreibung: $("g-text").value, farbe: $("g-farbe").value, eigenschaften: eig, bestaetigung: neuAnfangen ? "neu anfangen" : "" });
  if (r.fehler) return melde(r.fehler);
  neuAnfangen = false; if ($("doch")) $("doch").remove(); $("geburt").hidden = true; Z.geboren = false; Z.v = Z.gv = 0;
};
frage();
