"""Gesellschaft: mehrere Wesen auf derselben Insel.

Jedes Wesen lebt für sich, mit eigenem Körper, eigenen Erinnerungen und eigenem Tagebuch.
Untereinander entstehen Beziehungen aus dem, was sie miteinander erleben: Zuneigung, Vertrauen,
Ärger, Vermissen, Eifersucht, Trauer. Nichts davon ist vorgegeben.

Technik: Die Welt kennt immer ein «aktives» Wesen (welt.w). Für jedes andere Wesen werden dessen
eigene Listen (Ereignisse, Tagebuch, letzter Traum) kurz an die Stelle des Hauptwesens gesetzt.
So gelten alle Regeln der Welt für jedes Wesen gleich, ohne dass sie doppelt geschrieben sind.
"""
import re
from contextlib import contextmanager

import sprache
from sprache import T, W, N, ID, en

PERSOENLICH = ("ereignisse", "tagebuch", "letzter_traum")

SOZIAL = {
    "reden": "mit einem anderen Wesen sprechen: erzählen, fragen, eine Idee oder Erfindung teilen, etwas vorschlagen, "
             "dich absprechen, streiten oder dich versöhnen (ziel: sein Name, text: was du sagst)",
    "helfen": "einem anderen Wesen bei dem helfen, was es gerade tut, etwa beim Bauen (ziel: sein Name)",
    "geben": "einem anderen Wesen etwas schenken (ziel: sein Name, was: Stoff oder Ding, text: wie viel)",
    "nehmen": "einem anderen Wesen etwas wegnehmen, ob es will oder nicht (ziel: sein Name, was)",
    "kuscheln": "einem anderen Wesen nahe sein: dich anschmiegen, trösten, umarmen (ziel: sein Name)",
    "aergern": "ein anderes Wesen necken, schubsen oder anfauchen (ziel: sein Name, text: wie)",
    "bitten": "ein Wesen um etwas bitten, gern mit einem Tauschangebot (ziel: Name, was: worum, text: was du dafür gibst)",
    "zeigen": "einem Wesen oder allen etwas zeigen oder sie zu dir rufen (ziel: Name oder alle, was: #Nummer, Ort oder leer)",
}
# reden und zeigen gehen auch an alle (ziel: alle): wer in Hörweite und wach ist, hört es
HOERWEITE = {"reden": 130, "zeigen": 350}
WEICH = ("gehen", "ruhen", "betrachten", "spielen", "sammeln")      # dabei bleibt man kurz stehen, wenn jemand kommt
SOZIAL_PASSUNG = {"reden": {"geselligkeit": .8}, "helfen": {"geselligkeit": .5, "ordnungssinn": .3},
                  "geben": {"geselligkeit": .5}, "nehmen": {"zerstoerungslust": .6},
                  "kuscheln": {"geselligkeit": .7, "schwermut": .2}, "aergern": {"zerstoerungslust": .6, "verspieltheit": .4},
                  "bitten": {"geselligkeit": .4}, "zeigen": {"geselligkeit": .5, "neugier": .3}}
TOENE = {"liebevoll": 2, "freundlich": 1, "neutral": 0, "traurig": 0, "frech": -1, "wuetend": -2}
GUT = (r"\b(danke|lieb|mag dich|gern|schön|schoen|toll|super|freund|bitte|entschuldig|tut mir leid|verzeih|gut gemacht"
       r"|thank|love|like you|kind|great|lovely|friend|please|sorry|forgive|well done|nice)")
BOES = (r"\b(dumm|blöd|bloed|doof|hau ab|geh weg|lass mich|nerv|hasse|idiot|weg da|verschwinde|du bist schuld"
        r"|stupid|dumb|go away|leave me|annoying|hate|get lost|your fault|shut up)")
VORSCHLAG = (r"\b(lass uns|lasst uns|wollen wir|sollen wir|machen wir|bauen wir|gemeinsam|hilf mir|hilfst du|kannst du|magst du|komm mit"
             r"|let's|let us|shall we|should we|together|help me|will you help|can you|would you|come with)")
JA = r"\b(ja|gern|gerne|okay|ok|mach ich|abgemacht|klar|einverstanden|bin dabei|yes|sure|deal|of course|i'm in|gladly|alright)\b"
NEIN = r"\b(nein|nö|noe|keine lust|will nicht|lieber nicht|später|no|nope|don't want|rather not|later)\b"
ENTSCHULDIGUNG = r"entschuldig|tut mir leid|verzeih|sorry|apologi|forgive"
OHNE_NAMEN = ("ein Wesen ohne Namen", "das Wesen ohne Namen", "a creature without a name", "the nameless creature")
UNHILFREICH = ("gehen", "ruhen", "schlafen", "betrachten", "reden", "helfen", "geben", "nehmen", "kuscheln", "aergern",
               "spielen", "zettel", "sterben", "bleiben", "essen")
GEFUEHL_TEMPO = .45        # wie schnell Zuneigung und Vertrauen wachsen
NAH = 90           # so nah sind sich Wesen, die beieinander sind
SICHT = 350        # so weit sieht ein Wesen, was ein anderes tut


def _k(v, a=-100, b=100):
    return max(a, min(b, v))


class Gesellschaft:
    """Wird von Welt geerbt. Alles, was zwischen den Wesen geschieht."""

    # ---------- Wer lebt hier ----------

    def alle_wesen(self):
        """Das Hauptwesen und alle Gefährten, auch tote."""
        haupt = self._haupt_w if getattr(self, "_haupt_w", None) is not None else self.d["wesen"]
        return [haupt] + list(self.d.get("gefaehrten", []))

    def lebende(self):
        return [g for g in self.alle_wesen() if g["zustand"] != "tot"]

    def andere(self, g=None):
        g = g or self.w
        return [o for o in self.lebende() if o is not g]

    def wesen_von(self, wid):
        return next((g for g in self.alle_wesen() if g.get("wid") == wid), None)

    def rufname(self, g):
        return g.get("name") or T("das Wesen ohne Namen")

    def erbauer(self, o):
        """Wer ein Werk gebaut hat und noch lebt: über die feste Nummer, bei alten Werken über den Namen."""
        if o.get("von_wid"):
            return next((g for g in self.lebende() if g.get("wid") == o["von_wid"]), None)
        von = o.get("von")
        if not von:
            return None
        return next((g for g in self.lebende() if self.rufname(g) == von or
                     (not g.get("name") and von in OHNE_NAMEN)), None)

    def _wid_neu(self):
        n = self.d.get("naechste_wid", 2)
        self.d["naechste_wid"] = n + 1
        return "w%d" % n

    def _liste(self, g, k):
        """Die eigene Liste eines Wesens (Ereignisse, Tagebuch), egal welches gerade aktiv ist."""
        if g is self.w:
            return self.d.setdefault(k, [])
        if g is getattr(self, "_haupt_w", None):
            return self._haupt[k]
        return g.setdefault("eigen", {}).setdefault(k, [])

    @contextmanager
    def als(self, g):
        """Macht g für die Dauer des Blocks zum aktiven Wesen."""
        if g is self.d["wesen"] or g is None:
            yield
            return
        if getattr(self, "_haupt_w", None) is not None:      # schon getauscht: erst zurück
            raise RuntimeError("als() verschachtelt")
        self._haupt_w = self.d["wesen"]
        self._haupt = {k: self.d.get(k) for k in PERSOENLICH}
        eig = g.setdefault("eigen", {})
        eig.setdefault("ereignisse", [])
        eig.setdefault("tagebuch", [])
        self.d["wesen"] = g
        for k in PERSOENLICH:
            if eig.get(k) is None:
                self.d.pop(k, None)
            else:
                self.d[k] = eig[k]
        try:
            yield
        finally:
            for k in PERSOENLICH:
                if k in self.d:
                    eig[k] = self.d[k]
                else:
                    eig.pop(k, None)
            self.d["wesen"] = self._haupt_w
            for k, v in self._haupt.items():
                if v is None:
                    self.d.pop(k, None)
                else:
                    self.d[k] = v
            self._haupt_w = None
            self._haupt = None

    def erzaehle(self, g, text, lehre=None):
        """Ein Ereignis für ein bestimmtes Wesen, auch wenn gerade ein anderes aktiv ist."""
        with self._gezielt(g):
            self.ereignis(text, lehre)

    @contextmanager
    def _gezielt(self, g):
        """Kurz die Ereignisliste von g unterschieben (ohne das ganze Wesen zu tauschen)."""
        alt, alle, wer = self.d.get("ereignisse"), getattr(self, "_alle", False), getattr(self, "_gezielt_wer", None)
        self.d["ereignisse"] = self._liste(g, "ereignisse")
        self._alle = False
        self._gezielt_wer = self.rufname(g)
        try:
            yield
        finally:
            self.d["ereignisse"] = alt
            self._alle = alle
            self._gezielt_wer = wer

    def tagebuch_fuer(self, g, text, art="notiz"):
        if g is self.w:
            return self.schreibe(text, art)
        alt, wer = self.d.get("tagebuch"), getattr(self, "_gezielt_wer", None)
        self.d["tagebuch"] = self._liste(g, "tagebuch")
        self._gezielt_wer = self.rufname(g)
        try:
            self.schreibe(text, art)
        finally:
            self.d["tagebuch"] = alt
            self._gezielt_wer = wer

    # ---------- Ein neues Wesen kommt ----------

    def gefaehrte_dazu(self, name, zuege, beschreibung, farbwert):
        """Ein weiteres Wesen wird an den Strand gespült. Es kennt hier niemanden."""
        r = self.rnd
        g = self._neues_wesen(name, zuege, beschreibung, farbwert)
        g["wid"] = self._wid_neu()
        g["geburtstag"] = self.tag
        g["x"] = float(r.uniform(300, 380))
        g["eigen"] = {"ereignisse": [], "tagebuch": []}
        self.d.setdefault("gefaehrten", []).append(g)
        for o in self.andere(g):
            self.erzaehle(o, T("Am Strand liegt ein fremdes Wesen und blinzelt. Es ist neu auf der Insel."))
        allein = not self.andere(g)
        with self.als(g):
            if allein:
                self.ereignis(T("Du bist an einem Strand aufgewacht. Es ist still hier."))
                self.schreibe(T("Ich bin an einem fremden Strand aufgewacht."), "geburt")
            else:
                self.ereignis(T("Du bist an einem Strand aufgewacht. Du bist nicht allein auf dieser Insel."))
                self.schreibe(T("Ich bin an einem fremden Strand aufgewacht. Da ist noch jemand."), "geburt")
        self.version += 1
        self.speichern()
        return g

    def wesen_laden(self):
        """Felder, die ältere Spielstände noch nicht kennen."""
        d = self.d
        d["wesen"].setdefault("wid", "w1")
        d.setdefault("gefaehrten", [])
        for g in self.alle_wesen():
            g.setdefault("beziehungen", {})
            g.setdefault("einsamkeit", 0.0)
            for a in SOZIAL:
                g["vorlieben"].setdefault(a, round(self.rnd.uniform(-.2, .2), 2))

    # ---------- Beziehungen ----------

    def bez(self, a, b):
        """Was a über b fühlt und weiss. Wird beim ersten Mal angelegt."""
        alle = a.setdefault("beziehungen", {})
        r = alle.get(b["wid"])
        if r is None:
            r = alle[b["wid"]] = {"name": self.rufname(b), "zuneigung": 0.0, "vertrauen": 30.0, "aerger": 0.0,
                                   "vermissen": 0.0, "kennt_seit": self.tag, "zuletzt": self.d["minuten"],
                                   "zusammen_std": 0.0, "gespraech": [], "erlebt": [], "eindruck": ""}
        r["name"] = self.rufname(b)
        return r

    def fuehlt(self, a, b, zuneigung=0, vertrauen=0, aerger=0, erlebt=None):
        r = self.bez(a, b)
        # Je stärker ein Gefühl schon ist, desto weniger bewegt es ein einzelnes Erlebnis
        # und Beziehungen wachsen langsam, über Tage (GEFUEHL_TEMPO)
        z = r["zuneigung"]
        z += zuneigung * GEFUEHL_TEMPO * ((1 - z / 100.0) if zuneigung > 0 else (1 + z / 100.0))
        v = r["vertrauen"]
        v += vertrauen * GEFUEHL_TEMPO * ((1 - v / 100.0) if vertrauen > 0 else (.2 + v / 110.0))
        g = r["aerger"]
        g += aerger * ((.8 - g / 125.0) if aerger > 0 else 1)
        r["zuneigung"] = round(_k(z), 1)
        r["vertrauen"] = round(_k(v, 0, 100), 1)
        r["aerger"] = round(_k(g, 0, 100), 1)
        r["zuletzt"] = self.d["minuten"]
        if erlebt:
            r["erlebt"] = (r["erlebt"] + [{"tag": self.tag, "text": erlebt}])[-12:]
        return r

    def gefuehl_wort(self, r):
        """Ein paar Worte, wie es zu jemandem steht."""
        z, v, a = r["zuneigung"], r["vertrauen"], r["aerger"]
        teile = [T("du magst %s sehr" if z > 55 else "du magst %s" if z > 20 else
                   "du kannst %s nicht leiden" if z < -40 else "du magst %s nicht besonders" if z < -12 else
                   "du weisst noch nicht recht, was du von %s hältst") % r["name"]]
        if v > 70:
            teile.append(T("du vertraust %s") % r["name"])
        elif v < 15:
            teile.append(T("du traust %s nicht") % r["name"])
        if a > 50:
            teile.append(T("du bist wütend auf %s") % r["name"])
        elif a > 20:
            teile.append(T("du bist noch etwas verärgert"))
        if r.get("vermissen", 0) > 40:
            teile.append(T("du vermisst %s") % r["name"])
        return ", ".join(teile)

    # ---------- Welches Wesen ist gemeint ----------

    def wesen_gemeint(self, e):
        """Ein anderes lebendes Wesen, dessen Name in der Entscheidung vorkommt, sonst das einzige andere."""
        txt = " ".join(str(e.get(k) or "") for k in ("ziel", "was", "text")).lower()
        andere = self.andere()
        for o in sorted(andere, key=lambda o: -len(o.get("name") or "")):
            if o.get("name") and o["name"].lower() in txt:
                return o
        if len(andere) == 1:
            return andere[0]
        if andere:      # sonst das nächste
            return min(andere, key=lambda o: abs(o["x"] - self.w["x"]))
        return None

    # ---------- Handlungen beginnen ----------

    def partner_genannt(self, e):
        txt = " ".join(str(e.get(k) or "") for k in ("ziel", "was", "text")).lower()
        return any(o.get("name") and o["name"].lower() in txt for o in self.andere())

    def nachfolge_pruefen(self):
        """Ist das Hauptwesen tot, lebt aber ein Gefährte, wird dieser zum Hauptwesen (die App folgt ihm).
        Tote Gefährten kommen aus der Liste ins Gedächtnis der Insel."""
        d = self.d
        tote = [g for g in d.get("gefaehrten", []) if g["zustand"] == "tot"]
        for g in tote:
            d["gefaehrten"].remove(g)
        if d["wesen"]["zustand"] == "tot" and d.get("gefaehrten"):
            neu = min(d["gefaehrten"], key=lambda g: g.get("geburtstag", 1))
            d["gefaehrten"].remove(neu)
            eig = neu.pop("eigen", {})
            d["wesen"] = neu
            d["ereignisse"] = eig.get("ereignisse", [])
            d["tagebuch"] = eig.get("tagebuch", [])
            if eig.get("letzter_traum") is not None:
                d["letzter_traum"] = eig["letzter_traum"]
            else:
                d.pop("letzter_traum", None)
            d.pop("ei_bei", None)
            self.version += 1

    def sozial_moeglich(self):
        """Welche sozialen Handlungen es gerade gibt."""
        w = self.w
        andere = self.andere()
        if not andere:
            return {}
        m = dict(SOZIAL)
        hat = sum(w["inventar"].values()) + len(w["dinge"])
        if not hat:
            m.pop("geben")
        if not any(sum(o["inventar"].values()) + len(o["dinge"]) for o in andere):
            m.pop("nehmen")
            m.pop("bitten")
        if not any(o["aktion"] and o["aktion"]["art"] not in UNHILFREICH for o in andere):
            m.pop("helfen")
        return m

    def zuhoerer(self, a, x=None):
        """Wer gerade hören kann, was ein Wesen sagt oder ruft: wach und in Hörweite."""
        x = self.w["x"] if x is None else x
        return [o for o in self.andere() if o["zustand"] == "wach" and abs(o["x"] - x) <= HOERWEITE.get(a, NAH)]

    def sozial_beginne(self, a, e, akt):
        w = self.w
        alle = a in HOERWEITE and re.search(r"\b(alle|all\b|everyone|everybody)", str(e.get("ziel") or "").lower())
        if alle:
            hoeren = self.zuhoerer(a)
            o = min(hoeren, key=lambda o: abs(o["x"] - w["x"])) if hoeren else None
            if not o:
                self.grund = T("Niemand ist wach und nah genug, um dich zu hören.")
                return False
        else:
            o = self.wesen_gemeint(e)
        if not o:
            self.grund = T("Da ist niemand.")
            return False
        if a == "zeigen":       # zeigen und rufen geht aus der Ferne
            x, obj = self.ort(e.get("was") or "", w["x"])
            if not alle and abs(o["x"] - w["x"]) > HOERWEITE["zeigen"]:
                self.grund = T("%s ist zu weit weg, um dich zu hören.") % self.rufname(o)
                return False
            akt.update(mit=o["wid"], alle=bool(alle), x=w["x"], da=True, dauer=2.0, ton=self._ton(e, o),
                       ort=[round(x), obj["name"] if obj and obj.get("name") else W(obj["art"]) if obj else None])
            w["sagt"] = None
            return True
        for g in (self.zuhoerer(a) if alle else [o]):       # wer angesprochen wird, bleibt kurz stehen
            if g["zustand"] == "wach" and (not g["aktion"] or g["aktion"]["art"] in WEICH):
                g["innehalten"] = self.d["minuten"] + 15
        if self.tiefe(o["x"]) > 10 and a != "spielen":
            self.grund = T("%s ist draussen im tiefen Wasser.") % self.rufname(o)
            return False
        akt.update(mit=o["wid"], x=o["x"] - 12 * (1 if o["x"] > w["x"] else -1), obj=None,
                   dauer={"reden": 4.0, "helfen": 8.0, "geben": 3.0, "nehmen": 3.0,
                          "kuscheln": 8.0, "aergern": 3.0, "spielen": 10.0}.get(a, 5.0),
                   ton=self._ton(e, o), alle=bool(alle))
        if a == "reden" and not akt["text"]:
            self.grund = T("Was willst du %s sagen? (text)") % self.rufname(o)
            return False
        if a == "geben":
            ding, stoff = self._was_genau(e, w)
            if not ding and not stoff:
                self.grund = T("Was willst du %s geben? Nenne etwas, das du bei dir hast.") % self.rufname(o)
                return False
            akt.update(ding=ding, stoff=stoff, menge=self._menge(e, w, stoff))
        if a == "bitten":
            ding, stoff = self._was_genau(e, o)
            if not ding and not stoff:
                self.grund = T("%s hat das nicht. Bei %s siehst du: %s.") % (self.rufname(o), self.rufname(o), self._besitz_text(o))
                return False
            angebot = self._was_genau({"was": e.get("text"), "text": e.get("text")}, w)
            akt.update(ding=ding, stoff=stoff, menge=self._menge(e, o, stoff), angebot=list(angebot),
                       angebot_n=self._menge({"text": e.get("text")}, w, angebot[1]))
        if a == "nehmen":
            ding, stoff = self._was_genau(e, o)
            if not ding and not stoff:
                ding = self.rnd.choice(o["dinge"]) if o["dinge"] else None
                stoff = None if ding else self.rnd.choice([s for s, n in o["inventar"].items() if n > 0] or [None])
            if not ding and not stoff:
                self.grund = T("%s hat nichts, was man nehmen könnte.") % self.rufname(o)
                return False
            akt.update(ding=ding, stoff=stoff, menge=1 if stoff else 0)
        w["sagt"] = None
        return True

    def _ton(self, e, o):
        t = ID(str(e.get("ton") or "").lower().replace("ü", "ue"), sprache.TOENE)
        t = next((k for k in TOENE if k in t), None)
        if t:
            return t
        s = " ".join(str(e.get(k) or "") for k in ("text", "gefuehl")).lower()
        if re.search(BOES, s) or re.search(r"wut|wütend|sauer|zorn|angry|furious|mad\b", s):
            return "wuetend"
        if re.search(GUT, s):
            return "freundlich"
        return "neutral"

    def _was_genau(self, e, besitzer):
        txt = " ".join(str(e.get(k) or "") for k in ("was", "text")).lower()
        was = ID(str(e.get("was") or "").strip().lower(), sprache.STOFFE)
        if was in besitzer["inventar"] and besitzer["inventar"][was] > 0 and was not in [x.lower() for x in besitzer["dinge"]]:
            return None, was        # ein Stoff ist gemeint, nicht ein Ding, in dessen Namen er vorkommt
        for d in sorted(besitzer["dinge"], key=lambda x: -len(x)):
            if d.lower() in txt or (len(txt.strip()) > 3 and txt.strip() in d.lower()):
                return d, None
        for s, n in besitzer["inventar"].items():
            if n > 0 and (re.search(r"\b%s" % re.escape(s), txt) or re.search(r"\b%s" % re.escape(W(s)), txt)):
                return None, s
        return None, None

    def _menge(self, e, w, stoff):
        if not stoff:
            return 0
        m = re.search(r"\d+", str(e.get("text") or "") + " " + str(e.get("was") or ""))
        hat = w["inventar"].get(stoff, 0)
        n = int(m.group()) if m else min(3, hat)
        return max(1, min(hat, n))

    def _besitz_text(self, g):
        return ", ".join(["%d %s" % (n, N(s)) for s, n in g["inventar"].items() if n > 0] +
                         ["«%s»" % x for x in g["dinge"]]) or T("nichts")

    def folge_partner(self, akt, dt=0):
        """Unterwegs zu einem anderen Wesen: das Ziel wandert mit. Gibt False zurück, wenn es aufgibt."""
        o = self.wesen_von(akt.get("mit"))
        if not o or o["zustand"] == "tot":
            return True
        akt["unterwegs"] = akt.get("unterwegs", 0) + dt
        du = self.rufname(o)
        # Nicht endlos hinterherlaufen, und nicht ins tiefe Wasser, nur um jemanden einzuholen
        if self.tiefe(o["x"]) > 10 and akt["art"] != "spielen":
            grund = T("%s ist ins tiefe Wasser hinaus, da bist du nicht nachgegangen.") % du
        elif akt["unterwegs"] > 90:
            grund = T("Du bist %s lange nachgelaufen und hast es nicht eingeholt.") % du
        else:
            akt["x"] = o["x"] - 12 * (1 if o["x"] > self.w["x"] else -1)
            return True
        self.w["aktion"] = None
        self.ereignis(grund)
        self.misslungen(akt["art"], grund)
        return False

    # ---------- Handlungen abschliessen ----------

    def sozial_abschluss(self, akt):
        """Was zwischen zwei Wesen geschieht. Gibt das Glück des Handelnden zurück."""
        w, a = self.w, akt["art"]
        o = self.wesen_von(akt.get("mit"))
        if not o or o["zustand"] == "tot":
            self.ereignis(T("Da war niemand mehr."))
            return -1
        if a != "zeigen" and abs(o["x"] - w["x"]) > (HOERWEITE.get(a, NAH) if akt.get("alle") else NAH * 1.5):
            self.ereignis(T("%s war schon weitergegangen.") % self.rufname(o))
            self.misslungen(a, T("%s war nicht mehr da.") % self.rufname(o))
            return -1
        if a not in ("reden", "spielen", "zeigen") and abs(o.get("hoehe", 0) - w.get("hoehe", 0)) > 20:
            oben = o if o.get("hoehe", 0) > w.get("hoehe", 0) else w
            self.ereignis(T("%s oben, da kommt ihr nicht zusammen. Nur reden geht.") %
                          (T("%s sitzt") % self.rufname(o) if oben is o else T("Du sitzt")), T("Wer hoch oben sitzt, ist unerreichbar."))
            self.misslungen(a, T("Einer von euch sass hoch oben."))
            return -1
        ich, du = self.rufname(w), self.rufname(o)
        schlaeft = o["zustand"] == "schlaf"
        self.bez(w, o)
        self.bez(o, w)
        w["einsamkeit"] = max(0, w.get("einsamkeit", 0) - 20)
        if not schlaeft:
            o["einsamkeit"] = max(0, o.get("einsamkeit", 0) - 15)
        f = getattr(self, "_s_" + a)
        return f(akt, w, o, ich, du, schlaeft)

    def _s_reden(self, akt, w, o, ich, du, schlaeft):
        text, ton = kurz_text(akt["text"], 300), akt.get("ton", "neutral")
        w["sagt"] = {"text": text, "bis": self.d["minuten"] + 25}
        if akt.get("alle"):
            hoeren = [g for g in self.zuhoerer("reden") if g is not o] + ([o] if not schlaeft else [])
            if not hoeren:
                self.ereignis(T("Du hast laut gesprochen, aber niemand war wach und nah genug."))
                return 0
            glueck = 0
            for g in hoeren:
                glueck = max(glueck, self._hoert(akt, w, g, ich, text, ton, an_alle=True))
            self.ereignis(T("Du hast zu allen gesagt: «%s» (gehört von %s)") % (text, ", ".join(self.rufname(g) for g in hoeren)))
            return glueck + 1
        zeile = {"tag": self.tag, "uhr": self.uhr(), "von": ich, "text": text}
        for x, y in ((w, o), (o, w)):
            r = self.bez(x, y)
            r["gespraech"] = (r["gespraech"] + [zeile])[-8:]
        if schlaeft:
            self.ereignis(T("Du hast mit %s gesprochen, aber %s schläft und hat nichts gehört.") % (du, du))
            return 0
        self.ereignis(T("Du hast zu %s gesagt: «%s»") % (du, text))
        return self._hoert(akt, w, o, ich, text, ton)

    def _hoert(self, akt, w, o, ich, text, ton, an_alle=False):
        """Was ein Gesagtes bei einem Zuhörer bewirkt."""
        rw, ro = self.bez(w, o), self.bez(o, w)
        if an_alle:
            zeile = {"tag": self.tag, "uhr": self.uhr(), "von": ich, "text": T("(zu allen) ") + text}
            for x in (rw, ro):
                x["gespraech"] = (x["gespraech"] + [zeile])[-8:]
        rw.pop("neu", None)        # was es gehört hat, hat es jetzt beantwortet
        ro["neu"] = True
        # Ein Gespräch hin und her, aber nicht endlos: nach ein paar Wechseln antwortet man im normalen Takt
        jetzt = self.d["minuten"]
        wechsel = rw.get("wechsel", 0) + 1 if jetzt - rw.get("wechsel_min", -999) < 30 else 1
        for x in (rw, ro):
            x["wechsel"], x["wechsel_min"] = wechsel, jetzt
        if wechsel <= getattr(self, "dialog_max", 4):
            o["angesprochen"] = jetzt
        o["innehalten"] = jetzt + 15
        self.erzaehle(o, T("%s sagt %s: «%s»") % (ich, T("zu allen") if an_alle else T("zu dir"), text))
        wert = TOENE.get(ton, 0)
        if re.search(BOES, text.lower()):
            wert = min(wert, -1)
        elif re.search(GUT, text.lower()):
            wert = max(wert, 1)
        # Wie es ankommt, hängt auch davon ab, wie man zueinander steht
        self.fuehlt(o, w, zuneigung=wert * 3 + .5, vertrauen=wert, aerger=12 if wert < 0 else -4 if wert > 0 else 0)
        o["laune"] = _k(o["laune"] + wert * 3, 0, 100)
        if re.search(ENTSCHULDIGUNG, text.lower()):
            rw["tat_weh"] = 0
            if ro["aerger"] > 10 or ro["zuneigung"] < 0:
                ro["aerger"] = max(0, ro["aerger"] - 25)
                self.fuehlt(o, w, zuneigung=4, vertrauen=3, erlebt=T("%s hat sich bei mir entschuldigt.") % ich)
        # Ideen tauschen: Erkenntnisse, Rezepte und Erfindungen gehen weiter, wenn man davon erzählt
        self._ideen_weitergeben(w, o, text)
        # Vorschläge, Zusagen und Absagen
        if re.search(VORSCHLAG, text.lower()):
            ro["vorschlag"] = {"text": text, "min": self.d["minuten"]}
        frage = rw.get("vorschlag")
        if frage and self.d["minuten"] - frage["min"] < 720:
            if re.search(JA, text.lower()) and not re.search(NEIN, text.lower()):
                rw["versprochen"] = {"text": frage["text"], "min": self.d["minuten"]}
                ro["zugesagt"] = {"text": frage["text"], "min": self.d["minuten"]}
                self.fuehlt(o, w, zuneigung=4, vertrauen=3, erlebt=T("%s hat zugesagt: «%s»") % (ich, frage["text"]))
                rw.pop("vorschlag", None)
            elif re.search(NEIN, text.lower()):
                self.fuehlt(o, w, zuneigung=-2, erlebt=T("%s wollte nicht: «%s»") % (ich, frage["text"]))
                o["laune"] = _k(o["laune"] - 3, 0, 100)
                rw.pop("vorschlag", None)
        if re.search(ENTSCHULDIGUNG, text.lower()):
            ro["entschuldigt"] = jetzt
        return 2 + w["eigenschaften"]["geselligkeit"] / 40.0 + wert

    def _s_zeigen(self, akt, w, o, ich, du, schlaeft):
        x, was = akt["ort"]
        hoeren = self.zuhoerer("zeigen") if akt.get("alle") else ([o] if o["zustand"] == "wach" else [])
        if not hoeren:
            self.ereignis(T("Du hast gerufen, aber niemand hat es gehört."))
            return 0
        wo = T("%s bei %d") % ("«%s»" % was if was else T("etwas"), x)
        w["sagt"] = {"text": T("Schau mal!") if abs(x - w["x"]) > 30 else T("Komm her!"), "bis": self.d["minuten"] + 15}
        for g in hoeren:
            r = self.bez(g, w)
            r["gezeigt"] = {"x": x, "was": was, "min": self.d["minuten"]}
            self.erzaehle(g, T("%s ruft dich und zeigt auf %s.") % (ich, wo))
        self.ereignis(T("Du hast %s auf %s gezeigt.") % (T("allen") if akt.get("alle") else du, wo))
        return 1 + w["eigenschaften"]["geselligkeit"] / 50.0

    def _s_bitten(self, akt, w, o, ich, du, schlaeft):
        if schlaeft:
            self.ereignis(T("%s schläft und hat deine Bitte nicht gehört.") % du)
            return 0
        was = "«%s»" % akt["ding"] if akt.get("ding") else "%d %s" % (akt.get("menge", 1), N(akt["stoff"]))
        ad, ast = akt.get("angebot") or (None, None)
        bietet = "«%s»" % ad if ad else "%d %s" % (akt.get("angebot_n", 1), N(ast)) if ast else ""
        self.bez(o, w)["bitte"] = {"ding": akt.get("ding"), "stoff": akt.get("stoff"), "menge": akt.get("menge", 1),
                                   "angebot": [ad, ast], "angebot_n": akt.get("angebot_n", 1), "min": self.d["minuten"]}
        o["angesprochen"] = self.d["minuten"]
        self.erzaehle(o, T("%s bittet dich um %s%s.") % (ich, was, T(" und bietet dir dafür %s") % bietet if bietet else ""))
        self.ereignis(T("Du hast %s um %s gebeten%s.") % (du, was, T(" und %s dafür angeboten") % bietet if bietet else ""))
        return 1

    def _ideen_weitergeben(self, w, o, text):
        t = text.lower()
        worte = set(re.findall(r"\w{5,}", t))
        glaubt = .35 + self.bez(o, w)["vertrauen"] / 160.0
        gelernt = []
        ohne = lambda x: re.sub(r"^((Von|From) [^:]{1,30}: )+", "", x)
        kennt = {ohne(e["text"]).lower() for e in o.get("erkenntnisse", [])}
        for e in w["erkenntnisse"]:
            if e["text"].startswith(T("Von %s: %s") % (self.rufname(o), "")) or ohne(e["text"]).lower() in kennt:
                continue        # das weiss es schon, oder es stammt sogar von ihm
            ew = set(re.findall(r"\w{5,}", e["text"].lower()))
            if ew and len(ew & worte) >= max(2, len(ew) // 2) and self.rnd.random() < glaubt:
                gelernt.append(e["text"])
        for neu, wie in w.get("rezepte", {}).items():
            if neu.lower() in t or W(neu) in t or all(x.lower() in t for x in re.findall(r"\w+", re.split(r" am | at the ", wie)[0])
                                                      if x.lower() not in ("und", "and")):
                if neu not in o.setdefault("rezepte", {}):
                    o["rezepte"][neu] = wie
                    gelernt.append(T("Aus %s wird %s.") % (wie, N(neu)))
        for k, v in w.get("eigene", {}).items():
            if v["name"].lower() in t and k not in o.setdefault("eigene", {}):
                if len(o["eigene"]) >= 30:
                    continue
                o["eigene"][k] = {"name": v["name"], "beschreibung": v["beschreibung"],
                                  "wirkung": dict(v["wirkung"]), "n": 0, "tag": self.tag, "von": self.rufname(w)}
                gelernt.append(T("Man kann «%s»: %s") % (v["name"], v["beschreibung"]))
        if not gelernt:
            return
        gelernt = [ohne(g) for g in gelernt]
        for g in gelernt[:3]:
            self._lerne_fuer(o, T("Von %s: %s") % (self.rufname(w), g))
        self.erzaehle(o, T("%s hat dir etwas Neues erzählt: %s") % (self.rufname(w), gelernt[0]))
        self.fuehlt(o, w, zuneigung=2, vertrauen=2, erlebt=T("%s hat mir gezeigt: %s") % (self.rufname(w), gelernt[0][:80]))

    def _lerne_fuer(self, g, text):
        alt_w = self.d["wesen"]
        if g is self.w:
            return self.lerne(text)
        # lerne() arbeitet auf self.w: kurz das Wesen unterschieben, ohne Listen zu tauschen
        self.d["wesen"] = g
        try:
            self.lerne(text)
        finally:
            self.d["wesen"] = alt_w

    def _s_helfen(self, akt, w, o, ich, du, schlaeft):
        oa = o.get("aktion")
        if schlaeft or not oa or oa["art"] in UNHILFREICH:
            self.ereignis(T("%s tat gerade nichts, wobei du helfen konntest.") % du)
            return -1
        if self.bez(o, w)["aerger"] > 55:
            self.erzaehle(o, T("%s wollte dir helfen. Du wolltest das nicht.") % ich)
            self.ereignis(T("%s wollte deine Hilfe nicht.") % du)
            w["laune"] = _k(w["laune"] - 4, 0, 100)
            self.fuehlt(w, o, zuneigung=-2)
            return -2
        rest = max(0, oa["dauer"] - oa["zeit"])
        oa["dauer"] = round(oa["zeit"] + rest * .55, 1)
        oa.setdefault("helfer", [])
        if ich not in oa["helfer"]:
            oa["helfer"].append(ich)
        werk = next((x for x in self.d["werke"] if x["id"] == oa.get("werk")), None)
        if werk is not None:
            werk.setdefault("mit", [])
            if ich not in werk["mit"]:
                werk["mit"].append(ich)
        was = tun(oa["art"])
        self.erzaehle(o, T("%s hilft dir beim %s.") % (ich, was))
        self.ereignis(T("Du hast %s beim %s geholfen.") % (du, was))
        self.fuehlt(o, w, zuneigung=5, vertrauen=4, aerger=-6, erlebt=T("%s hat mir beim %s geholfen.") % (ich, was))
        self.fuehlt(w, o, zuneigung=2, erlebt=T("Ich habe %s beim %s geholfen.") % (du, was))
        self._wort_gehalten(w, o)
        self._eifersucht(w, o, T("zusammen arbeiten"))
        return 4 + w["eigenschaften"]["geselligkeit"] / 50.0

    def _s_geben(self, akt, w, o, ich, du, schlaeft):
        ding, stoff, n = akt.get("ding"), akt.get("stoff"), akt.get("menge", 1)
        if ding and ding in w["dinge"]:
            self.weg(ding, T("%s geschenkt") % du)
            self._trage_fuer(o, ding)
            was = "«%s»" % ding
        elif stoff and w["inventar"].get(stoff, 0) >= 1:
            n = min(n, w["inventar"][stoff], max(0, 60 - o["inventar"].get(stoff, 0)))
            if n < 1:
                self.ereignis(T("%s kann nicht mehr davon tragen.") % du)
                return -1
            self.nimm(stoff, n)
            o["inventar"][stoff] = o["inventar"].get(stoff, 0) + n
            was = "%d %s" % (n, N(stoff))
        else:
            self.ereignis(T("Du hattest es gar nicht mehr."))
            return -1
        mag = o.get("neigungen", {}).get("ding:" + (ding or ""), {}).get("s", 0) if ding else 0
        wert = 6 + (4 if ding else min(4, n)) + mag * 4
        rw, ro = self.bez(w, o), self.bez(o, w)
        bitte = rw.get("bitte")       # o hatte w um etwas gebeten
        if bitte and self.d["minuten"] - bitte["min"] < 720 and (
                (ding and bitte.get("ding") == ding) or (stoff and bitte.get("stoff") == stoff)):
            rw.pop("bitte")
            wert += 3
            ad, ast = bitte["angebot"]
            if (ad and ad in o["dinge"]) or (ast and o["inventar"].get(ast, 0) >= 1):    # der Tausch gilt
                if ad:
                    o["dinge"].remove(ad)
                    o["verloren"] = (o.get("verloren", []) + [{"ding": ad, "wie": T("im Tausch gegeben"), "tag": self.tag}])[-10:]
                    self.trage(ad)
                else:
                    n2 = min(bitte["angebot_n"], o["inventar"][ast])
                    o["inventar"][ast] -= n2
                    if o["inventar"][ast] <= 0:
                        del o["inventar"][ast]
                    self.gib(ast, n2)
                    bitte["angebot_n"] = n2
                gegen = "«%s»" % ad if ad else "%d %s" % (bitte["angebot_n"], N(ast))
                self.ereignis(T("Getauscht: Du hast %s dafür bekommen.") % gegen)
                self.erzaehle(o, T("Der Tausch gilt: %s hat dir gegeben, worum du gebeten hast, du gibst %s.") % (ich, gegen))
                self.fuehlt(w, o, vertrauen=4, erlebt=T("Ich habe mit %s getauscht.") % du)
                wert -= 4       # ein Tausch ist kein Geschenk
        if ro.get("entschuldigt") is not None and self.d["minuten"] - ro["entschuldigt"] < 1440 and (
                ro["aerger"] > 10 or ro["zuneigung"] < -15):
            ro.pop("entschuldigt")       # Entschuldigung und Geschenk: so findet auch Feindschaft einen Weg zurück
            ro["aerger"] = max(0, ro["aerger"] - 30)
            wert += 6
            self.erzaehle(o, T("%s hat sich entschuldigt und dir etwas geschenkt. Der Groll wird leiser.") % ich)
        if schlaeft:
            self.erzaehle(o, T("Als du aufgewacht bist, lag %s bei dir. Von %s.") % (was, ich))
        else:
            self.erzaehle(o, T("%s hat dir %s geschenkt.") % (ich, was))
        self.fuehlt(o, w, zuneigung=wert, vertrauen=4, aerger=-8, erlebt=T("%s hat mir %s geschenkt.") % (ich, was))
        o["laune"] = _k(o["laune"] + 6, 0, 100)
        self.ereignis(T("Du hast %s %s geschenkt.") % (du, was))
        self.fuehlt(w, o, zuneigung=2, erlebt=T("Ich habe %s %s geschenkt.") % (du, was))
        self._wort_gehalten(w, o)
        self._eifersucht(w, o, T("einander beschenken"))
        return 3 + w["eigenschaften"]["geselligkeit"] / 40.0

    def _trage_fuer(self, g, ding):
        alt_w = self.d["wesen"]
        if g is self.w:
            return self.trage(ding)
        with self._gezielt(g):        # zuerst die Ereignisliste von g, dann g als Träger (sonst landet es beim falschen)
            self.d["wesen"] = g
            try:
                self.trage(ding)
            finally:
                self.d["wesen"] = alt_w

    def staerke(self, g):
        """Wie viel ein Wesen körperlich entgegensetzen kann: Grösse, Hörner, Beine, Kraft und Mut."""
        k = g["koerper"]
        return ({"gross": .2, "mittel": .1}.get(k.get("groesse"), 0) +
                (.2 if k.get("kopfschmuck") in ("hoerner", "geweih") else 0) + (.05 if str(k.get("beine")) == "6" else 0) +
                g["energie"] / 400.0 + g["eigenschaften"]["mut"] / 250.0)

    def _s_nehmen(self, akt, w, o, ich, du, schlaeft):
        ding, stoff = akt.get("ding"), akt.get("stoff")
        if not ((ding and ding in o["dinge"]) or (stoff and o["inventar"].get(stoff, 0) >= 1)):
            self.ereignis(T("%s hatte es nicht mehr.") % du)
            return -1
        was = "«%s»" % ding if ding else "1 %s" % N(stoff)
        # Wer wach ist und es merkt, kann festhalten: das Kräfteverhältnis entscheidet, nicht ein Würfel allein
        if not schlaeft and self.rnd.random() < min(.85, max(.05, .2 + (self.staerke(o) - self.staerke(w)) * .8)):
            w["energie"] = max(0, w["energie"] - 3)
            self.erzaehle(o, T("%s wollte dir %s wegnehmen. Du hast es festgehalten.") % (ich, was), T("Man kann sich wehren."))
            self.fuehlt(o, w, zuneigung=-8, vertrauen=-15, aerger=25, erlebt=T("%s wollte mir %s wegnehmen.") % (ich, was))
            self.ereignis(T("%s hat %s festgehalten und sich gewehrt.") % (du, was), T("Nicht jeder lässt sich etwas wegnehmen."))
            self.zeugen(w, o, T("wollte %s etwas wegnehmen") % du, -6)
            self.bez(w, o)["tat_weh"] = self.bez(w, o).get("tat_weh", 0) + 1
            return -3
        if ding and ding in o["dinge"]:
            o["dinge"].remove(ding)
            o["verloren"] = (o.get("verloren", []) + [{"ding": ding, "wie": T("weggenommen"), "tag": self.tag}])[-10:]
            self.trage(ding)
            was = "«%s»" % ding
        elif stoff and o["inventar"].get(stoff, 0) >= 1:
            o["inventar"][stoff] -= 1
            if o["inventar"][stoff] <= 0:
                del o["inventar"][stoff]
            self.gib(stoff, 1)
            was = "1 %s" % N(stoff)
        else:
            self.ereignis(T("%s hatte es nicht mehr.") % du)
            return -1
        bemerkt = self.rnd.random() < (.85 if not schlaeft else .25)
        if bemerkt:
            if schlaeft:
                o["zustand"] = "wach"
            self.erzaehle(o, T("%s hat dir %s weggenommen!") % (ich, was), T("Nicht allen kann man trauen."))
            self.fuehlt(o, w, zuneigung=-15, vertrauen=-25, aerger=35, erlebt=T("%s hat mir %s weggenommen.") % (ich, was))
            o["laune"] = _k(o["laune"] - 8, 0, 100)
            self.ereignis(T("Du hast %s %s weggenommen. %s hat es gemerkt.") % (du, was, du))
            self.bez(w, o)["tat_weh"] = self.bez(w, o).get("tat_weh", 0) + 1
        else:
            self.erzaehle(o, T("%s ist weg. Wo ist es nur?") % was)
            self.ereignis(T("Du hast %s %s weggenommen. %s hat es nicht gemerkt.") % (du, was, du))
        self.zeugen(w, o, T("hat %s %s weggenommen") % (du, was), -8)
        glueck = 2 + w["eigenschaften"]["zerstoerungslust"] / 30.0
        if self.bez(w, o)["zuneigung"] > 25:     # schlechtes Gewissen
            glueck -= 5
            self.ereignis(T("Du hast ein schlechtes Gewissen."))
        return glueck

    def _s_kuscheln(self, akt, w, o, ich, du, schlaeft):
        if schlaeft:
            self.ereignis(T("Du hast dich neben %s gelegt. Es ist warm.") % du)
            w["laune"] = _k(w["laune"] + 4, 0, 100)
            return 3
        ro = self.bez(o, w)
        traurig = o["laune"] < 35
        will = (ro["zuneigung"] > -5 and ro["aerger"] < 30) or (traurig and ro["zuneigung"] > -20 and ro["aerger"] < 50)
        if not will:
            self.ereignis(T("%s ist dir ausgewichen.") % du)
            self.erzaehle(o, T("%s wollte dir nahe sein. Du wolltest nicht.") % ich)
            w["laune"] = _k(w["laune"] - 5, 0, 100)
            self.fuehlt(w, o, zuneigung=-2, erlebt=T("%s ist mir ausgewichen.") % du)
            return -3
        plus = 10 if traurig else 6
        o["laune"] = _k(o["laune"] + plus, 0, 100)
        w["laune"] = _k(w["laune"] + 5, 0, 100)
        o["einsamkeit"] = max(0, o.get("einsamkeit", 0) - 30)
        self.erzaehle(o, "%s %s." % (ich, T("hat dich getröstet") if traurig else T("hat sich an dich geschmiegt")))
        self.ereignis(T("Du warst %s nahe%s.") % (du, T(", und es hat %s gutgetan") % du if traurig else ""))
        self.fuehlt(o, w, zuneigung=4 + (3 if traurig else 0), vertrauen=3, aerger=-10,
                    erlebt="%s %s." % (ich, T("hat mich getröstet") if traurig else T("war mir nahe")))
        self.fuehlt(w, o, zuneigung=3)
        self._eifersucht(w, o, T("einander nahe sein"))
        return 4

    def _s_aergern(self, akt, w, o, ich, du, schlaeft):
        text = kurz_text(akt["text"], 200) or T("geneckt")
        if schlaeft:
            o["zustand"] = "wach"
        ro = self.bez(o, w)
        spass = o["eigenschaften"]["verspieltheit"] > 60 and ro["zuneigung"] > 25 and akt.get("ton") != "wuetend"
        if spass:
            self.erzaehle(o, T("%s hat dich geneckt (%s). Du musstest lachen.") % (ich, text))
            o["langeweile"] = max(0, o["langeweile"] - 10)
            self.fuehlt(o, w, zuneigung=1)
            self.ereignis(T("Du hast %s geneckt. %s hat gelacht.") % (du, du))
        else:
            self.erzaehle(o, T("%s hat dich %s: %s") % (ich, T("geweckt und geärgert") if schlaeft else T("geärgert"), text))
            o["laune"] = _k(o["laune"] - 6, 0, 100)
            self.fuehlt(o, w, zuneigung=-6, vertrauen=-3, aerger=18, erlebt=T("%s hat mich geärgert.") % ich)
            self.ereignis(T("Du hast %s geärgert (%s).") % (du, text))
            self.bez(w, o)["tat_weh"] = self.bez(w, o).get("tat_weh", 0) + 1
            self.zeugen(w, o, T("hat %s geärgert") % du, -3)
            if o["eigenschaften"]["mut"] > 60 and not schlaeft:
                w["energie"] = max(0, w["energie"] - 3)
                self.ereignis(T("%s hat dich zurückgeschubst.") % du)
                self.fuehlt(w, o, aerger=8)
        w["langeweile"] = max(0, w["langeweile"] - 20)
        glueck = (w["eigenschaften"]["zerstoerungslust"] + w["eigenschaften"]["verspieltheit"]) / 40.0 - 1
        if self.bez(w, o)["zuneigung"] > 30 and not spass:
            glueck -= 3
        if ro["zuneigung"] < -40:       # wenn es nur noch Feindschaft ist, macht es keinen Spass mehr
            glueck -= 2
        if o["eigenschaften"]["mut"] > 60 and not schlaeft and not spass:
            glueck -= 1.5             # zurückgeschubst werden ist auch nicht schön
        return glueck

    def _s_spielen(self, akt, w, o, ich, du, schlaeft):
        ro = self.bez(o, w)
        text = kurz_text(akt["text"], 160)
        if schlaeft or ro["aerger"] > 35 or ro["zuneigung"] < -10:
            self.ereignis(T("%s wollte nicht mitspielen. Du hast allein gespielt.") % du)
            w["langeweile"] = max(0, w["langeweile"] - 15)
            return 1
        for x in (w, o):
            x["langeweile"] = max(0, x["langeweile"] - 30)
            x["laune"] = _k(x["laune"] + 6, 0, 100)
        self.erzaehle(o, T("Du hast mit %s gespielt%s.") % (ich, ": " + text if text else ""))
        self.ereignis(T("Ihr habt zusammen gespielt%s.") % (": " + text if text else ""))
        self.fuehlt(o, w, zuneigung=4, vertrauen=2, aerger=-8, erlebt=T("Ich habe mit %s gespielt.") % ich)
        self.fuehlt(w, o, zuneigung=4, vertrauen=2, erlebt=T("Ich habe mit %s gespielt.") % du)
        self._wort_gehalten(w, o)
        self._eifersucht(w, o, T("zusammen spielen"))
        return 5

    def _wort_gehalten(self, w, o):
        """Hat w etwas versprochen und tut es jetzt, merkt sich o das."""
        rw = self.bez(w, o)
        if rw.get("versprochen"):
            rw.pop("versprochen")
            self.bez(o, w).pop("zugesagt", None)
            self.erzaehle(o, T("%s hat Wort gehalten.") % self.rufname(w))
            self.fuehlt(o, w, zuneigung=4, vertrauen=8, erlebt=T("%s hat Wort gehalten.") % self.rufname(w))

    def _gemeinsam(self, wk):
        """Eine eigene Handlung mit anderen (wk["mit"]: ein Name oder «alle»). Mit macht, wer nah, wach und willig ist."""
        w, ich = self.w, self.rufname(self.w)
        mit = wk["mit"].lower()
        nah = [o for o in self.andere() if o["zustand"] == "wach" and abs(o["x"] - w["x"]) < NAH]
        if not re.search(r"alle|\ball\b|everyone|everybody", mit):
            nah = [o for o in nah if o.get("name") and o["name"].lower() in mit]
        dabei = [o for o in nah if self.bez(o, w)["aerger"] < 35 and self.bez(o, w)["zuneigung"] > -10]
        for o in nah:
            if o in dabei:
                o["langeweile"] = max(0, o["langeweile"] - 20)
                o["laune"] = _k(o["laune"] + 5, 0, 100)
                self.erzaehle(o, T("Du hast mit %s «%s» gemacht.") % (ich, wk["name"]))
                self.fuehlt(o, w, zuneigung=3, vertrauen=2, erlebt=T("Wir haben zusammen «%s» gemacht.") % wk["name"])
                self.fuehlt(w, o, zuneigung=3, erlebt=T("Wir haben zusammen «%s» gemacht.") % wk["name"])
            else:
                self.erzaehle(o, T("%s wollte mit dir «%s» machen. Du hattest keine Lust.") % (ich, wk["name"]))
        if dabei:
            w["laune"] = _k(w["laune"] + 2 * len(dabei), 0, 100)
            return T("%s %s mitgemacht") % (", ".join(self.rufname(o) for o in dabei), T("hat") if len(dabei) == 1 else T("haben"))
        return T("niemand hat mitgemacht") if nah else T("es war niemand da, der hätte mitmachen können")

    def zeugen(self, taeter, opfer, tat, wert):
        """Wer wach in Sichtweite ist, sieht, was zwischen zwei Wesen geschieht, und denkt sich seinen Teil.
        wert < 0: etwas Gemeines, wert > 0: etwas Gutes. Wer das Opfer mag, nimmt es schwerer."""
        for c in self.lebende():
            if c is taeter or c is opfer or c["zustand"] != "wach" or abs(c["x"] - taeter["x"]) > SICHT:
                continue
            mag = self.bez(c, opfer)["zuneigung"] if opfer else 0
            f = wert * (1 + max(0, mag) / 50.0)
            self.erzaehle(c, T("Du hast gesehen: %s %s.") % (self.rufname(taeter), tat))
            self.fuehlt(c, taeter, zuneigung=f, vertrauen=f, aerger=max(0, -f) * 1.5,
                        erlebt=T("Ich habe gesehen: %s %s.") % (self.rufname(taeter), tat))

    def _eifersucht(self, a, b, wie):
        """Wer jemanden sehr mag und sieht, wie es mit einem anderen schön hat, spürt einen Stich."""
        for c in self.lebende():
            if c is a or c is b or c["zustand"] != "wach" or abs(c["x"] - b["x"]) > SICHT:
                continue
            rb = c.get("beziehungen", {}).get(b["wid"])
            ra = c.get("beziehungen", {}).get(a["wid"], {"zuneigung": 0})
            if rb and rb["zuneigung"] > 40 and ra["zuneigung"] < rb["zuneigung"] - 10:
                self.erzaehle(c, T("Du siehst %s und %s %s. Es versetzt dir einen Stich.") % (
                    self.rufname(a), self.rufname(b), wie))
                self.fuehlt(c, a, aerger=8, zuneigung=-2)
                c["laune"] = _k(c["laune"] - 3, 0, 100)

    # ---------- Was über die Zeit geschieht ----------

    def gesellschaft_tick(self, std):
        """Für das aktive Wesen: Einsamkeit, Nähe, Vermissen, Ärger, der verfliegt, gebrochene Versprechen."""
        w = self.w
        if w["zustand"] == "tot" or not w.get("beziehungen"):
            return
        andere = self.andere()
        wach = w["zustand"] == "wach"
        nah = [o for o in andere if abs(o["x"] - w["x"]) < NAH]
        gesellig = w["eigenschaften"]["geselligkeit"] / 100.0
        if wach:
            if nah:
                w["einsamkeit"] = max(0, w.get("einsamkeit", 0) - std * 20)
            else:
                w["einsamkeit"] = min(100, w.get("einsamkeit", 0) + std * (1 + gesellig * 6))
            # Wer gern allein ist, hat irgendwann genug Gesellschaft
            ruhe = w.get("ruhebedarf", 0)
            if nah and gesellig < .3:
                w["ruhebedarf"] = min(100, ruhe + std * 12 * (1 - gesellig))
                if ruhe < 60 <= w["ruhebedarf"]:
                    self.ereignis(T("Dir ist das zu viel Gesellschaft. Du hättest gern deine Ruhe."))
            else:
                w["ruhebedarf"] = max(0, ruhe - std * 15)
            # nur einmal melden, erst wieder, wenn es zwischendurch richtig vorbei war
            if w["einsamkeit"] >= 60 and not w.get("einsam_gemeldet"):
                w["einsam_gemeldet"] = True
                self.ereignis(T("Du fühlst dich einsam."))
            elif w["einsamkeit"] < 35:
                w.pop("einsam_gemeldet", None)
            w.pop("einsamkeit_alt", None)
        for o in self.alle_wesen():
            if o is w or o.get("wid") not in w["beziehungen"]:
                continue
            r = w["beziehungen"][o["wid"]]
            r["aerger"] = round(max(0, r["aerger"] - std * 4), 1)
            if r.get("tat_weh"):
                r["tat_weh"] = round(max(0, r["tat_weh"] - std * .1), 2)
            if o["zustand"] == "tot":
                continue
            bei = abs(o["x"] - w["x"]) < NAH
            if bei and wach:
                r["zusammen_std"] = round(r.get("zusammen_std", 0) + std, 2)
                if r["aerger"] < 20 and r["zuneigung"] > -15:     # Vertrautheit wächst mit der Zeit
                    r["zuneigung"] = round(_k(r["zuneigung"] + std * .15 * (1 - r["zuneigung"] / 100.0)), 2)
                if r.get("vermissen", 0) > 40:       # einmal freuen, nicht bei jedem Schritt
                    self.ereignis(T("Du freust dich, %s wiederzusehen.") % r["name"])
                    w["laune"] = _k(w["laune"] + 6, 0, 100)
                    r["vermissen"] = 20
                r["vermissen"] = max(0, r.get("vermissen", 0) - std * 40)
            elif r["zuneigung"] > 25 and wach:
                r["vermissen"] = min(100, r.get("vermissen", 0) + std * r["zuneigung"] / 30.0)
            # Versprochen und nicht gehalten
            v = r.get("versprochen")
            if v and self.d["minuten"] - v["min"] > 720:
                r.pop("versprochen")
                ro = self.bez(o, w)
                ro.pop("zugesagt", None)
                self.erzaehle(o, T("%s hat dir etwas versprochen (%s) und es nicht getan.") % (self.rufname(w), v["text"][:80]))
                self.fuehlt(o, w, vertrauen=-10, aerger=10, zuneigung=-3,
                            erlebt=T("%s hat ein Versprechen nicht gehalten.") % self.rufname(w))
                if r["zuneigung"] > 0:
                    self.ereignis(T("Du hast %s etwas versprochen und es nicht getan.") % r["name"])
                    w["laune"] = _k(w["laune"] - 3, 0, 100)
        if w.get("trauer") and self.tag > w["trauer"]["bis_tag"]:
            w.pop("trauer")

    def sozial_laune(self):
        """Wie die Gesellschaft (oder ihr Fehlen) die Laune färbt: ein Beitrag zum Laune-Ziel."""
        w = self.w
        if not w.get("beziehungen"):
            return 0
        z = -max(0, w.get("einsamkeit", 0) - 40) * .2 - max(0, w.get("ruhebedarf", 0) - 60) * .15
        if w.get("trauer"):
            z -= w["trauer"]["staerke"]
        nah = [o for o in self.andere() if abs(o["x"] - w["x"]) < NAH]
        for o in nah:
            r = w["beziehungen"].get(o["wid"])
            if r:
                z += max(-6, min(6, r["zuneigung"] / 12.0))
        return z

    def trauern(self, tot):
        """Ein Wesen ist gestorben. Die anderen erleben es, je nachdem, wie sie zu ihm standen."""
        name = self.rufname(tot)
        for g in self.lebende():
            if g is tot:
                continue
            r = g.get("beziehungen", {}).get(tot.get("wid"))
            z = r["zuneigung"] if r else 0
            if r:
                r["tot"] = self.tag
            if z > 0:
                g["laune"] = _k(g["laune"] - (8 + z / 4.0), 0, 100)
                g["trauer"] = {"um": name, "bis_tag": self.tag + 2 + int(z / 30), "staerke": round(5 + z / 10.0, 1)}
                self.erzaehle(g, T("%s ist gestorben. Es ist, als fehle ein Stück von dir.") % name,
                              T("Wen man gern hat, kann man verlieren."))
                self.tagebuch_fuer(g, T("%s ist gestorben. Ich vermisse %s.") % (name, name), "tod")
            elif z < -30:
                self.erzaehle(g, T("%s ist gestorben. Du weisst nicht recht, was du fühlst.") % name)
            else:
                self.erzaehle(g, T("%s ist gestorben.") % name)

    def werk_zerstoert(self, o, wie="abgerissen", staerke=1.0):
        """Jemand reisst ein Werk ab oder baut es um, das ein anderes Wesen gebaut hat."""
        w = self.w
        wie = T(wie)
        erbauer = self.erbauer(o)
        if not erbauer or erbauer is w or erbauer["zustand"] == "tot":
            return
        if erbauer["zustand"] == "wach" and abs(erbauer["x"] - w["x"]) < SICHT:
            self.erzaehle(erbauer, T("%s hat dein Werk «%s» %s!") % (self.rufname(w), o["name"], wie))
            self.fuehlt(erbauer, w, zuneigung=-10 * staerke, vertrauen=-10 * staerke, aerger=25 * staerke,
                        erlebt=T("%s hat mein Werk «%s» %s.") % (self.rufname(w), o["name"], wie))
        else:       # später bemerkt: es weiss nicht, wer es war
            self.erzaehle(erbauer, T("Dein Werk «%s» wurde %s. Jemand war daran.") % (o["name"], wie))
        erbauer["laune"] = _k(erbauer["laune"] - 8 * staerke, 0, 100)
        self.zeugen(w, erbauer, T("hat das Werk «%s» von %s %s") % (o["name"], self.rufname(erbauer), wie), -4 * staerke)

    # ---------- Was es von den anderen weiss (für den Entscheidungstext) ----------

    def andere_text(self):
        w = self.w
        andere = self.andere()
        tote = [r for r in w.get("beziehungen", {}).values() if r.get("tot")]
        if not andere and not tote:
            return ""
        z = []
        if andere:
            z.append(T("Andere Wesen auf der Insel:"))
        for o in andere:
            r = self.bez(w, o)
            ab = abs(o["x"] - w["x"])
            if ab < NAH:
                wo = T("direkt bei dir")
            elif ab < SICHT:
                wo = T("bei %d (%s), %d Schritte entfernt") % (o["x"], W(self.ort_name(o["x"])), ab)
            else:
                wo = T("irgendwo bei %s") % W(self.ort_name(o["x"]))
            tut = ""
            if ab < SICHT:
                if o["zustand"] == "schlaf":
                    tut = T(", schläft")
                elif o["aktion"]:
                    tut = T(", %s gerade%s") % (T(TUN_WORT.get(o["aktion"]["art"], "tut etwas")),
                                             " «%s»" % o["aktion"]["was"] if o["aktion"].get("was") and
                                             o["aktion"]["art"] in ("bauen", "umbauen") else "")
                stimmung = o.get("gefuehl")
                if stimmung and o["zustand"] == "wach":
                    tut += T(", wirkt %s") % stimmung
            kennt = "" if r.get("gespraech") or r.get("erlebt") else T(" Ihr kennt euch noch kaum.")
            z.append("- %s: %s%s. %s.%s" % (self.rufname(o), wo, tut, self.gefuehl_wort(r).capitalize(), kennt))
            if r.get("eindruck"):
                z.append(T("  Dein Eindruck: %s") % r["eindruck"])
            neu = [g for g in r.get("gespraech", []) if g["von"] != self.rufname(w)][-2:]
            if r.get("neu") and neu:
                z.append(T("  %s hat eben zu dir gesagt: «%s» (du hast noch nicht geantwortet)") % (self.rufname(o), neu[-1]["text"]))
            elif r.get("gespraech"):
                z.append(T("  Zuletzt geredet: ") + " / ".join("%s: «%s»" % (g["von"], g["text"][:100])
                                                            for g in r["gespraech"][-3:]))
            if r.get("vorschlag") and self.d["minuten"] - r["vorschlag"]["min"] < 720:
                z.append(T("  %s hat vorgeschlagen: «%s». Du kannst zusagen, ablehnen oder es einfach lassen.")
                         % (self.rufname(o), r["vorschlag"]["text"][:160]))
            if r.get("versprochen"):
                z.append(T("  Du hast %s zugesagt: «%s»") % (self.rufname(o), r["versprochen"]["text"][:160]))
            if r.get("zugesagt"):
                z.append(T("  %s hat dir zugesagt: «%s»") % (self.rufname(o), r["zugesagt"]["text"][:160]))
            b = r.get("bitte")
            if b and self.d["minuten"] - b["min"] < 720:
                ad, ast = b["angebot"]
                z.append(T("  %s bittet dich um %s%s. Du kannst es geben oder lassen.") % (
                    self.rufname(o), "«%s»" % b["ding"] if b["ding"] else "%d %s" % (b["menge"], N(b["stoff"])),
                    T(" und bietet dafür %s") % ("«%s»" % ad if ad else "%d %s" % (b["angebot_n"], N(ast)))
                    if ad or ast else ""))
            gz = r.get("gezeigt")
            if gz and self.d["minuten"] - gz["min"] < 120:
                z.append(T("  %s hat dich gerufen und auf %s bei %d gezeigt.") % (
                    self.rufname(o), "«%s»" % gz["was"] if gz["was"] else T("etwas"), gz["x"]))
            erlebt = r.get("erlebt", [])[-3:]
            # (gespraech und erlebt sind schon auf 8 und 12 begrenzt)
            if erlebt:
                z.append(T("  Was ihr erlebt habt: ") + " ".join(T("(Tag %d) %s") % (e["tag"], e["text"]) for e in erlebt))
            if ab < SICHT and o["dinge"]:
                begehrt = [x for x in o["dinge"] if w.get("neigungen", {}).get("ding:" + x, {}).get("s") == 1]
                if begehrt:
                    z.append(T("  %s hat «%s». Das hättest du auch gern.") % (self.rufname(o), begehrt[0]))
        for r in tote[-2:]:
            z.append(T("%s lebte mit dir hier und ist an Tag %d gestorben%s.") % (
                r["name"], r["tot"], T(". Du vermisst es") if r["zuneigung"] > 20 else ""))
        if w.get("einsamkeit", 0) > 60:
            z.append(T("Du fühlst dich einsam."))
        if w.get("ruhebedarf", 0) > 60:
            z.append(T("Dir ist gerade zu viel Gesellschaft, du hättest gern Ruhe."))
        if w.get("trauer"):
            z.append(T("Du trauerst um %s.") % w["trauer"]["um"])
        return "\n".join(z)

    def andere_kurz(self):
        """Für die Nacht: mit wem es wie steht, in ein paar Zeilen."""
        w = self.w
        z = []
        for wid, r in w.get("beziehungen", {}).items():
            erlebt = "; ".join(e["text"] for e in r.get("erlebt", [])[-4:])
            z.append("- %s%s: %s.%s" % (r["name"], T(" (gestorben)") if r.get("tot") else "", self.gefuehl_wort(r),
                                       T(" Erlebt: ") + erlebt if erlebt else ""))
        return "\n".join(z)


TUN_WORT = {"schwimmen": "schwimmt", "tauchen": "taucht", "klettern": "klettert", "gehen": "geht", "sammeln": "sammelt",
            "essen": "isst", "ruhen": "ruht", "betrachten": "schaut", "spielen": "spielt", "bauen": "baut",
            "umbauen": "baut um", "abreissen": "reisst ab", "aufstellen": "stellt etwas auf", "graben": "gräbt",
            "aufschuetten": "schüttet auf", "pflanzen": "pflanzt", "feuer": "macht Feuer",
            "experimentieren": "experimentiert", "untersuchen": "untersucht etwas", "reden": "redet",
            "helfen": "hilft", "geben": "schenkt etwas", "nehmen": "nimmt etwas", "bitten": "bittet um etwas", "zeigen": "zeigt etwas",
            "kuscheln": "ist jemandem nahe",
            "aergern": "ärgert jemanden", "zettel": "schreibt", "erfinden": "probiert etwas Eigenes"}


def tun(a):
    from welt import tun as _tun
    return _tun(a)


def kurz_text(t, n):
    return re.sub(r"\s+", " ", str(t or "")).strip().replace("ß", "ss")[:n]

