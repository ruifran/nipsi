"""Sprache: Deutsch oder Englisch. Die Namen im Code und im Speicherformat bleiben immer deutsch.

Language: German or English. Names in the code and in the save files always stay German.

T("Deutscher Satz")  -> der Satz in der eingestellten Sprache (Vorlage: sprache_en.TEXTE)
W("holz")            -> ein Wort der Welt (Handlung, Stoff, Ort ...) zum Anzeigen: "holz" oder "wood"
N("holz")            -> dasselbe als Hauptwort: "Holz" oder "wood"
ID("wood")           -> zurück zur deutschen Kennung: "holz" (für Antworten des Gehirns)
"""
import re

SPRACHE = "de"


def setze(s):
    global SPRACHE
    SPRACHE = "en" if s == "en" else "de"


def en():
    return SPRACHE == "en"


def T(text):
    if SPRACHE != "en":
        return text
    from sprache_en import TEXTE
    return TEXTE.get(text, text)


# ---------- Wörter der Welt ----------

HANDLUNGEN = {
    "gehen": "go", "sammeln": "gather", "essen": "eat", "schlafen": "sleep", "ruhen": "rest", "betrachten": "look",
    "spielen": "play", "bauen": "build", "umbauen": "rebuild", "abreissen": "demolish", "aufstellen": "place",
    "graben": "dig", "aufschuetten": "heap", "schwimmen": "swim", "tauchen": "dive", "klettern": "climb",
    "ablegen": "drop", "pflanzen": "plant", "feuer": "fire", "experimentieren": "experiment", "untersuchen": "examine",
    "benennen": "name", "zettel": "note", "verwandeln": "transform", "erfinden": "invent", "sterben": "die",
    "bleiben": "stay", "reden": "talk", "helfen": "help", "geben": "give", "nehmen": "take", "kuscheln": "cuddle",
    "aergern": "tease", "bitten": "ask", "zeigen": "show"}
STOFFE = {
    "holz": "wood", "stein": "stone", "sand": "sand", "lehm": "clay", "faser": "fiber", "muschel": "shell",
    "ziegel": "brick", "glas": "glass", "seil": "rope", "farbe": "paint", "kohle": "charcoal",
    "leuchtstoff": "glowpaste", "papier": "paper", "klangspiel": "windchime", "beere": "berry", "samen": "seed",
    "pilz": "mushroom", "erde": "soil"}
NATUR = {"baum": "tree", "busch": "bush", "blume": "flower", "schilf": "reeds", "feuer": "fire",
         "strandgut": "flotsam", "kiste": "box", "zettel": "note", "grab": "grave", "spur": "mark", "werk": "work",
         "stein": "stone", "pilz": "mushroom"}
ORTE = {"meer links": "sea left", "meer rechts": "sea right", "meer": "sea", "strand": "beach", "wiese": "meadow",
        "hügel": "hill", "wald": "forest", "klippe": "cliff", "links": "left", "rechts": "right",
        "seicht": "shallow", "tief": "deep", "himmel": "sky", "ich": "me", "alle": "all"}
WETTER = {"klar": "clear", "wolkig": "cloudy", "regen": "rain", "sturm": "storm", "wind": "wind", "nebel": "fog"}
ZEITEN = {"morgen": "morning", "tag": "day", "abend": "evening", "nacht": "night"}
ZUEGE = {"neugier": "curiosity", "mut": "courage", "verspieltheit": "playfulness", "ordnungssinn": "tidiness",
         "geselligkeit": "sociability", "sturheit": "stubbornness", "zerstoerungslust": "destructiveness",
         "schwermut": "melancholy"}
MERKMALE = {"koerper": "body", "ohren": "ears", "schwanz": "tail", "kopfschmuck": "head", "beine": "legs",
            "augen": "eyes", "muster": "pattern", "groesse": "size", "farbe": "color", "bauchfarbe": "belly color"}
FORMEN = {"rund": "round", "lang": "long", "tropfen": "drop", "zottig": "shaggy", "keine": "none", "spitz": "pointed",
          "blatt": "leaf", "keiner": "none", "kurz": "short", "buschig": "bushy", "flosse": "fin", "nichts": "nothing",
          "hoerner": "horns", "fuehler": "antennae", "pilz": "mushroom", "bluete": "blossom", "geweih": "antlers",
          "punkt": "dot", "gross": "big", "drei": "three", "keines": "none", "flecken": "spots",
          "streifen": "stripes", "sterne": "stars", "klein": "small", "mittel": "medium"}
TRAUM = {"meer": "sea", "welle": "wave", "fisch": "fish", "stern": "star", "mond": "moon", "sonne": "sun",
         "wolke": "cloud", "regen": "rain", "blitz": "lightning", "baum": "tree", "blume": "flower", "stein": "stone",
         "feuer": "fire", "muschel": "shell", "beere": "berry", "pilz": "mushroom", "vogel": "bird", "haus": "house",
         "zettel": "note", "kiste": "box", "auge": "eye", "herz": "heart", "spirale": "spiral", "leiter": "ladder"}
SPUREN = {"haufen": "heap", "kreis": "circle", "kerbe": "notch", "linie": "line", "punkt": "dot", "zeichen": "sign"}
TEILFORMEN = {"rechteck": "rectangle", "kreis": "circle", "dreieck": "triangle", "linie": "line", "bogen": "arch"}
EIGEN = {"spitz": "pointed", "scharf": "sharp", "flach": "flat", "hohl": "hollow", "lang": "long", "schwer": "heavy",
         "dicht": "watertight", "durchsichtig": "transparent", "leicht": "light", "leuchtend": "glowing",
         "biegsam": "flexible"}
WERKZEUG = {"graben": "digging", "tragen": "carrying", "klettern": "climbing", "hauen": "hitting",
            "schneiden": "cutting", "schwimmen": "swimming", "luft": "air", "sehen": "seeing"}
TOENE = {"liebevoll": "loving", "freundlich": "friendly", "neutral": "neutral", "traurig": "sad", "frech": "cheeky",
         "wuetend": "angry"}
WIRKUNG = {"wachsen": "grow", "schrumpfen": "shrink", "entfernen": "remove", "haeufeln": "heap", "graben": "dig"}
AMPEL = {"gruen": "green", "gelb": "yellow", "rot": "red"}

# Für die Anzeige zuerst die Handlungen, dann alles andere (bei gleichen Kennungen gilt die erste Bedeutung)
_ALLE = {}
for _t in (HANDLUNGEN, STOFFE, NATUR, ORTE, WETTER, ZEITEN, ZUEGE, TRAUM, SPUREN, TEILFORMEN, EIGEN, FORMEN, TOENE):
    for _k, _v in _t.items():
        _ALLE.setdefault(_k, _v)


def W(wort, tabelle=None):
    """Ein Wort der Welt zum Anzeigen (klein geschrieben)."""
    if SPRACHE != "en" or wort is None:
        return wort
    return (tabelle or _ALLE).get(wort, wort)


def N(wort, tabelle=None):
    """Ein Wort der Welt als Hauptwort: deutsch gross geschrieben, englisch klein."""
    if wort is None:
        return ""
    return W(wort, tabelle) if SPRACHE == "en" else str(wort).capitalize()


def mehrzahl(wort):
    """Englische Mehrzahl eines Weltworts (berry -> berries)."""
    if wort.endswith("y") and not wort.endswith(("ay", "ey", "oy")):
        return wort[:-1] + "ies"
    if wort.endswith(("s", "sh", "ch", "x")):
        return wort + "es"
    return wort + "s"


def ID(wort, tabelle=None):
    """Ein Wort vom Gehirn zurück zur deutschen Kennung. Kennt auch die englische Mehrzahl.
    Deutsche Kennungen bleiben, wie sie sind."""
    s = str(wort or "").strip().lower()
    t = tabelle or _ALLE
    if s in t:
        return s
    for k, v in t.items():
        if s in (v, mehrzahl(v), v.replace(" ", ""), v.replace(" ", "_")):
            return k
    return s


def finde(text, tabelle, reihe=None):
    """Welche Kennung aus der Tabelle im Text vorkommt, deutsch oder englisch (erste nach reihe)."""
    s = str(text or "").lower()
    for k in (reihe or tabelle):
        v = tabelle.get(k, k)
        if k in s or (re.search(r"\b%s" % re.escape(v), s) if v else False):
            return k
    return None


def alle_woerter():
    """Alle Wörter für die Ansicht im Browser (nur auf Englisch nötig)."""
    out = dict(_ALLE)
    out.update({"merkmal:" + k: v for k, v in MERKMALE.items()})
    out.update({"form:" + k: v for k, v in FORMEN.items()})
    out.update({"werkzeug:" + k: v for k, v in WERKZEUG.items()})
    from welt import tun      # Handlungen als Tätigkeit: «tun:sammeln» -> «gathering»
    out.update({"tun:" + k: tun(k) for k in HANDLUNGEN})
    return out
