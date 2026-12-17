"""Tagesprüfung: Ein fremdes Modell liest jeden Inseltag nach und meldet Schlaufen, Fehler und Widersprüche.

Die Wesen sehen davon nie etwas. Der Bericht ist nur für den Menschen (Innenleben, «Prüfbericht»).
Ablage: daten/pruefung/
  mitschrift-tag-0012.txt   alles, was an diesem Tag passiert ist und was die Wesen gedacht haben
  bericht-tag-0012.json     der Bericht: Ampel, Punkte, Vorschläge, harte Befunde ohne LLM
  stand.json                bis zu welchem Tag schon geprüft wurde
"""
import json
import os
import re
import time

import geist
import gehirn
import sprache
from sprache import T

AMPEL = ("gruen", "gelb", "rot")
BEHALTEN_TAGE = 30          # so lange bleibt die Mitschrift liegen, Berichte bleiben für immer

AUFTRAG = """Du prüfst als unabhängiger Gutachter einen Tag einer kleinen Simulation. Auf einer 2D-Insel leben ein oder
mehrere Wesen. Ein Sprachmodell entscheidet etwa jede Minute für jedes Wesen, was es tut. Die Welt prüft jede Handlung
nach festen Regeln und führt sie aus oder lehnt sie ab («Das ging so nicht …»). Die Wesen haben keinen Auftrag und
absolute Freiheit, auch zu sterben. Sie sollen wie lebendige Wesen wirken und aus Erfahrung lernen.

Prüfe den Tag und antworte auf Deutsch, knapp und konkret, mit Uhrzeiten und Namen als Beleg:
1. Schlaufen: Versucht ein Wesen dasselbe immer wieder, obwohl es scheitert? Woran liegt es vermutlich?
2. Widersprüche: Rechnet es mit Dingen, die es nicht (mehr) hat? Widersprechen Erkenntnisse der Welt?
3. Stillstand: Bleibt es hängen oder wiederholt es sinnlos dasselbe (z.B. bauen und abreissen)?
4. Seltsames: Komische Namen, kaputte Texte, unlogische Abfolgen, Zeitsprünge.
5. Miteinander (nur wenn es mehrere Wesen gibt): Passen Gespräche, Gefühle und Taten zusammen?
6. Plausibilität: Passen Ereignisse, Gedanken und Tagebuch zusammen? Wirkt es lebendig?
Dazu höchstens drei Verbesserungsvorschläge, jeweils ob es an der Welt (Regeln) oder am Modell (Entscheidungen) liegt.
Erfinde nichts. Wenn etwas aus den Daten nicht hervorgeht, sag das. Alles in Ordnung ist eine gute Antwort.

Antworte nur als JSON:
{"ampel": "gruen, gelb oder rot (rot nur bei echten Fehlern der Simulation)",
 "zusammenfassung": "zwei bis drei Sätze",
 "punkte": [{"thema": "Schlaufen", "ampel": "gruen/gelb/rot", "text": "Befund mit Beleg"}],
 "vorschlaege": [{"text": "Vorschlag", "wo": "welt oder modell"}]}"""


def ordner(basis):
    o = os.path.join(basis, "pruefung")
    os.makedirs(o, exist_ok=True)
    return o


def _datei(basis, art, tag, endung):
    return os.path.join(ordner(basis), "%s-tag-%04d.%s" % (art, tag, endung))


# ---------- Mitschrift ----------

def schreibe_mit(basis, tag, uhr, wer, text):
    """Eine Zeile in die Mitschrift des Tages. Fehler beim Schreiben halten die Insel nie an."""
    try:
        with open(_datei(basis, "mitschrift", tag, "txt"), "a", encoding="utf-8") as f:
            f.write("%s [%s] %s\n" % (uhr, wer, " ".join(str(text).split())[:500]))
    except OSError:
        pass


def mitschrift(basis, tag):
    try:
        with open(_datei(basis, "mitschrift", tag, "txt"), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def aufraeumen(basis, tag):
    for n in os.listdir(ordner(basis)):
        m = re.match(r"mitschrift-tag-(\d+)\.txt$", n)
        if m and int(m.group(1)) < tag - BEHALTEN_TAGE:
            try:
                os.remove(os.path.join(ordner(basis), n))
            except OSError:
                pass


# ---------- Harte Befunde, ohne LLM ----------

def harte_befunde(text, welt):
    """Was sich ohne Sprachmodell sicher feststellen lässt. Gibt eine Liste von (ampel, text) zurück."""
    out = []
    zeilen = text.splitlines()
    # Fehlversuche: gleiche Handlung mit gleichem Grund beim gleichen Wesen
    fehl = {}
    for z in zeilen:
        m = re.match(r"(\d\d:\d\d) \[([^\]]+)\] (?:Das ging so nicht|That did not work) \(([^)]+)\):? ?(.*)", z)
        if m:
            k = (m.group(2), m.group(3), m.group(4)[:80])
            fehl.setdefault(k, []).append(m.group(1))
    for (wer, a, grund), uhren in sorted(fehl.items(), key=lambda x: -len(x[1])):
        if len(uhren) >= 3:
            out.append(("rot" if len(uhren) >= 8 else "gelb",
                        T("%s ist %d-mal mit «%s» gescheitert (%s, zuerst %s, zuletzt %s).") % (
                            wer, len(uhren), a, grund or T("ohne Grund"), uhren[0], uhren[-1])))
    # dieselbe Misserfolgs-Meldung beim gleichen Wesen immer wieder (z.B. «Für … fehlt dir …»)
    gleich = {}
    for z in zeilen:
        m = re.match(r"(\d\d:\d\d) \[([^\]]+)\] (.*)", z)
        if m and m.group(2) not in ("alle", "all") and not m.group(3).startswith(
                ("Das ging so nicht", "Tagebuch", "Gehirn", "Instinkt", "That did not work", "Diary", "Brain", "Instinct")) \
                and re.search(r"\b(fehlt|nicht|kein|keine|keinen|not|no|missing|lacked|nothing)\b", m.group(3)):
            gleich.setdefault((m.group(2), m.group(3)[:120]), []).append(m.group(1))
    for (wer, satz), uhren in sorted(gleich.items(), key=lambda x: -len(x[1]))[:5]:
        if len(uhren) >= 4:
            out.append(("rot" if len(uhren) >= 10 else "gelb", T("%s hat %d-mal gehört: «%s» (zuerst %s, zuletzt %s).") % (
                wer, len(uhren), satz, uhren[0], uhren[-1])))
    # dieselbe Entscheidung viele Male nacheinander
    folge = {}
    for z in zeilen:
        m = re.match(r"\d\d:\d\d \[([^\]]+)\] (?:Gehirn|Instinkt|Brain|Instinct): (\S+)", z)
        if m:
            wer, a = m.group(1), m.group(2)
            alt = folge.get(wer, ("", 0, 0))
            n = alt[1] + 1 if alt[0] == a else 1
            folge[wer] = (a, n, max(alt[2] if alt[0] == a else 0, n))
            if n == 12 and sprache.ID(a, sprache.HANDLUNGEN) not in ("gehen", "sammeln", "schlafen"):
                out.append(("gelb", T("%s hat 12-mal hintereinander «%s» gewählt.") % (wer, a)))
    # Programmfehler: immer rot
    pf = [z for z in zeilen if "] Programmfehler:" in z or "] Program error:" in z]
    if pf:
        out.append(("rot", T("%d Programmfehler, zuerst: %s") % (len(pf), pf[0][:200])))
    # Gehirnfehler
    fehler = sum(1 for z in zeilen if "] Gehirnfehler:" in z or "] Brain error:" in z)
    if fehler >= 10:
        out.append(("gelb", T("Das Gehirn hat %d-mal nicht brauchbar geantwortet, dann half der Instinkt.") % fehler))
    # Bauen und Abreissen im Kreis
    ab = sum(1 for z in zeilen if re.search(r"\] (Tagebuch: Ich habe «.*» abgerissen|Diary: I demolished «)", z))
    wesen = {m.group(1) for m in (re.match(r"\d\d:\d\d \[([^\]]+)\]", z) for z in zeilen) if m and m.group(1) not in ("alle", "all")}
    if ab >= 6 * max(1, len(wesen)):
        out.append(("gelb", T("%d Werke wurden an diesem Tag abgerissen.") % ab))
    # Tod
    for z in zeilen:
        if re.search(r"\] (?!Tagebuch|Diary)[^\]]* (ist gestorben|has died)", z):
            out.append(("gelb", T("Ein Tod: ") + z[:200]))
    # Lange Namen
    d = welt.d
    for o in d.get("werke", []):
        if len(o.get("name", "")) > 80:
            out.append(("gelb", T("Werk #%d hat einen sehr langen Namen (%d Zeichen).") % (o["id"], len(o["name"]))))
    for g in welt.alle_wesen():
        for v in g.get("eigene", {}).values():
            if len(v.get("name", "")) > 80:
                out.append(("gelb", T("Eine Erfindung von %s hat einen sehr langen Namen.") % welt.rufname(g)))
        for dg in g.get("dinge", []):
            if len(dg) > 80:
                out.append(("gelb", T("%s trägt ein Ding mit sehr langem Namen.") % welt.rufname(g)))
    if not zeilen:
        out.append(("gelb", T("Für diesen Tag gibt es keine Mitschrift (vielleicht war die App zu).")))
    return out[:20]


# ---------- Bericht ----------

def stoff(welt, tag, text, grenze):
    """Der Text für den Gutachter: Stand jedes Wesens, wie es seine Lage sieht, und die Mitschrift."""
    teile = []
    lebende = welt.lebende()
    teile.append(T("Geprüft wird Tag %d. Auf der Insel leben jetzt: %s.") % (
        tag, ", ".join(welt.rufname(g) for g in lebende) or T("niemand")))
    for g in lebende:
        with welt.als(g):
            w = welt.w
            teile.append(T("\n## %s jetzt (Tag %d, %s Uhr, Zustand: %s)\nGedanke: %s\nEnergie %d, Satt %d, Laune %d") % (
                welt.rufname(w), welt.tag, welt.uhr(), sprache.W(w["zustand"], {"wach": "awake", "schlaf": "asleep", "tot": "dead"}),
                w.get("gedanke") or "-", w["energie"], w["satt"], w["laune"]))
            try:
                lage = geist.lage(welt, auffrischen=False)
            except Exception as x:
                lage = T("(Lage nicht lesbar: %s)") % x
            teile.append(T("So sieht %s die Lage, wenn es nachdenkt (wörtlich):\n%s") % (welt.rufname(w), lage[:6000]))
            tb = [e for e in welt.d["tagebuch"] if e.get("tag") == tag]
            if tb:
                teile.append(T("Tagebuch von %s an Tag %d:\n%s") % (
                    welt.rufname(w), tag, "\n".join("- %s %s" % (e.get("uhr", ""), e["text"]) for e in tb[-40:])))
    kopf = "\n".join(teile)
    platz = max(4000, grenze - len(kopf))
    if len(text) > platz:       # zu lang: Anfang und Ende behalten
        text = text[:platz // 3] + T("\n[… Mitte gekürzt …]\n") + text[-(platz * 2 // 3):]
    return kopf + T("\n\n## Mitschrift von Tag %d (Uhrzeit [Wer] Was)\n") % tag + text


def ampel_von(befunde, llm):
    stufe = max([AMPEL.index(a) for a, _ in befunde] + [0])
    if llm and llm.get("ampel") in AMPEL:
        stufe = max(stufe, AMPEL.index(llm["ampel"]))
    return AMPEL[stufe]


def _bereinige(e):
    """Nimmt nur, was die Anzeige braucht, in vernünftiger Länge."""
    def ampel(a):
        a = str(a or "").lower().replace("ü", "ue")
        a = a.replace("green", "gruen").replace("yellow", "gelb").replace("red", "rot")
        return next((x for x in AMPEL if x in a), "gelb")
    punkte = [{"thema": str(p.get("thema", ""))[:60], "ampel": ampel(p.get("ampel")), "text": str(p.get("text", ""))[:800]}
              for p in (e.get("punkte") or []) if isinstance(p, dict)][:10]
    vor = [{"text": str(v.get("text", ""))[:500],
            "wo": "welt" if re.search(r"welt|world", str(v.get("wo", "")).lower()) else "modell"}
           for v in (e.get("vorschlaege") or []) if isinstance(v, dict)][:3]
    return {"ampel": ampel(e.get("ampel")), "zusammenfassung": str(e.get("zusammenfassung", ""))[:800],
            "punkte": punkte, "vorschlaege": vor}


def pruefe(basis, welt, tag, conf, sperre, bis_jetzt=False, sparen=False):
    """Prüft einen Tag. Läuft ohne Sperre, ausser beim Lesen der Welt. Gibt den Bericht zurück."""
    text = mitschrift(basis, tag)
    grenze = 60000 if (conf or {}).get("anbieter") == "ollama" else 160000
    with sperre:
        befunde = harte_befunde(text, welt)
        inhalt = stoff(welt, tag, text, grenze) if conf and text else ""
    bericht = {"tag": tag, "zeit": time.time(), "bis_jetzt": bis_jetzt,
               "harte": [{"ampel": a, "text": t} for a, t in befunde],
               "modell": "", "fehler": "", "zusammenfassung": "", "punkte": [], "vorschlaege": []}
    llm = None
    st = stand(basis)
    if inhalt and sparen and not befunde and time.time() - st.get("modell_zeit", 0) < 20 * 3600:
        # Strom sparen: Ohne harte Befunde fragt sie das Modell höchstens einmal pro echtem Tag
        inhalt = ""
        bericht["hinweis"] = T("Keine Auffälligkeiten. Das Modell wurde nicht gefragt, um Strom zu sparen.")
    if inhalt:
        if not bis_jetzt:
            st["modell_zeit"] = time.time()
            stand_setzen(basis, st)
        bericht["modell"] = "%s (%s)" % (conf.get("modell", ""), conf.get("anbieter", ""))
        for versuch in range(2):     # manchmal kommt eine leere Antwort: einmal nachfragen
            try:
                llm = _bereinige(gehirn.frage(conf, T(AUFTRAG), inhalt, 1500, ctx=32768, temperatur=.2))
                bericht.update({k: llm[k] for k in ("zusammenfassung", "punkte", "vorschlaege")}, fehler="")
                break
            except Exception as x:
                bericht["fehler"] = T("Das Modell hat nicht brauchbar geantwortet, hier stehen nur die harten Befunde. (%s)") % str(x)[:200]
                if versuch == 0:
                    time.sleep(20)
    elif not conf:
        bericht["fehler"] = T("Kein Gehirn für die Prüfung eingestellt, nur die harten Befunde.")
    bericht["ampel"] = ampel_von(befunde, llm)
    if not bis_jetzt:
        with open(_datei(basis, "bericht", tag, "json"), "w", encoding="utf-8") as f:
            json.dump(bericht, f, ensure_ascii=False, indent=1)
    return bericht


def berichte(basis, anzahl=7):
    """Die letzten Berichte, neuester zuerst."""
    try:
        namen = sorted((n for n in os.listdir(ordner(basis)) if re.match(r"bericht-tag-\d+\.json$", n)), reverse=True)
    except OSError:
        return []
    out = []
    for n in namen[:anzahl]:
        try:
            with open(os.path.join(ordner(basis), n), encoding="utf-8") as f:
                out.append(json.load(f))
        except (OSError, ValueError):
            pass
    return out


def stand(basis):
    try:
        with open(os.path.join(ordner(basis), "stand.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def stand_setzen(basis, st):
    with open(os.path.join(ordner(basis), "stand.json"), "w", encoding="utf-8") as f:
        json.dump(st, f)
