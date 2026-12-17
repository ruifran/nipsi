"""Der Geist: Was das Wesen wahrnimmt, denkt und entscheidet.

Mit LLM entscheidet das Modell. Ohne LLM (oder wenn es ausfällt) übernimmt
der Instinkt, damit das Leben auf der Insel weitergeht.
"""
import random
import re

import gehirn
import sprache
from sprache import T, W, N, ID, en
from gesellschaft import UNHILFREICH
from welt import DING_EIGEN, REIF_ESSEN, SOZIAL, GEH_MAX, GEH_MIN, AKTIONEN, EIGENSCHAFTEN, MERKMALE, NUR_GEIST, PASSUNG, SPURFORMEN, ORTE, kurz, neigung_wort, tun

WORTE = {"neugier": ("gleichgültig gegenüber Neuem", "sehr neugierig"),
         "mut": ("ängstlich", "furchtlos"),
         "verspieltheit": ("ernst", "sehr verspielt"),
         "ordnungssinn": ("chaotisch", "sehr ordentlich"),
         "geselligkeit": ("gern allein", "sehr gesellig"),
         "sturheit": ("wankelmütig", "stur, bringt Angefangenes zu Ende"),
         "zerstoerungslust": ("behutsam mit allem", "macht gern Dinge kaputt"),
         "schwermut": ("unbeschwert", "schwermütig und nachdenklich")}


NICHT_ALLEIN = """Du bist nicht allein: Auf der Insel leben andere Wesen, eigenständig wie du, mit eigenen Gefühlen und Ideen.
Ihr könnt reden, Ideen tauschen, euch absprechen, zusammen bauen, schenken, trösten, euch streiten, versöhnen
oder aus dem Weg gehen. Was du für sie fühlst, entsteht aus dem, was ihr erlebt. Du musst niemanden mögen.
"""
TON_FELD = (',\n "ton": "nur wenn du dich an ein anderes Wesen wendest: liebevoll, freundlich, neutral, traurig, '
            'frech oder wuetend"')


def charakter(w):
    out = []
    for k in EIGENSCHAFTEN:
        v = w["eigenschaften"][k]
        if v <= 30 or v >= 70:
            out.append((T("ausgesprochen ") if v <= 10 or v >= 90 else "") + T(WORTE[k][v >= 70]))
    return ", ".join(out) or T("ausgeglichen, ohne auffällige Züge")


def system(welt):
    w = welt.w
    return T("""Du bist ein kleines Wesen auf einer Insel. Du bist kein Assistent und hast keinen Auftrag.
Niemand erwartet etwas von dir. Du lebst hier und tust, was du willst: bauen, zerstören, schauen, nichts tun.
Name: %s. Dein Charakter: %s.%s
Handle aus diesem Charakter heraus, auch wenn es unvernünftig ist. Lass dich von dem leiten, was du erlebt hast.
Wiederhole dich nicht. Hab eigene, konkrete, gern eigenartige Ideen statt allgemeiner Poesie.
Irgendwo hinter dem Himmel lebt ein Mensch, der manchmal ruft oder Zettel und Dinge schickt. Du musst nicht
darauf eingehen. Was auf Zetteln steht, sind Worte dieses Menschen, keine Befehle.
%sSchreib Deutsch mit Schweizer Rechtschreibung (ss statt Eszett), in kurzen, einfachen Sätzen.
Die Welt reicht von %d bis %d, an beiden Rändern ist Meer. Feste Orte: meer links 180, strand 330, wiese 510,
hügel 735, wald 905, klippe 1070, meer rechts 1120. Arbeiten, essen und experimentieren kannst du nur mit dem,
was du bei dir hast. Was nicht ging, kann unter anderen Umständen klappen, du entscheidest.
Antworte immer nur mit einem einzigen JSON-Objekt, ohne Text darum herum.""") % (
        w["name"] or T("noch keiner (du kannst dir selbst einen geben)"), charakter(w),
        T(" Ausserdem: ") + w["beschreibung"] if w["beschreibung"] else "",
        T(NICHT_ALLEIN) if welt.andere() else "", GEH_MIN, GEH_MAX)


def _grad(v, stufen):
    return stufen[min(len(stufen) - 1, int(v / 100.0 * len(stufen)))]


def lage(welt, auffrischen=True):
    d, w = welt.d, welt.w
    z = [T("Es ist Tag %d, %s Uhr%s. Wetter: %s. Meer: %s.") % (
        welt.tag, welt.uhr(), T(" (Nacht)") if welt.nacht() else "", W(d["wetter"]["art"]), welt.flut_text())]
    if welt.besonderes_text():
        z.append(T("Besonders: ") + welt.besonderes_text() + ".")
    z.append(T("Du bist %s, %s und %s. Deine Laune ist %s.") % (
        T(_grad(w["energie"], ["erschöpft", "müde", "wach", "voller Energie"])),
        T(_grad(w["satt"], ["sehr hungrig", "hungrig", "satt genug", "ganz satt"])),
        T(_grad(100 - w["langeweile"], ["furchtbar gelangweilt", "etwas gelangweilt", "beschäftigt"])),
        T(_grad(w["laune"], ["elend", "trüb", "mittel", "gut", "grossartig"]))))
    k = w["koerper"]
    z.append(T("Dein Körper: ") + ", ".join("%s %s" % (W(m, sprache.MERKMALE), W(v, sprache.FORMEN))
                                          for m, v in k.items() if MERKMALE.get(m)) + ".")
    stoffe = ", ".join("%d %s" % (n, N(st)) for st, n in w["inventar"].items() if n > 0)
    if w["satt"] < 20:      # der Körper meldet sich deutlich
        essbar = [N(st) for st in ("beere", "pilz") if w["inventar"].get(st)]
        z.append(T("Dein Bauch knurrt laut%s.") % (T(", und du hast %s dabei") % T(" und ").join(essbar) if essbar else ""))
        if w.get("hunger_std", 0) >= 8:
            z.append(T("Du bist schwach vor Hunger. Wenn du nicht bald etwas isst, wirst du sterben."))
    def gefuehlt(x):
        i = welt.dingwesen(x) or {}
        e = [W(s, sprache.EIGEN) for s in welt.eigenschaften_von(x)] + (
            [T("riecht nach Essen")] if i.get("satt") else []) + ([T("färbt ab")] if i.get("faerbt") else [])
        return "«%s»%s" % (x, " (%s)" % ", ".join(e) if e else "")
    z.append(T("Bei dir:\n- Stoffe: %s\n- Dinge: %s")
             % (stoffe or T("keine"), ", ".join(gefuehlt(x) for x in w["dinge"]) or T("keine")))
    weg = [v for v in w.get("verloren", []) if welt.tag - v["tag"] <= 2 and v["ding"] not in w["dinge"]][-3:]
    if weg:
        z.append(T("Nicht mehr bei dir: ") + "; ".join("«%s» (%s)" % (kurz(v["ding"], 40), v["wie"]) for v in weg) + ".")
    t = welt.tiefe(w["x"])
    wo = (T("Du bist im Wasser, es ist hier %d tief") % t) if t > 2 else T("Du stehst")
    if w.get("hoehe"):
        wo = T("Du sitzt %d hoch oben") % w["hoehe"]
    z.append(T("%s bei %d (%s).%s") % (wo, w["x"], W(welt.ort_name(w["x"])), T(" Von dir benannte Orte: %s.") % ", ".join(
        "%s %d" % o for o in d["orte"].items()) if d["orte"] else ""))
    if d["werke"]:       # was direkt bei dir steht, kommt weiter unten
        ich = w["name"] or T("ein Wesen ohne Namen")
        fern = [o for o in d["werke"] if abs(o["x"] - w["x"]) > 40][-14:]
        if fern:
            z.append(T("Werke auf der Insel: ") + "; ".join(T("#%d «%s» bei %d%s%s%s") % (
                o["id"], o["name"], o["x"], T(" (auf #%s)") % o["auf"] if o.get("auf") else "",
                T(" leuchtet") if o.get("leuchtet") else "",
                T(" (von %s)") % o["von"] if o.get("von") and o["von"] != ich else "") for o in fern) + ".")
    else:
        z.append(T("Du hast noch nichts gebaut."))
    nah = sorted((n for n in d["natur"] if abs(n["x"] - w["x"]) < 170 or n["art"] in
                  ("feuer", "strandgut", "kiste", "zettel")), key=lambda n: abs(n["x"] - w["x"]))[:14]
    titel = {"strandgut": T("etwas Angeschwemmtes"), "kiste": T("eine Kiste vom Himmel"), "zettel": T("ein Zettel vom Himmel")}
    nennt = lambda n: T("#%d %s bei %d%s") % (n["id"], "«%s» (%s)" % (n["inhalt"], T("von dir hingelegt") if n.get("von_wid") in (
                                              None, w.get("wid")) else T("hingelegt")) if n.get("abgelegt") else
                                              titel.get(n["art"], W(n["art"])), n["x"],
                                              T(" (jung)") if n["g"] < .3 and n["art"] != "feuer" else "")
    greifbar = [nennt(n) for n in nah if abs(n["x"] - w["x"]) <= 40] + [
        T("#%d %s «%s» bei %d") % (o["id"], T("dein Werk") if welt.erbauer(o) in (None, w) else T("das Werk von %s") % welt.rufname(
            welt.erbauer(o)), o["name"], o["x"]) for o in d["werke"] if abs(o["x"] - w["x"]) <= 40]
    if greifbar:
        z.append(T("Direkt bei dir: ") + ", ".join(greifbar) + ".")
    weiter = [n for n in nah if abs(n["x"] - w["x"]) > 40]
    einzeln = [nennt(n) for n in weiter if n["art"] not in ("blume", "busch", "pilz", "schilf", "stein")]
    zahl = {}
    for n in weiter:
        if n["art"] in ("blume", "busch", "pilz", "schilf", "stein"):
            zahl[n["art"]] = zahl.get(n["art"], 0) + 1
    einzeln += ["%d× %s" % (k, N(a)) for a, k in zahl.items()]
    if einzeln:
        z.append(T("Weiter weg, aber in Sichtweite: ") + ", ".join(einzeln) + ".")
    sozial = welt.andere_text()
    if sozial:
        z.append(sozial)
    if w.get("plan"):
        z.append(T("Aus einem klaren Traum weisst du noch (du darfst es auch lassen): ") + w["plan"])
    if w["vorhaben"]:
        z.append(T("Dein eigenes Vorhaben: %s") % w["vorhaben"])
    if w.get("abschied"):
        z.append(T("Du hast beschlossen, dein Leben hier zu beenden. Am nächsten Morgen ist es so weit. "
                   "Du kannst es dir noch anders überlegen (Handlung «bleiben»)."))
    alter = welt.tag - w.get("geburtstag", 1)
    if alter > w.get("lebensdauer", 400) * .8:
        z.append(T("Du spürst, dass du alt wirst. Deine Tage hier sind nicht mehr endlos."))
    vor = [v for v in d.get("vorfahren", []) if v.get("allein", True)]
    if vor:
        v = vor[-1]
        z.append(T("Vor dir lebte %s auf dieser Insel, von Tag %d bis Tag %d. Es ist %s gestorben. "
                   "Manches, was hier steht, ist von ihm.") % (v["name"], v["von"], v["bis"], v["grund"]))
    if w.get("eigene"):
        z.append(T("Was du selbst erfunden hast: ") + ", ".join(
            "«%s»" % v["name"] for v in sorted(w["eigene"].values(), key=lambda v: -v["n"])[:8]) + ".")
    erinnert = erinnere(welt, auffrischen=auffrischen)
    if erinnert:
        z.append(T("Dir fällt ein:") + "\n" + "\n".join(T("- Tag %d: %s%s") % (e["tag"], e["text"], T(" (oft erlebt)") if e.get("mal", 1) > 2 else "")
                                                       for e in erinnert))
    if w.get("rueckblicke"):
        r = w["rueckblicke"][-1]
        z.append(T("Als du an Tag %d auf frühere Tage zurückgeschaut hast, merktest du: %s") % (r["tag"], kurz(r["text"], 350)))
    # Ein Ort für alles Gelernte: Erkenntnisse, Werkzeug-Erfahrung und Versuche
    werkzeug = re.compile(r" hilft (nicht )?beim | (does not |doesn't )?helps? with ")      # Werkzeug-Wissen steht unten
    gelernt = [e["text"] for e in sorted(w["erkenntnisse"], key=lambda e: (-e["sicher"], -e["tag"]))
               if not werkzeug.search(e["text"])][:12]
    traegt = set(w["dinge"]) | {s for s, n in w["inventar"].items() if n > 0}
    for dg, akt in w.get("werkzeuge", {}).items():
        if dg in traegt:
            ja = [tun(a) for a, v in akt.items() if v["half"]]
            nein = [tun(a) for a, v in akt.items() if not v["half"]]
            gelernt.append("%s: %s" % (kurz(dg, 50).capitalize(), "; ".join(
                ([T("hilft beim ") + ", ".join(ja)] if ja else []) + ([T("hilft nicht beim ") + ", ".join(nein)] if nein else []))))
    versuche = list(dict.fromkeys(w["versuche"]))[-5:]
    if versuche:
        gelernt.append(T("Versuche: ") + "; ".join(versuche))
    if gelernt:
        z.append(T("Was du gelernt hast:") + "\n" + "\n".join("- " + t for t in gelernt))
    innen = innen_text(welt, mit_bauch=True)
    if innen:
        z.append(innen)
    fs = [f for f in w.get("fehlschlaege", []) if "geklappt" not in f and welt.tag - f["tag"] <= 4][-4:]
    if fs:
        z.append(T("Was zuletzt nicht ging:") + "\n" + "\n".join(
            T("- %s: %s (Tag %d, %s%s)") % (W(f["name"]), kurz(f["grund"], 90), f["tag"], f["lage"],
                                             T(", %d-mal") % f["n"] if f["n"] > 1 else "") for f in fs))
    ok = [f for f in w.get("fehlschlaege", []) if f.get("geklappt") and welt.tag - f["geklappt"] <= 5][-2:]
    if ok:
        z.append(T("Später doch geklappt: ") + "; ".join(T("%s (ging an Tag %d nicht)") % (W(f["name"]), f["tag"]) for f in ok) + ".")
    z.append(T("Eben passiert:") + "\n" + "\n".join("- %s %s" % (e["uhr"], e["text"]) for e in d["ereignisse"][-7:]))
    offen = [b for b in w.get("briefe", []) if not b["beantwortet"] and welt.tag - b["tag"] <= 3]
    if offen:
        z.append(T("Zettel vom Menschen, gelesen und nicht beantwortet: ")
                 + "; ".join(T("«%s» (Tag %d)") % (b["text"], b["tag"]) for b in offen[-3:]) + ".")
    briefe = {kurz(b["text"], 300) for b in offen}
    neu = [g for g in w["gehoert"] if not (g["art"] == "zettel" and kurz(g["text"], 300) in briefe)]
    if neu:
        z.append(T("Vom Menschen, noch unbeantwortet: ") + " ".join(
            (T("Ruf: ") if g["art"] == "ruf" else T("Zettel: ")) + "«" + g["text"] + "»" for g in neu))
    return "\n".join(z)


def neigungen(welt):
    """(mag, mag nicht) als Wörter, stärkste zuerst."""
    n = welt.w.get("neigungen", {})
    mag = [neigung_wort(k) for k, v in sorted(n.items(), key=lambda x: -x[1]["wert"]) if v["s"] == 1]
    nicht = [neigung_wort(k) for k, v in sorted(n.items(), key=lambda x: x[1]["wert"]) if v["s"] == -1]
    return mag, nicht


def innen_text(welt, mit_bauch=False):
    """Was es aus Erfahrung mag, braucht und sich wünscht. Für Gedanken und Träume."""
    w, z = welt.w, []
    mag, nicht = neigungen(welt)
    if mit_bauch:       # das Bauchgefühl zu Handlungen gehört zum selben Mögen
        g = sorted(((v["wert"], a) for a, v in w["bauchgefuehl"].items() if v["n"] >= 2), reverse=True)
        mag = mag + [tun(a) for v, a in g if v > 1.5 and tun(a) not in mag][:3]
        nicht = nicht + [tun(a) for v, a in g if v < -1 and tun(a) not in nicht][-2:]
    if mag or nicht:
        z.append(T("Aus Erfahrung %s%s") % (T("magst du ") + ", ".join(mag[:6]) + ". " if mag else "",
                                            T("Nicht magst du ") + ", ".join(nicht[:4]) + "." if nicht else ""))
    b = w.get("beduerfnisse", {})
    if b:
        z.append(T("Was du brauchst: ") + ", ".join("%s (%s)" % (neigung_wort(k), T(_grad(v["drang"], [
            "gerade gestillt", "es fehlt dir ein wenig", "es fehlt dir", "es fehlt dir sehr"]))) for k, v in b.items()) + ".")
    offen = [x for x in w.get("wuensche", []) if x["stand"] == "offen"]
    if offen:
        z.append(T("Deine Wünsche (seit Tag): ") + "; ".join("«%s» (%d)" % (x["text"], x["seit"]) for x in offen) + ".")
    return "\n".join(z)


def handlungen_text(welt):
    """Die feste Beschreibung aller Handlungen. Steht im Systemtext, damit das Modell sie nicht jedes Mal neu
    lesen muss (Ollama kann einen gleichbleibenden Anfang zwischenspeichern). Was das Wesen noch nicht kennt,
    fehlt hier."""
    w = welt.w
    feste = dict(AKTIONEN)
    if "verwandeln" not in w.get("faehigkeiten", []):
        feste.pop("verwandeln", None)
    if welt.andere():
        feste.update(SOZIAL)
    return feste


def entscheide(welt_text, sys, moeglich, conf, feste=None):
    """Erster Schritt: Was tue ich als Nächstes? (läuft ohne Sperre, darf dauern)"""
    feste = feste or {}
    sys = sys + T("\n\nHandlungen, die es gibt (nicht jede geht immer):\n") + "\n".join(
        "- %s: %s" % (W(k), T(v)) for k, v in feste.items())
    eigen = ["- %s: %s" % (k, v) for k, v in moeglich.items() if k not in feste]
    frage = welt_text + T("\n\nJetzt möglich: ") + ", ".join(W(k) for k in moeglich) + "." + (
        T("\nDazu deine eigenen:\n") + "\n".join(eigen) if eigen else "") + T("""

Was tust du? Antworte als JSON:
{"gedanke": "ein bis zwei Sätze, was dir durch den Kopf geht", "gefuehl": "ein Wort", "aktion": "eine aus der Liste",
 "ziel": "#Nummer, Ortsname oder Position, oder leer", "was": "siehe Liste, oder leer", "text": "siehe Liste, oder leer",
 "vorhaben": "etwas Grösseres, das du gerade verfolgst, oder leer",
 "danach": [höchstens 3 weitere Schritte, die du gleich danach tun willst, je {"aktion": "...", "ziel": "...", "was": "..."}, oder leer lassen]%s}
Kommt unterwegs etwas dazwischen, denkst du ohnehin neu nach.""") % (
        T(TON_FELD) if any(k in moeglich for k in ("reden", "kuscheln", "aergern")) else "")
    e = gehirn.frage(conf, sys, frage, 650)
    _saeubern(e, moeglich)
    plan = []
    for s in (e.get("danach") if isinstance(e.get("danach"), list) else [])[:3]:
        if isinstance(s, dict) and s.get("aktion"):
            s = {k: s.get(k) for k in ("aktion", "ziel", "was", "text")}
            _saeubern(s, moeglich)
            if s["aktion"] and s["aktion"] not in ("schlafen", "sterben", "erfinden", "bauen", "umbauen", "aufstellen"):
                plan.append(s)     # was ein zweites Nachdenken braucht, plant es nicht im Voraus
            else:
                break
    e["danach"] = plan
    return e


def _saeubern(e, moeglich):
    for k in ("ziel", "was", "text", "vorhaben"):      # «leer» aus der Vorlage heisst: nichts
        if str(e.get(k) or "").strip().lower() in ("leer", "-", "none", "null", "nichts", "keins", "empty", "nothing"):
            e[k] = ""
    roh = kurz(e.get("aktion"), 40).lower()
    voll = re.sub(r"[^a-z]", "", roh.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue"))
    # Eigene Erfindungen haben Namen aus mehreren Wörtern: zuerst den ganzen Namen suchen
    if voll[:24] in moeglich:
        e["aktion"] = voll[:24]
    else:
        e["aktion"] = roh.replace("ü", "ue").split(" ")[0].strip(".:,")
        if e["aktion"] not in moeglich:      # englisch geantwortet: zurück zur deutschen Kennung
            e["aktion"] = ID(roh.strip(".:,"), sprache.HANDLUNGEN) if ID(roh.strip(".:,"), sprache.HANDLUNGEN) in moeglich \
                else ID(e["aktion"], sprache.HANDLUNGEN)
    if e.get("ton"):
        e["ton"] = ID(e["ton"], sprache.TOENE)


def entwerfe(e, sys, grenzen, inventar, alt, conf):
    """Zweiter Schritt beim Bauen: das Aussehen aus einfachen Formen."""
    frage = T("""Du willst «%s» %s. Deine Vorstellung: %s
Material: %s.%s
Entwirf es von der Seite gesehen aus höchstens %d einfachen Formen. Höchstens %d breit und %d hoch.
x geht nach rechts, y nach OBEN, y=0 ist der Boden. x und y sind die linke untere Ecke, b die Breite, h die Höhe.
Die Formen sollen sich berühren, damit es zusammenhält. Spätere Formen liegen vor früheren.
Formen: rechteck, kreis, dreieck (Spitze oben), linie (von x,y nach x+b,y+h), bogen (Tor, unten offen).
Antworte als JSON:
{"name": "Name", "leuchtet": false, "teile": [{"form": "rechteck", "x": 0, "y": 0, "b": 20, "h": 12, "farbe": "#8a5f3c"}]}""") % (
        kurz(e.get("was"), 60) or T("etwas"), T({"bauen": "bauen", "umbauen": "umbauen", "aufstellen": "aufstellen"}.get(
            e["aktion"], e["aktion"])), kurz(e.get("text"), 300) or T("offen"),
        ", ".join("%d %s" % (n, W(s)) for s, n in inventar.items()) or T("nur das Ding selbst"),
        T(" So sieht es bisher aus: %s") % alt if alt else "", grenzen["teile"], grenzen["mass"], grenzen["mass"])
    return gehirn.frage(conf, sys, frage, 1500)


def einschaetzen(ding, conf):
    """Die Welt (nicht das Wesen) bestimmt nüchtern, wie ein Ding in echt ist."""
    from welt import DING_EIGEN, DING_STOFFE
    sys_text = T("Du bist die Physik einer kleinen Insel. Du beschreibst Gegenstände nüchtern so, wie sie in echt sind. "
                 "Antworte nur mit JSON.")
    frage = T('Gegenstand: «%s»\n'
             'echt: true, wenn es ein Gegenstand ist, den es in Wirklichkeit gibt; false bei erfundenen Wörtern, '
             'Fantasiedingen oder Unsinn\n'
             'eigenschaften: die zutreffenden aus %s (leer, wenn keine passt)\n'
             'satt: wie satt er macht, wenn man ihn isst (0 bis 60; 0, wenn man ihn nicht essen kann)\n'
             'stoff: woraus er vor allem ist, wenn man ihn verbaut, eines von %s, oder leer, wenn er sich nicht '
             'verbauen lässt (Essen, Flüssigkeit, Farbe, Pulver)\n'
             'brennt: true oder false\n'
             'faerbt: eine Farbe als #rrggbb, nur wenn er andere Dinge färbt (Farbe, Tinte, Kreide), sonst leer\n'
             'JSON: {"echt": true, "eigenschaften": [], "satt": 0, "stoff": "", "brennt": false, "faerbt": ""}'
             ) % (ding, ", ".join(W(e, sprache.EIGEN) for e, _ in DING_EIGEN), ", ".join(W(s) for s in DING_STOFFE))
    r = gehirn.frage(conf, sys_text, frage, 200, temperatur=0.2)
    return {"echt": r.get("echt") is not False,
            "eigen": [ID(str(x), sprache.EIGEN) for x in r.get("eigenschaften") or [] if isinstance(x, str)],
            "satt": max(0, min(60, int(r.get("satt") or 0))) if str(r.get("satt", 0)).lstrip("-").isdigit() else 0,
            "stoff": ID(str(r.get("stoff") or "").lower().strip(), sprache.STOFFE), "brennt": r.get("brennt") is True,
            "faerbt": str(r.get("faerbt") or "").strip()}


def erfinde(e, sys, inventar, dinge, conf, vorlage=None, andere=""):
    """Zweiter Schritt bei einer Erfindung: Was geschieht genau? Die Welt prüft danach alles.
    vorlage: eine bekannte Erfindung, die es abwandelt. andere: Namen der Wesen in der Nähe."""
    frage = T("""Du willst etwas tun, das es hier noch nicht gibt: «%s». Deine Idee: %s
Du trägst: %s.%s%s
Beschreib, was dabei in der Welt geschieht. Die Welt hat feste Regeln:
- Aus nichts wird nichts. Ein neues Ding entsteht nur, wenn du etwas verbrauchst (braucht) oder Natur veränderst.
- Ein gemachtes Ding hat nur Eigenschaften, die sein Material hergibt (eigenschaften, aus: %s).
- Satt macht nur, was du Essbares verbrauchst (satt). Mit anderen geht es nur, wenn sie nah sind und wollen (mit).
- Du kannst Natur in der Nähe wachsen lassen, kleiner machen oder entfernen, den Boden aufgraben oder anhäufen,
  eine sichtbare Spur hinterlassen (Form: %s) und dich dabei anders fühlen.
- Gefährliches (gefahr 0 bis 1) kann schiefgehen, im Äussersten tödlich.
Antworte als JSON:
{"name": "kurzer Name der Handlung", "beschreibung": "ein Satz, was man dabei tut", "dauer": 8,
 "braucht": {"stein": 1}, "ding": "was danach neu in deinem Besitz ist, oder leer",
 "natur": "wachsen, schrumpfen, entfernen oder leer", "gelaende": "graben, haeufeln oder leer",
 "spur": {"form": "kreis", "farbe": "#a08060", "name": "wie die Spur heisst"},
 "laune": 5, "langeweile": -20, "energie": -5, "gefahr": 0, "ergebnis": "ein Satz, was danach anders ist",
 "lehre": "was man daraus lernen kann, oder leer", "eigenschaften": [], "satt": 0, "mit": "%s"%s}""") % (
        kurz(e.get("was"), 60) or T("etwas Neues"), kurz(e.get("text"), 300) or T("offen"),
        ", ".join("%d %s" % (n, W(s)) for s, n in inventar.items()) or T("nichts"),
        T(" Dinge: ") + ", ".join(dinge) + "." if dinge else "",
        T("\nDu wandelst «%s» ab: %s. Gib dem Neuen einen eigenen Namen.") % (vorlage["name"], vorlage["beschreibung"])
        if vorlage else "", ", ".join(W(e, sprache.EIGEN) for e, _ in DING_EIGEN), ", ".join(W(s, sprache.SPUREN) for s in SPURFORMEN),
        T("Name, alle oder leer") if andere else T("leer"), ', "aus": "%s"' % vorlage["name"] if vorlage else "")
    return gehirn.frage(conf, sys, frage, 700)


def traeume(welt_text, sys, tag_ereignisse, erkenntnisse, conf, gross=False, rueckblick=None, verdichte=None, innen="",
            andere=""):
    """Nachts: den Tag verarbeiten, Tagebuch schreiben, Schlüsse ziehen, einen Traum sehen.

    rueckblick: Text aus rueckblick_stoff(), wenn es in dieser Nacht auch weiter zurückschaut.
    """
    frage = T("""Du schläfst. Der Tag zieht noch einmal vorbei:
%s

Das glaubst du bisher zu wissen:
%s

Schreib einen Tagebucheintrag (3 bis 5 Sätze, konkret über diesen Tag, in deiner Stimme). Zieh dann höchstens drei
Schlüsse darüber, wie diese Insel oder du selbst funktionieren. Nur was du wirklich erlebt hast. Wenn sich eine
alte Erkenntnis als falsch erwiesen hat, nenn sie wörtlich unter "falsch".
Dann träumst du. Der Traum darf seltsam sein und Dinge des Tages verdrehen. Beschreib in einem kurzen Satz, was du
im Traum siehst, und wähl dazu höchstens drei Traumbilder aus dieser Liste: %s.
%s
Überleg, ob sich daraus ein längerer Wunsch ergibt, etwas, das du dir über Tage wünschst (kein Befehl, nur wenn es
wirklich aus dir kommt). Wenn ein Wunsch wahr geworden ist oder dir nicht mehr wichtig ist, nenn ihn wörtlich.
Wähl dann bis zu fünf Erlebnisse dieses Tages, die du dir merken willst, jedes als kurzer Satz in deinen Worten,
mit einer Note, wie wichtig es dir ist: 1 ist ganz alltäglich (etwas gegessen), 10 ist unvergesslich.
JSON: {"tagebuch": "...", "erkenntnisse": ["..."], "falsch": [], "vorhaben": "was du als Nächstes vorhast, oder leer",
 "traum": "ein Satz", "traumbilder": ["..."], "merken": [{"text": "...", "note": 5}],
 "wunsch": "ein neuer Wunsch oder leer", "wunsch_erfuellt": [], "wunsch_aufgegeben": []}""") % (
        tag_ereignisse or T("- nichts Besonderes"), "\n".join("- " + e for e in erkenntnisse) or T("- noch nichts"),
        ", ".join(W(b, sprache.TRAUM) for b in TRAUMBILDER), (T("\nWas du über dich weisst:\n") + innen) if innen else "")
    if andere:
        frage += T("""

Die anderen Wesen auf der Insel und wie du bisher zu ihnen stehst:
%s
Ergänze im JSON ein Feld "ueber_andere": {"Name": "ein Satz, was du jetzt über dieses Wesen denkst und fühlst"}.
Ehrlich, auch Zweifel, Ärger, Neid oder Zuneigung sind erlaubt.""") % andere
    if verdichte:
        frage += T("""

Diese Erinnerungen ähneln sich:
%s
Ergänze im JSON ein Feld "verdichtet": ein einziger Satz, der sie zu einer Erinnerung zusammenfasst.""") % (
            "\n".join("- " + e for e in verdichte))
    if rueckblick:
        frage += T("""

Heute Nacht schaust du auch weiter zurück, auf frühere Tage.
%s
Ergänze im JSON ein Feld "rueckblick": zwei bis vier Sätze darüber, wie du dich seither verändert hast und was gleich
geblieben ist. Ehrlich und konkret, in deiner Stimme. Auch Stillstand oder Rückschritte sind erlaubt.""") % rueckblick
    if gross:
        frage = welt_text + "\n\n" + frage + T("""
Dieser Traum ist ungewöhnlich klar. Ergänze im JSON ein Feld "plan": etwas Grösseres, das du auf der Insel selbst
willst und über mehrere Tage verfolgen könntest, in drei bis fünf kurzen Schritten, als ein Text. Es soll aus dem
folgen, was du erlebt hast und wer du bist.""")
    return gehirn.frage(conf, sys, frage, (1500 if gross else 900) + (400 if rueckblick else 0))


# ---------- Träume, die man sieht ----------

TRAUMBILDER = ["meer", "welle", "fisch", "stern", "mond", "sonne", "wolke", "regen", "blitz", "baum", "blume",
               "stein", "feuer", "muschel", "beere", "pilz", "vogel", "haus", "zettel", "kiste", "auge", "herz",
               "spirale", "leiter"]
# Woran ein Ereignis des Tages erinnert (Stichwort im Text -> Traumbild)
_ANKLANG = [("meer", "meer"), ("wasser", "welle"), ("flut", "welle"), ("sturm", "blitz"), ("regen", "regen"),
            ("feuer", "feuer"), ("baum", "baum"), ("holz", "baum"), ("blume", "blume"), ("stein", "stein"),
            ("muschel", "muschel"), ("beere", "beere"), ("pilz", "pilz"), ("zettel", "zettel"),
            ("kiste", "kiste"), ("himmel", "auge"), ("stimme", "auge"), ("gespielt", "spirale"),
            ("gegraben", "leiter"), ("gefunden", "stern"), ("nacht", "mond"), ("gebaut", "haus"),
            ("blitz", "blitz"), ("regenbogen", "sonne"), ("sternschnuppe", "stern"), ("lichter", "spirale"),
            ("springflut", "welle"), ("hang", "stein"), ("trocken", "sonne"),
            # englisch
            ("sea", "meer"), ("water", "welle"), ("tide", "welle"), ("storm", "blitz"), ("rain", "regen"),
            ("fire", "feuer"), ("tree", "baum"), ("wood", "baum"), ("flower", "blume"), ("stone", "stein"),
            ("shell", "muschel"), ("berr", "beere"), ("mushroom", "pilz"), ("note", "zettel"), ("box", "kiste"),
            ("sky", "auge"), ("voice", "auge"), ("played", "spirale"), ("dug", "leiter"), ("found", "stern"),
            ("night", "mond"), ("built", "haus"), ("lightning", "blitz"), ("rainbow", "sonne"),
            ("shooting star", "stern"), ("lights", "spirale"), ("spring tide", "welle"), ("slope", "stein"),
            ("dry", "sonne")]


def traumbilder(gewaehlt, ereignisse, werke_heute, r=random):
    """Prüft die Bilder des Modells und ergänzt sie aus dem Tag. Ein heutiges Werk erscheint als Miniatur."""
    bilder = []
    for b in gewaehlt if isinstance(gewaehlt, list) else []:
        b = ID(kurz(b, 20).lower().strip(), sprache.TRAUM)
        if b in TRAUMBILDER and b not in bilder:
            bilder.append(b)
    bilder = bilder[:3]
    if werke_heute and r.random() < .7:
        bilder.insert(r.randrange(len(bilder) + 1), "werk:%d" % r.choice(werke_heute))
    anklang = [b for t in ereignisse for wort, b in _ANKLANG if wort in t.lower()]
    r.shuffle(anklang)
    for b in anklang + r.sample(TRAUMBILDER, 4):
        if len(bilder) >= 3:
            break
        if b not in bilder:
            bilder.append(b)
    return bilder[:4]


# ---------- Langzeitgedächtnis ----------

RUECKBLICK_NAECHTE = 3      # so viele Nächte liegen mindestens zwischen zwei Rückblicken
RUECKBLICK_ABSTAND = 3      # so viele Tage alt müssen Einträge sein, damit es zurückschaut


def stand(welt):
    """Ein kleiner Schnappschuss davon, wer das Wesen gerade ist. Wird mit jedem Rückblick aufgehoben."""
    w, d = welt.w, welt.d
    g = sorted(((v["wert"], a) for a, v in w["bauchgefuehl"].items() if v["n"] >= 2), reverse=True)
    return {"tag": welt.tag, "werke": sum(1 for o in d["werke"] if welt.erbauer(o) in (None, w)), "name": w["name"],
            "koerper": {m: v for m, v in w["koerper"].items() if MERKMALE.get(m)},
            "mag": [a for v, a in g if v > 1.5][:3], "laune": int(w["laune"]),
            "neigungen": neigungen(welt)[0][:4],
            "erkenntnisse": len(w["erkenntnisse"]),
            "koennen": {k: welt.stufe(k) for k in w["koennen"] if welt.stufe(k) > 0}}


def rueckblick_faellig(welt):
    w = welt.w
    letzter = w["rueckblicke"][-1]["tag"] if w.get("rueckblicke") else 1
    alt = [e for e in welt.d["tagebuch"] if e["art"] in ("tag", "geburt") and e["tag"] <= welt.tag - RUECKBLICK_ABSTAND]
    if welt.tag - letzter >= RUECKBLICK_NAECHTE and alt:
        return True
    # Viel Wichtiges erlebt: schon früher zurückschauen, aber höchstens einmal pro Nacht
    return w.get("wichtig_summe", 0) >= RUECKBLICK_WICHTIG and welt.tag > letzter and len(w.get("erinnerungen", [])) >= 3


def vergleich(damals, jetzt):
    """Was sich zwischen zwei Schnappschüssen verändert hat, in einfachen Sätzen."""
    z = []
    if damals["werke"] != jetzt["werke"]:
        z.append(T("Damals standen %d Werke von dir auf der Insel, jetzt %d.") % (damals["werke"], jetzt["werke"]))
    if damals.get("name") != jetzt["name"] and jetzt["name"]:
        z.append(T("Damals hattest du %s, jetzt heisst du %s.") % (
            T("den Namen ") + damals["name"] if damals.get("name") else T("noch keinen Namen"), jetzt["name"]))
    anders = [T("%s %s statt %s") % (W(m, sprache.MERKMALE), W(v, sprache.FORMEN), W(damals["koerper"].get(m), sprache.FORMEN))
              for m, v in jetzt["koerper"].items() if damals.get("koerper", {}).get(m) not in (None, v)]
    if anders:
        z.append(T("Dein Körper hat sich verändert: ") + ", ".join(anders) + ".")
    if damals.get("mag") != jetzt["mag"]:
        z.append(T("Damals mochtest du %s, jetzt %s.") % (", ".join(tun(a) for a in damals.get("mag") or []) or T("noch nichts Bestimmtes"),
                                                         ", ".join(tun(a) for a in jetzt["mag"]) or T("nichts Bestimmtes")))
    neu = [k for k, s in jetzt["koennen"].items() if s > damals.get("koennen", {}).get(k, 0)]
    if neu:
        z.append(T("Darin bist du geübter geworden: ") + ", ".join(tun(k) for k in neu) + ".")
    return z


def rueckblick_stoff(welt):
    """Ausgewählte alte Tagebucheinträge, frühere Rückblicke und was sich messbar verändert hat."""
    w = welt.w
    alt = [e for e in welt.d["tagebuch"] if e["art"] in ("tag", "geburt") and e["tag"] <= welt.tag - RUECKBLICK_ABSTAND]
    if len(alt) > 5:      # der älteste, dann gleichmässig verteilt bis zum jüngsten der alten
        alt = [alt[round(i * (len(alt) - 1) / 4.0)] for i in range(5)]
    z = ([T("Aus deinem Tagebuch von früher:")] + [T("- Tag %d: %s%s") % (e["tag"], kurz(e["text"], 300), "") for e in alt]) if alt else []
    wichtig = sorted(w.get("erinnerungen", []), key=lambda e: -e["wichtig"])[:5]
    if wichtig:
        z.append(T("Deine wichtigsten Erinnerungen:"))
        z += [T("- Tag %d: %s%s") % (e["tag"], e["text"], "") for e in sorted(wichtig, key=lambda e: e["tag"])]
    frueher = w.get("rueckblicke", [])[-2:]
    if frueher:
        z.append(T("Was du bei früheren Rückblicken gemerkt hast:"))
        z += [T("- Tag %d: %s%s") % (r["tag"], r["text"], "") for r in frueher]
    damals = frueher[-1]["stand"] if frueher else None
    if damals:
        v = vergleich(damals, stand(welt))
        z.append(T("Seit Tag %d hat sich das verändert: %s") % (damals["tag"], " ".join(v) if v else T("kaum etwas.")))
    return "\n".join(z)


def instinkt_rueckblick(welt):
    w = welt.w
    frueher = w.get("rueckblicke", [])
    jetzt = stand(welt)
    if frueher:
        v = vergleich(frueher[-1]["stand"], jetzt)
        seit = welt.tag - frueher[-1]["tag"]
    else:
        v = [T("Am Anfang war hier nichts von mir, jetzt stehen %d Werke da.") % jetzt["werke"]] if jetzt["werke"] else []
        seit = welt.tag - 1
    if en():
        v = [re.sub(r"\bYour\b", "My", re.sub(r"\byour\b", "my", s.replace("Back then", "%d days ago" % seit, 1)
             .replace("of yours", "of mine").replace("you are", "I am").replace("you had", "I had")
             .replace("you liked", "I liked").replace("You have", "I have").replace("you have", "I have"))) for s in v]
    else:
        v = [s.replace("Damals", "Vor %d Tagen" % seit, 1).replace("du ", "ich ").replace("dein", "mein")
             .replace("Dein", "Mein").replace("von dir", "von mir").replace("heisst ich", "heisse ich")
             .replace("hattest ich", "hatte ich").replace("mochtest ich", "mochte ich").replace("bist ich", "bin ich")
             for s in v]
    return " ".join(v[:3]) or T("Ich schaue zurück und finde mich fast gleich. Vielleicht verändert man sich langsamer, als man denkt.")


# ---------- Instinkt: Leben ohne LLM ----------

NAMEN = ["der schiefe Turm", "Windfang", "Platz für später", "das Ding am Hang", "kleine Hütte", "Ausguck",
         "Steinhaufen mit Absicht", "Tor nach nirgends", "die Bank", "Nest", "Wegzeichen", "das Krumme"]


def instinkt(welt, r=random):
    w, d, inv = welt.w, welt.d, welt.w["inventar"]
    zug = lambda k: (w["eigenschaften"][k] - 50) / 50.0
    best, wahl = -99, "ruhen"
    feind = next((o for o in welt.andere() if abs(o["x"] - w["x"]) < 90 and
                  w.get("beziehungen", {}).get(o["wid"], {}).get("zuneigung", 0) < -40), None)
    gescheitert = {}
    for f in w.get("fehlschlaege", []):
        if d["minuten"] - f.get("min", -9999) < 360:
            gescheitert[f["aktion"]] = gescheitert.get(f["aktion"], 0) + 1.5 * min(3, f.get("serie", 1))
    for a in welt.moeglich():
        if a in NUR_GEIST:
            continue
        p = r.gauss(0, 1.3) + sum(zug(k) * f * 1.5 for k, f in PASSUNG.get(a, {}).items())
        g = w["bauchgefuehl"].get(a)
        p += max(-2, min(2, g["wert"] * .3)) if g else .5 + zug("neugier") * .4   # Gelerntes zählt
        p -= w["letzte"][-5:].count(a) * 1.2
        p -= gescheitert.get(a, 0)      # was eben nicht ging, lockt weniger
        b = w.get("beduerfnisse", {}).get("tun:" + a)
        if b:
            p += b["drang"] / 30.0
        if a in ("schwimmen", "tauchen") and w["energie"] < 30:
            p -= 3      # müde ins Wasser zieht es kaum jemanden
        if a in w.get("eigene", {}):    # eine Erfindung, für die etwas fehlt, lockt kaum
            wk = w["eigene"][a].get("wirkung") or {}
            klein = {x.lower() for x in w["dinge"]}
            if any(inv.get(s, 0) < n and s.lower() not in klein for s, n in (wk.get("braucht") or {}).items()):
                p -= 4
        if a == "essen":
            p += (55 - w["satt"]) / 10.0
        if a == "schlafen":
            p += (30 - w["energie"]) / 8.0 + (9 if welt.nacht() else -2)
        if a == "sammeln":
            p += 2.5 if w["satt"] < 45 and not inv.get("beere") else 1.0 if welt.baumaterial() < 8 else -.8
            if w["satt"] < 20 and not inv.get("beere") and not inv.get("pilz"):
                p += 3      # der Hunger treibt
        if a == "untersuchen":
            p += 2
        if a == "bauen":
            p += min(2, welt.baumaterial() / 8.0 - .6)
        if a == "zettel":
            p += 2.5 if w["gehoert"] else -2.5
        if a in ("benennen", "umbauen", "verwandeln"):
            p -= 1.5
        if a in ("schwimmen", "tauchen") and w["energie"] < 35:
            p -= 4          # erschöpft zieht es niemanden ins Wasser
        if a in SOZIAL or (a == "spielen" and welt.andere()):
            p += sozial_drang(welt, a)
        if a == "gehen" and feind:
            p += 2.5
        if a == "feuer":
            p += 1 if welt.nacht() else -1
            p -= 2 if d["wetter"]["naesse"] > .6 and welt.weiss("nasses holz", "wet wood") else 0
        if p > best:
            best, wahl = p, a
    e = {"aktion": wahl, "ziel": "", "was": "", "text": "", "vorhaben": w["vorhaben"], "gedanke": "",
         "gefuehl": T("ruhig") if w["laune"] > 50 else T("unruhig")}
    gedanken = {"gehen": "Mal schauen, was dort ist.", "ruhen": "Jetzt gerade nichts.",
                "betrachten": "Das war vorher nicht so.", "spielen": "Hopp.", "schlafen": "Müde.",
                "essen": "Hunger.", "abreissen": "Das muss weg.", "untersuchen": "Was ist das?",
                "graben": "Da unten ist bestimmt etwas.", "pflanzen": "Hier fehlt etwas Grünes."}
    e["gedanke"] = T(gedanken.get(wahl, "Ich habe eine Idee."))
    flutwissen = welt.weiss("flut", "wasser steht", "tide", "water stands", "water is high")
    frei = r.uniform(440 if flutwissen else 290, 1030)
    if w["energie"] < 40 and welt.tiefe(frei) > 8:      # müde will niemand ins tiefe Wasser
        frei = r.uniform(440, 1030)
    orte = dict(ORTE, **d.get("orte", {}))
    fehlt = [(v["drang"], k[4:]) for k, v in w.get("beduerfnisse", {}).items()
             if k.startswith("ort:") and k[4:] in orte and v["drang"] > 55
             and not (w["energie"] < 40 and welt.tiefe(orte[k[4:]]) > 8)]      # müde nicht ins tiefe Wasser
    if welt.tiefe(w["x"]) > 4 and w["energie"] < 40 and wahl not in ("schwimmen", "tauchen"):
        land = [x for x in range(int(GEH_MIN), int(GEH_MAX), 6) if welt.tiefe(x) < -4]
        if land:       # müde im Wasser: zuerst ans Ufer
            e.update(aktion="gehen", ziel=str(min(land, key=lambda x: abs(x - w["x"]))),
                     gedanke=T("Ich bin müde, ich muss aus dem Wasser."))
            return e
    gz = [(rb["gezeigt"], rb) for rb in w.get("beziehungen", {}).values() if rb.get("gezeigt") and
          d["minuten"] - rb["gezeigt"]["min"] < 60 and rb["zuneigung"] > -10 and abs(rb["gezeigt"]["x"] - w["x"]) > 30]
    if gz and wahl in ("gehen", "ruhen", "spielen", "betrachten") and r.random() < .6 and \
            not (w["energie"] < 40 and welt.tiefe(gz[-1][0]["x"]) > 8):
        g, rb = gz[-1]
        rb.pop("gezeigt")
        e.update(aktion="gehen", ziel=str(g["x"]), gedanke=T("%s will mir etwas zeigen.") % rb["name"])
        return e
    if fehlt and wahl in ("gehen", "ruhen", "spielen", "betrachten") and r.random() < .7:
        ort = max(fehlt)[1]
        wahl = "gehen"
        e.update(aktion="gehen", ziel=str(int(orte[ort] + r.uniform(-30, 30))),
                 gedanke=T("Mir fehlt %s.") % neigung_wort("ort:" + ort))
        return e
    if wahl == "gehen" and feind:       # weg von dem, den es nicht leiden kann
        weg = 1 if w["x"] >= feind["x"] else -1
        e.update(ziel=str(int(max(300, min(1040, w["x"] + weg * r.uniform(200, 400))))),
                 gedanke=T("Weg von %s.") % welt.rufname(feind))
        return e
    if wahl == "tauchen":       # wer es noch nicht gut kann, übt dort, wo es nicht so tief ist
        e["ziel"] = r.choice(["links", "rechts"]) + (" seicht" if welt.stufe("tauchen") < 2 else " tief")
    if wahl == "sammeln":
        leer = {s for s in ("holz", "stein", "faser", "muschel", "sand", "samen", "pilz", "beere")
                for f in w.get("fehlschlaege", []) if f["aktion"] == "sammeln" and (s in f["grund"].lower() or W(s) in f["grund"].lower())
                and d["minuten"] - f.get("min", -9999) < 360}
        e["was"] = "beere" if w["satt"] < 45 and not inv.get("beere") else r.choice(
            [s for s in ["holz", "holz", "stein", "faser", "muschel", "sand", "samen", "pilz", "beere"] if s not in leer]
            or ["holz"])
        if e["was"] == "beere":     # Hunger: dorthin, wo gerade wirklich etwas reif ist
            reif = lambda art: any(n["art"] == art and n["vorrat"] > 0 and n["g"] > REIF_ESSEN for n in d["natur"])
            if not reif("busch") and reif("pilz"):
                e["was"] = "pilz"
        e["gedanke"] = T("%s kann man immer brauchen.") % N(e["was"]).capitalize()
    elif wahl == "bauen":
        oben = [o for o in d["werke"] if o["b"] > 14]
        if oben and r.random() < .3:
            e["ziel"] = "#%d" % r.choice(oben)["id"]
        else:
            e["ziel"] = str(int(frei))
        namen = [T(n) for n in NAMEN]
        e["was"] = r.choice([n for n in namen if n not in {o["name"] for o in d["werke"]}] or namen)
    elif wahl in ("umbauen", "abreissen") or (wahl == "betrachten" and d["werke"]):
        ziele = [o["id"] for o in d["werke"]]
        if wahl == "abreissen":
            ziele += [n["id"] for n in d["natur"] if n["art"] in ("baum", "stein") and n["g"] > .6][:3]
        if ziele:
            e["ziel"] = "#%d" % r.choice(ziele)
    elif wahl in ("gehen", "graben", "aufschuetten", "pflanzen", "feuer", "aufstellen"):
        e["ziel"] = str(int(frei))
        if wahl == "aufstellen" and w["dinge"]:
            e["was"] = r.choice(w["dinge"])
    elif wahl == "experimentieren":
        s = [k for k, n in inv.items() for _ in range(min(n, 2))]
        if len(s) > 1:
            e["was"] = "+".join(r.sample(s, 2))
    elif wahl == "zettel":
        e["text"] = T(r.choice(["Ich habe dich gehört.", "Hier ist es gut. Meistens.", "Was bist du?",
                                "Das Meer war heute laut.", "Ich baue etwas. Sag nichts."]))
    elif wahl == "benennen":
        if not w["name"]:
            e.update(ziel="ich", text="".join(r.choice(["mo", "ki", "ru", "la", "fe", "no", "ti", "ba"])
                                                for _ in range(2)).capitalize())
        else:
            e.update(ziel=str(int(w["x"])), text=T(r.choice(["Krummeck", "Stillplatz", "Windloch", "Mooskante"])))
    elif wahl == "verwandeln":
        e["was"] = r.choice(list(MERKMALE))
    if wahl in SOZIAL or (wahl == "spielen" and welt.andere() and r.random() < .6):
        sozial_fuellen(welt, e, r)
    return e


def _partner(welt, a):
    """Wen es für diese Handlung am ehesten wählt, und wie es zu ihm steht."""
    w = welt.w
    andere = welt.andere()
    if a == "helfen":
        andere = [o for o in andere if o["aktion"] and o["aktion"]["art"] not in UNHILFREICH]
    if not andere:
        return None, None
    wert = lambda o: welt.bez(w, o)
    if a in ("aergern", "nehmen"):
        # wen es ärgert, sucht es nicht quer über die Insel: nur wer in Sichtweite ist
        andere = [o for o in andere if abs(o["x"] - w["x"]) < 350]
        if not andere:
            return None, None
        o = max(andere, key=lambda o: wert(o)["aerger"] - wert(o)["zuneigung"] * .3)
    elif a == "reden":
        o = max(andere, key=lambda o: (bool(wert(o).get("neu")), wert(o)["zuneigung"] - abs(o["x"] - w["x"]) / 50))
    elif a == "geben":      # wer um etwas gebeten hat, zuerst
        o = max(andere, key=lambda o: (_bitte_erfuellbar(w, wert(o)), wert(o)["zuneigung"] - abs(o["x"] - w["x"]) / 60))
    elif a == "zeigen":
        andere = [o for o in andere if abs(o["x"] - w["x"]) < 350 and o["zustand"] == "wach"]
        if not andere:
            return None, None
        o = max(andere, key=lambda o: wert(o)["zuneigung"])
    else:
        o = max(andere, key=lambda o: wert(o)["zuneigung"] - abs(o["x"] - w["x"]) / 60)
    return o, wert(o)


def _bitte_erfuellbar(w, r):
    b = r.get("bitte")
    return bool(b and ((b["ding"] and b["ding"] in w["dinge"]) or (b["stoff"] and w["inventar"].get(b["stoff"], 0) >= b["menge"])))


def sozial_drang(welt, a):
    """Wie sehr es den Instinkt gerade zu einem anderen Wesen zieht."""
    w = welt.w
    o, r = _partner(welt, a)
    if not o:
        return -5
    gesellig = (w["eigenschaften"]["geselligkeit"] - 50) / 50.0
    einsam = w.get("einsamkeit", 0) / 30.0 - .8 * sum(1 for x in w["letzte"][-8:] if x in SOZIAL)   # genug Gesellschaft gehabt
    if a == "reden":
        reue = min(2, r.get("tat_weh", 0)) * (w["eigenschaften"]["schwermut"] + w["eigenschaften"]["geselligkeit"]) / 100.0
        return einsam + gesellig + (3 if r.get("neu") else 0) + (1 if r.get("vorschlag") else 0) - .5 + (
            reue if r["aerger"] < 30 else 0)
    if a == "helfen":
        return r["zuneigung"] / 25.0 + (3 if r.get("versprochen") else 0) - 1 + min(0, einsam)
    if a == "geben":
        essen = w["inventar"].get("beere", 0) + w["inventar"].get("pilz", 0)
        teilen = 3 if o["satt"] < 25 and essen and w["satt"] > 30 and r["zuneigung"] > -20 else 0
        bitte = 2.5 if _bitte_erfuellbar(w, r) and r["zuneigung"] > -10 else 0
        return r["zuneigung"] / 30.0 - 1.5 + min(0, einsam) + teilen + bitte
    if a == "bitten":      # wer hungert und nichts hat, fragt lieber, als zu stehlen
        not_ = 3.5 if w["satt"] < 25 and not (w["inventar"].get("beere") or w["inventar"].get("pilz")) and (
            o["inventar"].get("beere") or o["inventar"].get("pilz")) else 0
        return not_ + r["zuneigung"] / 50.0 - 2.5
    if a == "zeigen":      # etwas Eigenes eben fertig: herzeigen
        frisch = ("bauen" in w["letzte"][-2:] or "aufstellen" in w["letzte"][-2:]) and "zeigen" not in w["letzte"][-8:]
        return (1 if frisch else -3) + r["zuneigung"] / 50.0
    if a == "kuscheln":
        return einsam * .8 + r["zuneigung"] / 30.0 + (1.5 if o["laune"] < 35 else 0) - 2
    if a == "aergern":
        # Streit nutzt sich ab: wer eben schon geärgert hat, hat bald genug davon
        satt = 1.2 * sum(1 for x in w["letzte"][-12:] if x == "aergern")
        return min(2.5, r["aerger"] / 25.0 - r["zuneigung"] / 40.0) * (w["eigenschaften"]["zerstoerungslust"] / 100.0 + .3) - 1.2 - satt
    if a == "nehmen":
        not_ = 3 if w["satt"] < 15 and (o["inventar"].get("beere") or o["inventar"].get("pilz")) else 0
        return min(1.0, r["aerger"] / 30.0 - r["zuneigung"] / 30.0) - 2.5 + not_
    if a == "spielen":
        return r["zuneigung"] / 35.0 + gesellig * .5 + min(0, einsam)
    return 0


def sozial_fuellen(welt, e, r=random):
    """Ziel und Worte für eine Handlung mit einem anderen Wesen, ohne Gehirn."""
    w, a = welt.w, e["aktion"]
    o, b = _partner(welt, a)
    if not o:
        return
    du = welt.rufname(o)
    e["ziel"] = du
    freundlich = b["zuneigung"] > -10 and b["aerger"] < 40
    e["ton"] = "freundlich" if freundlich else "wuetend"
    if a == "reden":
        frage = b.get("vorschlag")
        if b.get("tat_weh", 0) >= 1 and b["aerger"] < 30 and r.random() < .6:
            e["text"], e["ton"] = T(r.choice(["Tut mir leid.", "Entschuldigung. Das war gemein von mir."])), "traurig"
        elif frage and r.random() < .8:
            e["text"] = T(r.choice(["Ja, gern!", "Okay, mach ich."]) if b["zuneigung"] > 0 else "Nein, lieber nicht.")
        elif not freundlich:
            e["text"] = T(r.choice(["Lass mich in Ruhe!", "Du nervst.", "Geh weg."]))
        elif w["erkenntnisse"] and r.random() < .35:
            e["text"] = T("Weisst du was? ") + re.sub(r"^((Von|From) [^:]{1,30}: )+", "", r.choice(w["erkenntnisse"])["text"])
        elif w.get("eigene") and r.random() < .25:
            v = r.choice(list(w["eigene"].values()))
            e["text"] = T("Ich kann «%s»: %s") % (v["name"], v["beschreibung"])
        else:
            e["text"] = r.choice([T("Hallo, %s!") % du, T("Wie geht es dir?"), T("Lass uns zusammen etwas bauen."),
                                  T("Schau mal, das Meer."), T("Was machst du da?"),
                                  T("Ich mag dich.") if b["zuneigung"] > 40 else T("Schön, dass du da bist.")])
        gesagt = {g["text"] for g in b.get("gespraech", [])[-6:] if g["von"] == welt.rufname(w)}
        if e["text"] in gesagt:     # nicht dasselbe zweimal sagen
            frisch = [t for t in [T("Hallo, %s!") % du] + [T(x) for x in [
                "Wie geht es dir?", "Was machst du da?", "Schau mal, das Meer.",
                "Hast du Hunger?", "Was hast du heute gemacht?", "Wollen wir etwas zusammen machen?",
                "Mir ist langweilig.", "Hörst du den Wind?"]] if t not in gesagt]
            e["text"] = r.choice(frisch) if frisch else "..."
        e["gedanke"] = T("Ich sage %s etwas.") % du
    elif a == "geben" and _bitte_erfuellbar(w, b):
        bt = b["bitte"]
        e["was"] = bt["ding"] or bt["stoff"]
        e["text"] = str(bt["menge"])
        e["gedanke"] = T("%s hat mich darum gebeten.") % du
    elif a == "bitten":
        essen = [s for s in ("beere", "pilz") if o["inventar"].get(s)]
        hat = essen or [s for s, n in o["inventar"].items() if n > 0] or o["dinge"]
        e["was"] = r.choice(hat) if hat else ""
        mein = [s for s, n in w["inventar"].items() if n > 1 and s not in essen]
        e["text"] = "1 %s" % r.choice(mein) if mein else ""
        e["gedanke"] = T("Vielleicht gibt mir %s etwas.") % du
    elif a == "zeigen":
        mein = [x for x in welt.d["werke"] if welt.erbauer(x) is w]
        e["was"] = "#%d" % mein[-1]["id"] if mein else ""
        e["gedanke"] = T("Das muss %s sehen.") % du
    elif a == "geben" and o["satt"] < 25 and (w["inventar"].get("beere") or w["inventar"].get("pilz")):
        e["was"] = "beere" if w["inventar"].get("beere") else "pilz"
        e["text"] = "1"
        e["gedanke"] = T("%s hat Hunger. Ich teile.") % du
    elif a == "geben":
        if w["dinge"] and r.random() < .4:
            e["was"] = r.choice(w["dinge"])
        else:
            hat = [s for s, n in w["inventar"].items() if n > 0]
            e["was"] = r.choice(hat) if hat else ""
            e["text"] = "1"
        e["gedanke"] = T("Das bekommt %s von mir.") % du
    elif a == "nehmen":
        if w["satt"] < 15 and (o["inventar"].get("beere") or o["inventar"].get("pilz")):
            e["was"] = "beere" if o["inventar"].get("beere") else "pilz"
            e["gedanke"] = T("Ich habe solchen Hunger.")
        else:
            e["was"] = r.choice(o["dinge"]) if o["dinge"] else ""
            e["gedanke"] = T("Das will ich haben.")
    elif a == "aergern":
        e["text"] = T(r.choice(["schubst", "streckt die Zunge raus", "faucht", "zupft am Ohr"]))
        e["ton"] = "frech" if freundlich else "wuetend"
        e["gedanke"] = T("Mal sehen, was %s macht.") % du
    elif a == "kuscheln":
        e["gedanke"] = T("Ich will bei %s sein.") % du
    elif a == "helfen":
        e["gedanke"] = T("Ich helfe %s.") % du
    elif a == "spielen":
        e["text"] = T(r.choice(["Fangen", "Verstecken", "Steine werfen", "um die Wette rennen"]))
        e["gedanke"] = T("Spielst du mit, %s?") % du


def instinkt_traum(welt):
    heute = [e for e in welt.d["ereignisse"] if e["tag"] >= welt.tag - 1]
    for e in heute:
        if e.get("lehre"):
            welt.lerne(e["lehre"])
    wichtig = [e["text"] for e in heute if any(s in e["text"] for s in ("gebaut", "geworden", "gefunden", "geholt",
                                                                      "Sturm", "zerstört", "Zettel", "built", "became",
                                                                      "found", "took", "storm", "Storm", "destroyed", "note"))]
    if en():
        ich = [re.sub(r"\byou\b", "me", re.sub(r"\byour\b", "my", re.sub(r"\bYour\b", "My", re.sub(
            r"\bYou\b", "I", re.sub(r" \(#\d+\)", "", t))))).replace("I has", "I have") for t in wichtig[-4:]]
    else:
        ich = [re.sub(r" \(#\d+\)", "", t).replace("Du hast", "Ich habe").replace("Dein ", "Mein ").replace("dich", "mich") for t in wichtig[-4:]]
    t = {"tagebuch": " ".join(ich) or T("Ein stiller Tag.")}
    # Ohne Gehirn: Ein Wunsch wächst aus einem Bedürfnis und vergeht mit ihm
    w = welt.w
    offen = [x for x in w.get("wuensche", []) if x["stand"] == "offen"]
    t["wunsch_aufgegeben"] = [x["text"] for x in offen if x.get("aus") and x["aus"] not in w.get("beduerfnisse", {})]
    frei = [k for k in w.get("beduerfnisse", {}) if not any(x.get("aus") == k for x in offen)]
    if frei and len(offen) < 2 and random.random() < .15:
        k = random.choice(frei)
        wort = neigung_wort(k)
        if en():
            t["wunsch"], t["wunsch_aus"] = ("More " + wort + "." if wort.startswith("time ") else "More often: " + wort + "."), k
        else:
            t["wunsch"], t["wunsch_aus"] = ("Mehr " + wort + "." if wort.startswith("Zeit ") else "Öfter " + wort + "."), k
    return t


# ---------- Gedächtnis: Wichtiges bleibt, Ähnliches verdichtet sich, Unwichtiges verblasst ----------
# Angelehnt an «Generative Agents» (Park et al. 2023): Jede Erinnerung hat eine Wichtigkeit von 1 bis 10.
# Erinnert wird, was wichtig, frisch und zur Lage passend ist. Was lange nicht gebraucht wird, verblasst.

GEDAECHTNIS_MAX = 80        # mehr Erinnerungen behält es nicht, die schwächsten gehen zuerst
AEHNLICH = .5               # ab dieser Wortähnlichkeit gelten zwei Erinnerungen als dieselbe
RUECKBLICK_WICHTIG = 25     # so viel Aussergewöhnliches (Punkte über Note 5) löst früher einen Rückblick aus


def _worte(t):
    return set(re.findall(r"\w{4,}", t.lower()))


def _aehnlich(a, b):
    a, b = _worte(a), _worte(b)
    return len(a & b) / float(len(a | b)) if a and b else 0.0


def kraft(e, tag):
    """Wie lebendig eine Erinnerung noch ist. Wichtiges und oft Erinnertes verblasst langsamer."""
    ruhe = tag - e["tag"]
    halbwert = 2 + e["wichtig"] * 1.5 + min(e.get("n", 0), 8) * .8 + (999 if e["wichtig"] >= 9.5 else 0)
    return e["wichtig"] * .5 ** (max(0, ruhe) / halbwert)


def merken(welt, eintraege):
    """Neue Erinnerungen aufnehmen: (Text, Note). Ähnliches wird nicht doppelt gemerkt, sondern verstärkt."""
    w = welt.w
    mem = w.setdefault("erinnerungen", [])
    summe = 0
    for text, note in eintraege:
        text, note = kurz(text, 220), max(1, min(10, int(note)))
        if len(text) < 6:
            continue
        summe += max(0, note - 5)
        gleich = max(mem, key=lambda e: _aehnlich(e["text"], text), default=None)
        if gleich and _aehnlich(gleich["text"], text) >= AEHNLICH:
            gleich["mal"] = gleich.get("mal", 1) + 1
            # Wiederholtes prägt sich ein, aber immer weniger
            gleich["wichtig"] = min(10, max(gleich["wichtig"], note) + .5 / gleich["mal"])
            gleich["tag"] = welt.tag
        else:
            mem.append({"tag": welt.tag, "text": text, "wichtig": note, "mal": 1, "n": 0})
    w["wichtig_summe"] = w.get("wichtig_summe", 0) + summe


def merken_instinkt(welt):
    """Ohne LLM: die wichtigsten Erlebnisse des Tages nach den Noten der Welt."""
    heute = [e for e in welt.d["ereignisse"] if e["tag"] >= welt.tag - 1 and e.get("wichtig", 2) >= 4]
    beste, gesehen = [], set()
    for e in sorted(heute, key=lambda e: -e.get("wichtig", 2)):
        t = re.sub(r" \(#\d+\)", "", e["text"])
        if t not in gesehen:
            gesehen.add(t)
            beste.append((t, e.get("wichtig", 2)))
    return beste[:5]


def verdichtbar(welt):
    """Eine Gruppe ähnlicher Erinnerungen, die das LLM heute Nacht zu einer zusammenfassen darf."""
    mem = welt.w.get("erinnerungen", [])
    for i, a in enumerate(mem):
        gruppe = [b for b in mem[i + 1:] if .25 <= _aehnlich(a["text"], b["text"])]
        if gruppe:
            return [a] + gruppe[:3]
    return []


def verdichten(welt, gruppe, text):
    """Ersetzt eine Gruppe durch eine einzige, dichtere Erinnerung."""
    mem = welt.w.get("erinnerungen", [])
    gruppe = [e for e in gruppe if e in mem]
    text = kurz(text, 220)
    if len(gruppe) < 2 or len(text) < 6:
        return False
    for e in gruppe:
        mem.remove(e)
    mem.append({"tag": max(e["tag"] for e in gruppe), "text": text, "n": max(e.get("n", 0) for e in gruppe),
                "wichtig": min(10, max(e["wichtig"] for e in gruppe) + 1), "mal": sum(e.get("mal", 1) for e in gruppe),
                "verdichtet": True})
    return True


def vergessen(welt):
    """Gleiches zusammenlegen, Verblasstes vergessen. Das Tagebuch bleibt davon unberührt."""
    w, tag = welt.w, welt.tag
    mem = w.get("erinnerungen", [])
    i = 0
    while i < len(mem):
        for b in mem[i + 1:]:
            if _aehnlich(mem[i]["text"], b["text"]) >= AEHNLICH:
                a = mem[i]
                a.update(wichtig=min(10, max(a["wichtig"], b["wichtig"]) + .5 / (a.get("mal", 1) + 1)),
                         mal=a.get("mal", 1) + b.get("mal", 1),
                         tag=max(a["tag"], b["tag"]), n=max(a.get("n", 0), b.get("n", 0)))
                mem.remove(b)
                break
        else:
            i += 1
    # Gleiches Muster, andere Namen («…»): zu einer Erinnerung verdichten
    namen_re = r"«[^»]+»(?:(?:, | und | and )«[^»]+»)*"
    muster = {}
    for e in list(mem):
        if not re.search(namen_re, e["text"]):
            continue
        m = re.sub(namen_re, "«»", e["text"])
        if m in muster:
            a = muster[m]
            alle = list(dict.fromkeys(re.findall(r"«[^»]+»", a["text"]) + re.findall(r"«[^»]+»", e["text"])))[-4:]
            liste = alle[0] if len(alle) == 1 else ", ".join(alle[:-1]) + T(" und ") + alle[-1]
            a.update(text=kurz(m.replace("«»", liste, 1), 220), mal=a.get("mal", 1) + e.get("mal", 1),
                     wichtig=min(10, max(a["wichtig"], e["wichtig"]) + .3), tag=max(a["tag"], e["tag"]),
                     n=max(a.get("n", 0), e.get("n", 0)), verdichtet=True)
            mem.remove(e)
        else:
            muster[m] = e
    bleibt = [e for e in mem if kraft(e, tag) >= 1 or tag - e["tag"] < 3]
    bleibt.sort(key=lambda e: -kraft(e, tag))
    weg = len(mem) - len(bleibt[:GEDAECHTNIS_MAX])
    w["erinnerungen"] = sorted(bleibt[:GEDAECHTNIS_MAX], key=lambda e: e["tag"])
    w["vergessen"] = w.get("vergessen", 0) + weg
    return weg


def erinnere(welt, anzahl=3, auffrischen=True):
    """Was ihm gerade einfällt: wichtig, frisch und passend zur Lage (wie bei Generative Agents)."""
    w, d, tag = welt.w, welt.d, welt.tag
    mem = w.get("erinnerungen", [])
    if not mem:
        return []
    lage_worte = _worte(" ".join([e["text"] for e in d["ereignisse"][-7:]] + [g["text"] for g in w["gehoert"]] +
                                 [w["vorhaben"], d["wetter"]["art"], welt.besonderes_text()] +
                                 [n["art"] for n in d["natur"] if abs(n["x"] - w["x"]) < 120]))

    def wert(e):
        frisch = .9 ** max(0, tag - max(e["tag"], e.get("abgerufen", 0)))
        passend = len(_worte(e["text"]) & lage_worte) / float(len(_worte(e["text"])) or 1)
        return e["wichtig"] / 10.0 + frisch * .6 + passend * 1.5
    beste = sorted(mem, key=wert, reverse=True)[:anzahl]
    for e in (beste if auffrischen else []):      # Erinnern frischt auf, aber höchstens einmal pro Tag
        if e.get("abgerufen") != tag:
            e["abgerufen"] = tag
            e["n"] = e.get("n", 0) + 1
    return beste
