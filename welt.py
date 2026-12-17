"""Die Welt: Gelände, Wetter, Gezeiten, Pflanzen, Bauwerke und das Wesen selbst.

Die Welt gibt dem Wesen keinen Auftrag. Sie hat nur Regeln, und das Wesen
erfährt die Folgen seiner Handlungen.
"""
import json
import math
import os
import random
import re
import traceback
import shutil
import time

from gesellschaft import Gesellschaft, PERSOENLICH, SOZIAL, SOZIAL_PASSUNG
import sprache
from sprache import T, W, N, ID, en, finde

BREITE, HOEHE = 1200, 360
MEER = 90                      # mittlerer Meeresspiegel
GEH_MIN, GEH_MAX = 158, 1132   # das ganze sichtbare Rechteck, auch das Meer an beiden Rändern
BODEN_MIN, BODEN_MAX = 8, 300   # so tief lässt sich graben, so hoch aufschütten
DINGE_MAX = 12                  # so viel kann es tragen, der Rest bleibt liegen
TEMPO = 26.0                   # Gehtempo in Pixeln pro Sekunde
RUH_MIN = 180           # so lange ruht eine Handlung nach drei Fehlschlägen in Folge (Inselminuten)
REIF_ESSEN = .2                # Beeren und Pilze trägt auch eine welke Pflanze noch, nur ein Keimling nicht
# Schwere Arbeit braucht mehr Kraft und macht hungriger, Ruhe spart (Stoffwechsel)
SCHWER = {"graben": 1.0, "aufschuetten": 1.0, "bauen": .7, "umbauen": .6, "abreissen": .6}
# (Klettern und Tauchen kosten einmal beim Gelingen, Schwimmen über das Strampeln im tiefen Wasser)
LEICHT = ("ruhen", "betrachten")
# Verborgene Entwicklung: Wie ein Wesen lebt, formt langsam seinen Körper. Das Wesen erfährt diese Regeln nie,
# es spürt nur etwas. (Anlage, Schwelle in Stunden oder Anzahl, Merkmal, Schritte, Empfindung vorher, Empfindung danach)
ENTWICKLUNG = [
    ("wasser", 4.0, "schwanz", ["flosse"], "Im Wasser gleitest du heute seltsam leicht.",
     "Dein Schwanz ist breit und flach geworden."),
    ("klettern", 4.0, "beine", ["4", "6"], "Deine Glieder kribbeln, als wollten sie greifen.",
     "Dir sind neue Beine gewachsen."),
    ("nacht", 10.0, "augen", ["gross", "drei"], "Im Dunkeln siehst du mehr als früher.",
     "Deine Augen haben sich verändert. Die Nacht ist heller für dich."),
    ("kaelte", 12.0, "koerper", ["zottig"], "Dein Rücken fühlt sich dichter an.",
     "Dir ist ein dichtes, zottiges Fell gewachsen."),
    ("arbeit", 5.0, "groesse", ["mittel", "gross"], "Deine Glieder fühlen sich schwer und kräftig an.",
     "Du bist grösser geworden."),
    ("pilz", 6.0, "kopfschmuck", ["pilz"], "Auf deinem Kopf juckt es.",
     "Auf deinem Kopf wächst jetzt ein kleiner Pilz."),
    ("licht", 4.0, "muster", ["sterne"], "Deine Haut schimmert seltsam.",
     "Auf deiner Haut sind helle Punkte erschienen, wie Sterne."),
    ("sonne", 6.0, "ohren", ["blatt"], "In der Sonne fühlst du dich heute satt und warm.",
     "Deine Ohren sind grün und flach geworden, wie Blätter."),
]

EIGENSCHAFTEN = ["neugier", "mut", "verspieltheit", "ordnungssinn",
                 "geselligkeit", "sturheit", "zerstoerungslust", "schwermut"]

MATERIALFARBE = {
    "holz": "#8a5f3c", "stein": "#8b8f94", "sand": "#d9c08a", "lehm": "#a9674a",
    "faser": "#a8a860", "muschel": "#ecd9cf", "ziegel": "#b5523b", "glas": "#9fd3d6",
    "seil": "#c2a36b", "farbe": "#b23a6f", "kohle": "#35322f", "leuchtstoff": "#9df0c0",
    "papier": "#eee6d2", "klangspiel": "#c9d6df"}
WERKE_MAX = 100     # so viel trägt die Insel (das Wesen erfährt es, wenn es so weit ist)
NATUR_MAX = 160
BAUSTOFFE = list(MATERIALFARBE)

REZEPTE = {  # (a, b): (Ergebnis, braucht Feuer). Das Wesen kennt sie nicht.
    ("kohle", "sand"): ("glas", True), ("holz", "lehm"): ("ziegel", True),
    ("holz", "holz"): ("kohle", True), ("faser", "faser"): ("seil", False),
    ("beere", "lehm"): ("farbe", False), ("muschel", "pilz"): ("leuchtstoff", False),
    ("faser", "holz"): ("papier", False), ("muschel", "seil"): ("klangspiel", False)}

MERKMALE = {
    "koerper": ["rund", "lang", "tropfen", "zottig"],
    "ohren": ["keine", "spitz", "rund", "lang", "blatt"],
    "schwanz": ["keiner", "kurz", "buschig", "lang", "flosse"],
    "kopfschmuck": ["nichts", "hoerner", "fuehler", "pilz", "bluete", "geweih"],
    "beine": ["2", "4", "6"],
    "augen": ["punkt", "gross", "drei"],
    "muster": ["keines", "flecken", "streifen", "sterne"],
    "groesse": ["klein", "mittel", "gross"],
    "farbe": None, "bauchfarbe": None}

FARBNAMEN = {"rot": "#b8473d", "orange": "#d98243", "gelb": "#d9b64a", "grün": "#5f9a63",
             "gruen": "#5f9a63", "türkis": "#4aa39b", "blau": "#4c79ab", "violett": "#7d66ad",
             "lila": "#7d66ad", "rosa": "#d38aa2", "braun": "#85603f", "weiss": "#e9e6dc",
             "schwarz": "#37343d", "grau": "#8a8d93", "moos": "#75853f", "sand": "#d3bd8c",
             # dieselben auf Englisch (erst nach den deutschen, damit alte Wörter gleich bleiben)
             "red": "#b8473d", "yellow": "#d9b64a", "green": "#5f9a63", "turquoise": "#4aa39b",
             "blue": "#4c79ab", "purple": "#7d66ad", "pink": "#d38aa2", "brown": "#85603f",
             "white": "#e9e6dc", "black": "#37343d", "grey": "#8a8d93", "gray": "#8a8d93", "moss": "#75853f"}

AKTIONEN = {
    "gehen": "an einen Ort gehen (ziel)",
    "sammeln": "etwas sammeln (was: holz, stein, sand, faser, muschel, beere, samen, pilz)",
    "essen": "Beeren, Pilze oder selbst Zubereitetes essen (was)",
    "schlafen": "sich hinlegen und schlafen",
    "ruhen": "nichts tun und da sein",
    "betrachten": "etwas in Ruhe anschauen (ziel: #Nummer, himmel, meer)",
    "spielen": "spielen, womit auch immer (text: wie)",
    "bauen": "etwas Neues erschaffen (was: Name, text: wie es aussehen soll, ziel: wo, oder #Nummer um darauf zu bauen; nennst du ein Ding, das du trägst, wird es eingebaut)",
    "umbauen": "ein Werk verändern, auch eines von anderen (ziel: #Nummer, text: wie)",
    "abreissen": "ein Werk, einen Baum oder Stein zerstören, gibt Material (ziel: #Nummer), "
                 "oder ein Ding, das du bei dir trägst, auseinandernehmen (was: sein Name)",
    "aufstellen": "ein Ding aus deinem Besitz aufstellen (was: Ding, ziel: wo)",
    "graben": "ein Loch oder einen Graben graben, gibt Lehm oder Sand (ziel: wo), auch tief in den Untergrund",
    "aufschuetten": "Boden aufschütten, braucht Lehm, Sand oder Stein: ein Hügel, ein Damm, im Meer sogar neues Land "
                    "(ziel: wo, z.B. meer links oder meer rechts). Je mehr Material, desto höher",
    "schwimmen": "ins Meer hinaus schwimmen (ziel: links oder rechts)",
    "tauchen": "im Meer unter die Oberfläche gehen, bis zum Grund (ziel: links oder rechts, dazu seicht oder tief)",
    "klettern": "auf einen Baum oder ein Werk hinaufklettern und von oben schauen (ziel: #Nummer)",
    "ablegen": "ein Ding, das du trägst, hinlegen, wo du bist (was: sein Name). Du kannst es später wieder aufheben",
    "pflanzen": "Samen pflanzen (ziel: wo, was: baum, busch oder blume)",
    "feuer": "ein Feuer machen (2 Holz) oder an einem brennenden Feuer 1 Holz nachlegen (ziel: wo)",
    "experimentieren": "zwei Materialien zusammenbringen und schauen, was passiert (was: «a+b»)",
    "untersuchen": "Strandgut, Kiste oder Zettel untersuchen (ziel: #Nummer)",
    "benennen": "einem Ort, einem Werk oder dir selbst einen Namen geben (ziel: #Nummer, ort oder ich, text: Name)",
    "zettel": "dem Menschen hinter dem Himmel einen Zettel schreiben (text)",
    "verwandeln": "deinen Körper ein wenig verändern (was: Merkmal, text: wie)",
    "erfinden": "etwas tun, das es hier noch nicht gibt, ganz nach deiner Idee (was: kurzer Name dafür, "
                "text: was du genau tust, ziel: wo)",
    "sterben": "dein Leben hier beenden, endgültig (text: was du zum Abschied sagst). Bis zum nächsten Morgen "
               "kannst du es dir noch anders überlegen",
    "bleiben": "doch weiterleben und den Abschied absagen"}
# Diese entstehen nur mit LLM oder in besonderen Lagen, der Instinkt wählt sie nie
NUR_GEIST = {"erfinden", "sterben", "bleiben"}
SPURFORMEN = ["haufen", "kreis", "kerbe", "linie", "punkt", "zeichen"]

# Wie gut passt eine Handlung zu welchem Charakterzug (nur fürs Bauchgefühl)
PASSUNG = {
    "gehen": {"neugier": .5}, "sammeln": {"ordnungssinn": .4}, "ruhen": {"schwermut": .4},
    "betrachten": {"schwermut": .5, "neugier": .3}, "spielen": {"verspieltheit": .9},
    "bauen": {"ordnungssinn": .5, "sturheit": .3}, "umbauen": {"ordnungssinn": .5, "sturheit": .3},
    "abreissen": {"zerstoerungslust": 1.0}, "aufstellen": {"ordnungssinn": .4},
    "graben": {"neugier": .3, "zerstoerungslust": .4}, "aufschuetten": {"sturheit": .5},
    "schwimmen": {"mut": .5, "verspieltheit": .4}, "tauchen": {"mut": .7, "neugier": .6},
    "klettern": {"mut": .6, "neugier": .4}, "ablegen": {"ordnungssinn": .4},
    "pflanzen": {"ordnungssinn": .3, "schwermut": .2}, "feuer": {"mut": .5},
    "experimentieren": {"neugier": .9, "mut": .2}, "untersuchen": {"neugier": .9},
    "zettel": {"geselligkeit": .9}, "verwandeln": {"mut": .6, "verspieltheit": .3}}
PASSUNG.update(SOZIAL_PASSUNG)

STRANDGUT = ["eine leere Flasche", "ein einzelner Stiefel", "ein Stück Segeltuch",
             "ein verbeulter Topf", "eine Glaskugel", "ein Knäuel Fischernetz",
             "ein Ruder", "eine rostige Glocke", "ein kleiner Spiegel", "ein Holzrahmen",
             "ein blauer Knopf", "ein alter Schirm", "eine Trommel ohne Fell", "ein Zahnrad"]

FUNDE = ["eine Riesenmuschel mit einer Perle", "ein Stein mit einem Loch in der Mitte", "ein Seestern aus Glas",
         "eine versiegelte Flasche mit einem leeren Blatt", "ein Stück Bernstein", "ein grüner Kompass ohne Nadel",
         "ein Schlüssel ohne Schloss", "ein versteinertes Schneckenhaus"]
# Wie wichtig ein Erlebnis ist (1 bis 10), nach Stichworten. Ohne LLM die einzige Bewertung,
# mit LLM nur der Vorschlag: In der Nacht benotet das Wesen seine Erlebnisse selbst.
WICHTIG = [("gestorben", 10), ("beschlossen zu gehen", 9), ("erfunden", 7), ("ging schief", 6),
           ("Blitz", 8), ("grüne Lichter", 8), ("Zettel gefunden", 8), ("Hang abgerutscht", 7), ("Seltenes", 7),
           ("geholt", 7), ("umgeworfen", 7), ("Stimme aus dem Himmel", 7), ("geworden!", 7), ("verändert", 7),
           ("Werk war weg", 6), ("höher als sonst", 6), ("leuchten", 6), ("Namen vergeben", 6),
           ("vom Himmel gefallen", 5), ("gebaut", 5), ("gefunden", 5), ("zum Vorschein", 5), ("Regenbogen", 5),
           ("Sternschnuppen", 5), ("Trockenzeit beginnt", 5), ("Sturm hat dich", 5), ("Zettel geschrieben", 5),
           ("umgebaut", 4), ("zerstört", 4), ("Sturm bricht", 4), ("aufgestellt", 4), ("geschickter", 3),
           ("Matsch", 3), ("Fast wäre", 3), ("gesammelt", 1), ("gegessen", 1), ("legst dich", 1),
           ("Augen zugefallen", 1), ("ausgeschlafen", 1), ("eingeschlafen", 1), ("neuer Tag", 1),
           ("ging so nicht", 1), ("nichts mehr zu holen", 1)]


# Was von aussen kommt und ein Wesen aus seinem Tun reisst: Es denkt bald neu nach, ein Plan bricht ab.
REIZE = ("Blitz", "Sturm bricht", "vom Himmel gefallen", "Hang abgerutscht", "Das Meer hat", "umgeworfen",
         "Stimme aus dem Himmel", "grüne Lichter", "Seltenes", "höher als sonst", "abgerissen!", "hat dir",
         "hat dich geärgert", "sagt zu dir", "hat dich geweckt", "Kaltes Wasser", "Hunger hat dich", "ist gestorben",
         "Werk war weg", "zum Vorschein", "Jemand war daran", "fremdes Wesen", "sagt zu allen", "ruft dich",
         "bittet dich", "umgebaut!", "wollte dir")


# Dieselben Stichworte in den englischen Sätzen (sprache_en.TEXTE)
WICHTIG_EN = [("has died", 10), ("decided to go", 9), ("invented", 7), ("went wrong", 6),
              ("lightning", 8), ("green lights", 8), ("found a note", 8), ("hillside slid", 7), ("something rare", 7),
              ("has taken", 7), ("knocked it over", 7), ("voice from the sky", 7), ("became", 7), ("changed", 7),
              ("work was gone", 6), ("higher than usual", 6), ("glow", 6), ("gave a name", 6),
              ("fell from the sky", 5), ("built", 5), ("found", 5), ("came to light", 5), ("rainbow", 5),
              ("shooting stars", 5), ("dry season begins", 5), ("storm woke", 5), ("wrote a note", 5),
              ("rebuilt", 4), ("destroyed", 4), ("storm breaks", 4), ("placed", 4), ("more skilled", 3),
              ("mush", 3), ("almost", 3), ("gathered", 1), ("you ate", 1), ("lie down", 1),
              ("eyes fell shut", 1), ("slept enough", 1), ("fell asleep", 1), ("new day", 1),
              ("did not work", 1), ("nothing left", 1)]
REIZE_EN = ("ightning", "storm breaks", "fell from the sky", "hillside slid", "The sea has", "knocked",
            "voice from the sky", "reen lights", "something rare", "higher than usual", "demolished!", "gave you", "from you!",
            "teased you", "says to you", "woke you", "Cold water", "Hunger woke", "has died", "work was gone",
            "came to light", "Someone had been", "strange creature", "says to everyone", "calls you", "asks you",
            "rebuilt!", "tried to take", "wanted to")


def wichtigkeit(text):
    for wort, note in WICHTIG:
        if wort in text:
            return note
    t = text.lower()
    for wort, note in WICHTIG_EN:
        if wort.lower() in t:
            return note
    return 2


def ist_reiz(text):
    return any(r in text for r in REIZE) or any(r in text for r in REIZE_EN)


# Werkzeuge: Welche Dinge wobei helfen, nach festen Regeln. Das Wesen kennt sie nicht und muss selbst
# darauf kommen, ein Ding zu benutzen (es im Entscheid nennen), oder es merkt es zufällig.
# Werkzeuge wirken über ihre Eigenschaften, nicht über ihren Namen. Die Eigenschaften spürt das Wesen
# (lang, hohl, scharf ...), wofür sie taugen, muss es selbst herausfinden.
DING_EIGEN = [
    ("spitz", r"spitz|stachel|nadel|dorn|zahn|horn|pfeil|speer|pflock|zacke|gabel|"
              r"point|spike|needle|thorn|tooth|arrow|spear|\bpeg|fork|\bstake"),
    ("scharf", r"scharf|klinge|messer|axt|beil|s(ä|ae)ge|scherbe|splitter|schneid|"
               r"sharp|blade|knife|\baxe|hatchet|\bsaw|shard|splinter|cutter"),
    ("flach", r"flach|brett|platte|schaufel|spaten|l(ö|oe)ffel|schale|paddel|ruder|scheibe|blatt|kelle|muschel|harke|"
              r"flat|board|plank|plate|shovel|spade|spoon|bowl|paddle|\boar\b|disc|disk|leaf|trowel|shell|rake"),
    ("hohl", r"hohl|eimer|k(ü|ue)bel|korb|sack|tasche|topf|schale|beutel|kanne|becher|krug|gef(ä|ae)ss|schneckenhaus|"
             r"muschel|flasche|kokos|rohr|halm|schlauch|blase|r(ö|oe)hre|tr(ö|oe)te|trompete|"
             r"hollow|bucket|pail|basket|\bsack|\bbag|\bpot\b|pouch|\bjug|\bcup\b|mug|vessel|snail|shell|bottle|"
             r"coconut|pipe|\btube|straw|hose|bladder|trumpet|horn"),
    ("lang", r"lang|seil|strick|leiter|stange|stab|stock|\bast|ranke|schnur|faden|kette|haken|stiel|spaten|schaufel|"
             r"harke|speer|rohr|halm|schlauch|paddel|ruder|grabstock|"
             r"long|rope|cord|ladder|\bpole|\brod\b|stick|branch|vine|string|thread|chain|hook|handle|spade|shovel|"
             r"rake|spear|pipe|straw|hose|paddle|\boar\b|staff"),
    ("schwer", r"schwer|hammer|keule|faustkeil|stein|kiesel|klotz|brocken|schlegel|amboss|"
               r"heavy|hammer|club|stone|pebble|\brock|block|\blump|mallet|anvil"),
    ("dicht", r"dicht|flasche|blase|schlauch|verschlossen|versiegelt|harz|wachs|korken|deckel|"
              r"watertight|sealed|bottle|bladder|hose|resin|\bwax|cork|\blid\b"),
    ("durchsichtig", r"glas|durchsichtig|kristall|linse|lupe|brille|maske|klar|"
                     r"glass|transparent|crystal|\blens|magnif|goggles|spectacles|mask|clear"),
    ("leicht", r"leicht|kork|flo(ss|ß)|boot|brett|schwimm|reifen|feder|treib|paddel|ruder|bambus|"
               r"light|cork|raft|boat|board|float|\bring\b|feather|drift|paddle|\boar\b|bamboo"),
    ("leuchtend", r"leucht|lampe|kerze|fackel|laterne|gl(ü|ue)h|glow|lamp|candle|torch|lantern|shin"),
    ("biegsam", r"seil|strick|faser|ranke|schnur|biegsam|geflochten|netz|faden|leiter|liane|"
                r"rope|cord|fib(er|re)|vine|string|flexible|woven|braided|\bnet\b|thread|ladder|liana"),
]
# Wer ein Ding eigens für etwas gemacht hat, gibt ihm oft den Zweck im Namen
ZWECK_WORT = [(r"\bgrab|buddel|\bdig", "graben"), (r"\btrag|\bsammel|\bcarr|gather", "tragen"),
              (r"kletter|\bsteig|\bclimb", "klettern"),
              (r"\bhau|\bschlag|\bklopf|\bhit|\bknock|\bpound", "hauen"),
              (r"\bschneid|\bs(ä|ae)g|\bcut|\bsaw", "schneiden"),
              (r"\bschwimm|paddel|ruder|\bswim|paddle", "schwimmen"), (r"\btauch|\batem|\bdiv|breath", "luft"),
              (r"\bseh|\bguck|\bschau(?!fel)|lupe|\bsee|\blook|\bspy", "sehen")]
NUTZEN = {"graben": {"graben"}, "aufschuetten": {"graben", "tragen"}, "sammeln": {"tragen", "schneiden"},
          "klettern": {"klettern"}, "abreissen": {"hauen", "schneiden"}, "bauen": {"hauen"},
          "umbauen": {"hauen"}, "schwimmen": {"schwimmen"}, "tauchen": {"sehen", "luft", "schwimmen"}}


def ding_eigenschaften(name, bild=""):
    """Was man an einem Ding spürt: lang, hohl, scharf ... aus Name und Beschreibung."""
    s = (str(name) + " " + str(bild or "")).lower()
    return [e for e, muster in DING_EIGEN if re.search(muster, s)]


# Was ein Stoff an Eigenschaften hergibt, wenn man daraus etwas macht. Mit Feuer: gebrannter Lehm, Glas aus Sand.
STOFF_EIGEN = {"holz": {"lang", "flach", "leicht", "hohl"}, "stein": {"schwer", "spitz", "scharf", "flach"},
               "faser": {"biegsam", "lang", "leicht"}, "muschel": {"scharf", "flach", "hohl"}, "lehm": {"hohl", "schwer"},
               "sand": {"schwer"}, "kohle": {"leuchtend"}, "leuchtstoff": {"leuchtend"}, "samen": set(), "beere": set(),
               "pilz": set()}
MIT_FEUER = {"lehm": {"dicht"}, "sand": {"durchsichtig"}}
ESSBAR = {"beere": 28, "pilz": 28, "samen": 6}        # so viel sättigt ein Stück (wie beim Essen), am Feuer ×1,4


# Was die Welt über ein fremdes Ding weiss (Geschenk, Strandgut): wie es in echt ist. Das Wesen spürt nur
# Eigenschaften, wozu es taugt, findet es selbst heraus. Erst nach Regeln geschätzt, dann vom Gehirn genauer.
DING_STOFFE = ("holz", "stein", "faser", "lehm", "sand", "muschel", "glas", "seil", "papier", "ziegel")
ESS_MUSTER = (r"apfel|(ä|ae)pfel|birne|banane|brot|br(ö|oe)tchen|kuchen|keks|beere|pilz|nuss|n(ü|ue)sse|k(ä|ae)se|wurst|"
              r"fisch|honig|schokolade|suppe|\bei\b|eier|frucht|fr(ü|ue)chte|karotte|r(ü|ue)ebe|kartoffel|"
              r"tomate|gurke|mango|kirsche|traube|pizza|sandwich|bonbon|zucker|reis|nudel|essen|mahlzeit|snack|"
              r"m(ü|ue)sli|joghurt|milch|saft|"
              r"apple|pear|banana|bread|\bbun\b|cake|cookie|biscuit|berr|mushroom|\bnut|cheese|sausage|fish|honey|"
              r"chocolate|soup|\begg|fruit|carrot|turnip|potato|tomato|cucumber|cherr|grape|candy|sweet|sugar|rice|"
              r"noodle|pasta|\bfood|\bmeal|muesli|yogh?urt|milk|juice")
STOFF_MUSTER = [("holz", r"holz|\bast\b|brett|stock|stab|stiel|ruder|paddel|korb|kiste|"
                         r"wood|branch|board|plank|stick|\bstaff|handle|\boar\b|paddle|basket|crate|\bbox"),
                ("glas", r"glas|flasche|linse|lupe|spiegel|glass|bottle|\blens|mirror"),
                ("stein", r"stein|kiesel|fels|hammer|amboss|stone|pebble|\brock|hammer|anvil"),
                ("seil", r"seil|strick|schnur|kette|rope|cord|string|chain"),
                ("papier", r"papier|buch|brief|zettel|karte|heft|tagebuch|paper|book|letter|note|card|\bmap\b|diary"),
                ("lehm", r"\bton\b|lehm|krug|topf|vase|tasse|clay|\bjug|\bpot\b|vase|\bcup\b|mug"),
                ("muschel", r"muschel|schneckenhaus|shell"),
                ("faser", r"decke|tuch|\bstoff|wolle|\bsack|\btasche\b|\bnetz|faser|kleid|m(ü|ue)tze|\bschal\b|socke|"
                          r"blanket|cloth|fabric|wool|\bsack|\bbag\b|\bnet\b|fib(er|re)|dress|\bhat\b|scarf|sock")]
FAERBT_MUSTER = r"farbe|tinte|kreide|wachsmal|malstift|filzstift|buntstift|lack|pinsel|paint|\bink\b|chalk|crayon|marker|pencil|varnish|brush|\bdye"


def ding_schaetzen(name):
    """Eine erste Schätzung nach festen Wortregeln, bis das Gehirn das Ding genauer kennt."""
    s = str(name).lower()
    essbar = bool(re.search(ESS_MUSTER, s))
    stoff = next((st for st, m in STOFF_MUSTER if re.search(m, s)), "")
    faerbt = ""
    if re.search(FAERBT_MUSTER, s):
        faerbt = next((f for k, f in FARBNAMEN.items() if k in s), MATERIALFARBE["farbe"])
        stoff = ""
    return {"eigen": ding_eigenschaften(name), "satt": 25 if essbar else 0, "stoff": "" if essbar else stoff,
            "brennt": essbar or stoff in ("holz", "papier", "faser", "seil"), "faerbt": faerbt, "geschaetzt": True}


def ding_vereinen(regel, llm):
    """Wortregeln und Gehirn zusammen: Klare Wörter (Farbe, Apfel, Lampe) gelten immer, das Gehirn ergänzt.
    Leuchten und Durchsichtigsein nimmt die Welt dem Gehirn nur ab, wenn das Wort es auch sagt."""
    stoff = str(llm.get("stoff") or "").lower()
    stoff = stoff if stoff in DING_STOFFE else ""
    eigen = set(regel["eigen"]) | {e for e in llm.get("eigen", []) if e not in ("leuchtend", "durchsichtig")}
    essbar = regel["satt"] > 0 or (llm.get("satt", 0) > 0 and not stoff and not regel["stoff"])
    return {"eigen": sorted(eigen), "satt": max(regel["satt"], llm.get("satt", 0)) if essbar else 0,
            "stoff": "" if (regel["faerbt"] or essbar) else (regel["stoff"] or stoff),
            "brennt": regel["brennt"] if regel["stoff"] or essbar else bool(llm.get("brennt")) or stoff in ("holz", "papier", "faser", "seil"),
            "faerbt": regel["faerbt"] or llm.get("faerbt", "")}


def werkzeugarten(name, bild="", eigen=None):
    """Wofür ein Ding als Werkzeug taugt, aus seinen Eigenschaften (eine Menge, oft leer).
    eigen: die festen Eigenschaften eines selbst gemachten Dings. Dann zählt nur, was sein Material hergab."""
    e = set(ding_eigenschaften(name, bild)) if eigen is None else set(eigen)
    s = (str(name) + " " + str(bild or "")).lower() if eigen is None else ""
    arten = set()
    if "flach" in e and ("lang" in e or "spitz" in e):
        arten.add("graben")
    if ("spitz" in e and "lang" in e) or ("flach" in e and "hohl" in e):
        arten.add("graben")
    if "hohl" in e and not ("lang" in e and "dicht" in e):
        arten.add("tragen")
    if ("lang" in e and "biegsam" in e) or "leiter" in s or "haken" in s:
        arten.add("klettern")
    if "schwer" in e:
        arten.add("hauen")
    if "scharf" in e:
        arten.add("schneiden")
    if "leicht" in e and ("flach" in e or "hohl" in e or re.search(r"flo(ss|ß)|boot|reifen", s)):
        arten.add("schwimmen")
    if "durchsichtig" in e or "leuchtend" in e:
        arten.add("sehen")
    if "hohl" in e and ("dicht" in e or "lang" in e):
        arten.add("luft")
    for muster, art in ZWECK_WORT:
        if s and re.search(muster, s):
            arten.add(art)
    return arten


ORTE = {"meer links": 180, "meer rechts": 1120, "meer": 235, "strand": 330, "wiese": 510, "hügel": 735,
        "wald": 905, "klippe": 1070}

# Neigungen: was das Wesen aus Erfahrung mag oder nicht mag. Nichts ist vorgegeben, alles kann sich wieder ändern.
MAG_AB, MAG_BIS = 1.4, .6          # ab hier mag es etwas, darunter nicht mehr (Abstand, damit es nicht flackert)
NICHT_AB, NICHT_BIS = -1.2, -.4
BEDARF_AB, BEDARF_N = 2.0, 12      # so stark und so oft erlebt, wird aus Mögen ein Bedürfnis
BEDARF_MAX = 3
BEDARF_ARTEN = ("ort", "essen", "stoff", "ding", "tun")    # nur, was es selbst suchen oder tun kann
WECHSEL_TAGE = 3                   # so lange hält eine Neigung mindestens, bevor sie wieder kippen kann
WUNSCH_MAX = 4
WETTERWORT = {"klar": "klares Wetter", "wolkig": "Wolken", "regen": "Regen", "sturm": "Sturm", "wind": "Wind",
              "nebel": "Nebel"}
ZEITWORT = {"morgen": "Morgenstunden", "tag": "helle Tagesstunden", "abend": "Abendstunden", "nacht": "die Nacht"}


ARTIKEL = r"^(ein|eine|einer|einem|einen|der|die|das|den|dem|a|an|the|some)\s+"


def _ohne_artikel(t):
    return re.sub(ARTIKEL, "", t.strip(), flags=re.I)


def ist_teile(ding):
    """Bruchstücke eines Dings: «Teile von «…»» oder «parts of «…»»."""
    s = str(ding)
    return s.startswith("Teile von") or s.lower().startswith("parts of")


def tun(a):
    """Eine Handlung als Wort im Satz: «Sammeln» oder «gathering»."""
    if not en():
        return a.capitalize()
    besonders = {"feuer": "making a fire", "zettel": "writing a note", "sterben": "dying", "aufschuetten": "heaping up ground",
                 "ablegen": "putting down", "kuscheln": "cuddling", "aergern": "teasing"}
    if a in besonders:
        return besonders[a]
    v = sprache.HANDLUNGEN.get(a, a)
    v = v.split()[0]
    if v.endswith("e") and not v.endswith("ee"):
        v = v[:-1]
    elif re.search(r"[^aeiou][aeiou][bdgmnpt]$", v) and len(v) <= 4:
        v += v[-1]
    return v + "ing"


def stoff_im(stoff, text):
    """Ob ein Stoff in einem Text erwähnt ist, deutsch oder englisch."""
    s = str(text or "").lower()
    e = sprache.STOFFE.get(stoff, stoff)
    return stoff in s or e in s or sprache.mehrzahl(e) in s


def ist_gemischt(ding):
    """Zusammengesetzt aus zwei Dingen («… mit …» oder «… with …»)."""
    return " mit " in ding or " with " in ding


def dingkern(name):
    """Verbundene Dinge behalten kurze Namen: «ein Schneckenhaus mit Ast mit …» -> «Schneckenhaus»."""
    t = re.sub(r"«[^»]*»", lambda m: _ohne_artikel(m.group(0)[1:-1]).split()[-1] if m.group(0)[1:-1].split() else "", name)
    t = _ohne_artikel(re.split(r" (?:mit|und|ohne|with|and|without) ", t)[0])
    return kurz(t, 40) or "Ding"


def dingwort(name):
    """Das Hauptwort eines Dings: «Teile von «ein seltsam geformter Ast»» -> «Ast-Teilen»."""
    m = re.match(r"(?:Teile von|[Pp]arts of) «(.+)»", name)
    if m:
        return dingwort(m.group(1)) + (" parts" if en() else "-Teilen")
    w = dingkern(name).split()
    if en():
        return w[-1] if w else "thing"
    return w[-1][0].upper() + w[-1][1:] if w else "Ding"


def neigung_wort(k):
    """«ort:wald» -> «Zeit im Wald» usw. Passt in Sätze wie «Du magst …» und «Du brauchst …»."""
    art, _, was = k.partition(":")
    if en():
        return _neigung_en(art, was)
    if art == "ort":
        bei = {"wald": "im Wald", "meer": "im Meer", "strand": "am Strand", "wiese": "auf der Wiese",
               "hügel": "auf dem Hügel", "klippe": "auf der Klippe"}.get(was, "bei «%s»" % was)
        return "Zeit " + bei
    if art == "wetter":
        return WETTERWORT.get(was, was)
    if art == "zeit":
        return ZEITWORT.get(was, was)
    if art == "essen":
        return (was.capitalize() + ("n" if was.endswith("e") else "e")) + " essen"
    if art == "stoff":
        return {"muschel": "Muscheln", "beere": "Beeren", "pilz": "Pilze", "stein": "Steine", "samen": "Samen",
                "faser": "Fasern"}.get(was, was.capitalize()) + " sammeln"
    if art == "ding":
        return "«%s»" % was
    if art == "tun":
        return was.capitalize()
    return was


def _neigung_en(art, was):
    if art == "ort":
        bei = {"wald": "in the forest", "meer": "in the sea", "strand": "on the beach", "wiese": "on the meadow",
               "hügel": "on the hill", "klippe": "on the cliff"}.get(was, "at «%s»" % was)
        return "time " + bei
    if art == "wetter":
        return {"klar": "clear weather", "wolkig": "clouds", "regen": "rain", "sturm": "storms", "wind": "wind",
                "nebel": "fog"}.get(was, was)
    if art == "zeit":
        return {"morgen": "the morning hours", "tag": "the bright daytime", "abend": "the evening hours",
                "nacht": "the night"}.get(was, was)
    if art == "essen":
        return "eating " + sprache.mehrzahl(W(was))
    if art == "stoff":
        return "gathering " + (W(was) if was in ("sand", "lehm") else sprache.mehrzahl(W(was)))
    if art == "ding":
        return "«%s»" % was
    if art == "tun":
        return W(was)
    return was


def jetzt():
    return time.time()


def kurz(t, n=160):
    t = re.sub(r"\s+", " ", str(t if t is not None else "")).strip().replace("ß", "ss")
    return t[:n]


def farbe(wert, sonst=None):
    s = str(wert or "").strip().lower()
    if re.match(r"^#[0-9a-f]{6}$", s):
        return s
    if re.match(r"^#[0-9a-f]{3}$", s):
        return "#" + "".join(c * 2 for c in s[1:])
    if s in MATERIALFARBE:
        return MATERIALFARBE[s]
    for name, h in FARBNAMEN.items():
        if name in s:
            return h
    return sonst


def zahl(v, sonst=0.0):
    try:
        f = float(v)
        return f if math.isfinite(f) else sonst
    except (TypeError, ValueError):
        return sonst


def gelaende_neu(rnd):
    """Höhenprofil der Insel, Stützpunkte weich verbunden."""
    p = [(0, 28), (120, 40), (200, 66), (250, 80), (330, 94), (400, 109), (470, 121),
         (560, 125), (640, 146), (735, 188), (800, 180), (860, 158), (940, 152),
         (1030, 160), (1078, 154), (1096, 110), (1120, 60), (1200, 30)]
    p = [(x, h + (rnd.uniform(-5, 5) if 420 < x < 1040 else 0)) for x, h in p]
    phase = rnd.uniform(0, 6)
    out = []
    for x in range(BREITE):
        for (x0, h0), (x1, h1) in zip(p, p[1:]):
            if x0 <= x <= x1:
                t = (x - x0) / (x1 - x0)
                t = t * t * (3 - 2 * t)
                h = h0 + (h1 - h0) * t
                break
        h += 1.6 * math.sin(x / 13.0 + phase) + 1.1 * math.sin(x / 5.3 + phase * 2)
        out.append(int(round(h)))
    return out


class Welt(Gesellschaft):
    mitschrift = None       # wird vom Server gesetzt: schreibt den Tag für die Tagesprüfung mit

    def __init__(self, ordner):
        self.ordner = ordner
        self.datei = os.path.join(ordner, "welt.json")
        self.d = None
        self.version = 1       # ändert sich, wenn sich Dinge in der Welt ändern
        self.gel_version = 1   # ändert sich, wenn sich das Gelände ändert
        self.rnd = random.Random()
        self.grund = None      # warum die letzte Handlung nicht ging
        self.vorgabe = None    # echtes Wetter von draussen (z.B. Winterthur), sonst würfelt die Welt
        if os.path.exists(self.datei):
            self.d = self._lies()
            self.version = self.gel_version = int(jetzt())
        if self.d:
            self.d.setdefault("gefaehrten", [])
            for w in [self.d["wesen"]] + self.d["gefaehrten"]:
                self._felder_ergaenzen(w)
            self.wesen_laden()

    def _lies(self):
        """Liest die Welt. Ist die Datei kaputt, wird sie aufgehoben und die letzte stündliche Sicherung genommen."""
        try:
            with open(self.datei, encoding="utf-8") as f:
                d = json.load(f)
            if not isinstance(d, dict) or not isinstance(d.get("wesen"), dict):
                raise ValueError("kein Wesen darin")
            return d
        except (ValueError, OSError) as x:
            kaputt = os.path.join(self.ordner, "welt-kaputt-%d.json" % int(jetzt()))
            os.replace(self.datei, kaputt)
            sicher = os.path.join(self.ordner, "welt-sicherung.json")
            print("welt.json war nicht lesbar (%s). Aufbewahrt als %s." % (x, os.path.basename(kaputt)))
            if os.path.exists(sicher):
                try:
                    with open(sicher, encoding="utf-8") as f:
                        d = json.load(f)
                    if isinstance(d, dict) and isinstance(d.get("wesen"), dict):
                        print("Die stündliche Sicherung wurde geladen.")
                        return d
                except (ValueError, OSError):
                    pass
                print("Auch die Sicherung war nicht lesbar.")
            return None

    def _felder_ergaenzen(self, w):
        """Felder, die ältere Spielstände noch nicht kennen, für jedes Wesen."""
        if isinstance(w.get("plan"), list):      # kurz am 17.12.: Kurz-Plan lag im Feld des Traum-Plans
            w["kurzplan"] = w.pop("plan")
        w.setdefault("geburtstag", 1)
        w.setdefault("lebensdauer", round(self.rnd.uniform(300, 500)))
        w.setdefault("hoehe", 0)
        for k in ("neigungen", "beduerfnisse"):
            w.setdefault(k, {})
        for k in ("wuensche", "wandel"):
            w.setdefault(k, [])
        w.setdefault("wetterherz", {a: round(self.rnd.uniform(-5, 5), 1) for a in WETTERWORT})
        if "briefe" not in w:     # ältere Spielstände: Zettel seit seiner letzten Antwort gelten als gelesen
            post = self.d.get("post", [])
            letzte = max([i for i, p in enumerate(post) if p["von"] == "wesen"] or [-1])
            w["briefe"] = [{"text": kurz(p["text"], 300), "tag": p["tag"], "beantwortet": False}
                           for p in post[letzte + 1:] if p["von"] == "mensch"][-10:]
        if w.get("verwandelt_tag"):     # wer sich schon verwandelt hat, weiss, dass es geht
            w.setdefault("faehigkeiten", ["verwandeln"])

    # ---------- Anfang und Speicherung ----------

    def geburt(self, name, eigenschaften, beschreibung, farbwert):
        r = self.rnd
        zuege = {k: int(max(0, min(100, zahl((eigenschaften or {}).get(k), 50))))
                 for k in EIGENSCHAFTEN}
        self.d = {
            "version": 1, "minuten": 7 * 60.0, "geboren": jetzt(), "gelaende": gelaende_neu(r),
            "wetter": {"art": "klar", "bis": 12 * 60.0, "wind": .25, "naesse": 0.2},
            "naechste_id": 1, "natur": [], "werke": [], "orte": {}, "tagebuch": [],
            "post": [], "ereignisse": [],
            "wesen": self._neues_wesen(name, zuege, beschreibung, farbwert)}
        for art, n, a, b in (("baum", 9, 840, 1040), ("baum", 3, 560, 690), ("busch", 5, 450, 640),
                             ("busch", 3, 780, 1000), ("blume", 12, 440, 800), ("stein", 7, 300, 860),
                             ("pilz", 5, 850, 1040), ("schilf", 6, 385, 440)):
            for _ in range(n):
                self._natur(art, r.uniform(a, b), r.uniform(.55, 1))
        self.wesen_laden()
        self.schreibe(T("Ich bin aufgewacht. Überall ist Wasser, und in der Mitte bin ich."), "geburt")
        self.version += 1
        self.gel_version += 1
        self.speichern()

    def _neues_wesen(self, name, zuege, beschreibung, farbwert):
        r = self.rnd
        return {
            "name": kurz(name, 24), "x": 520.0, "ziel": None, "blick": 1,
            "zustand": "wach", "energie": 85.0, "satt": 75.0, "laune": 65.0, "langeweile": 10.0,
            "eigenschaften": zuege, "beschreibung": kurz(beschreibung, 400),
            # Verborgene Vorlieben: Das Wesen muss selbst herausfinden, was ihm liegt.
            "vorlieben": {a: round(r.uniform(-.2, .2), 2) for a in AKTIONEN},
            "bauchgefuehl": {}, "koennen": {}, "erkenntnisse": [], "rezepte": {},
            "versuche": [], "inventar": {"holz": 3, "samen": 2, "beere": 2}, "dinge": [],
            "vorhaben": "", "gedanke": "", "gefuehl": "neu", "letzte": [], "aktion": None, "briefe": [],
            "neigungen": {}, "beduerfnisse": {}, "wuensche": [], "wandel": [],
            "wetterherz": {a: round(r.uniform(-5, 5), 1) for a in WETTERWORT},
            "gehoert": [], "verwandelt_tag": 0, "leuchtet_bis": 0,
            # Es kann sterben: aus eigenem Entschluss, im Alter (in Inseltagen) oder durch ein seltenes Unglück
            "geburtstag": 1, "lebensdauer": round(r.uniform(300, 500)),
            "koerper": {
                "koerper": r.choice(MERKMALE["koerper"]), "ohren": r.choice(MERKMALE["ohren"]),
                "schwanz": r.choice(MERKMALE["schwanz"]), "kopfschmuck": "nichts",
                "beine": r.choice(["2", "4"]), "augen": r.choice(["punkt", "gross"]),
                "muster": r.choice(MERKMALE["muster"][:3]), "groesse": "klein",
                "farbe": farbe(farbwert, r.choice(list(FARBNAMEN.values())[:8])),
                "bauchfarbe": "#e9dfc6"}}

    def dingbild(self, ding):
        return self.w.get("dingbild", {}).get(ding) or self.d.get("dingbild", {}).get(ding, "")

    def baukunst(self, o):
        """Wie geschickt der Erbauer eines Werks baut (sonst das Hauptwesen)."""
        g = self.erbauer(o) or self.d["wesen"]
        return int(math.sqrt(g.get("koennen", {}).get("bauen", 0) / 2.0))

    def _zum_speichern(self):
        """Die Welt so, wie sie gespeichert wird: auch wenn gerade ein Gefährte aktiv ist, richtig herum."""
        d = self.d
        if getattr(self, "_haupt_w", None) is not None:
            g = d["wesen"]
            eig = g.setdefault("eigen", {})
            for k in PERSOENLICH:       # was der Gefährte gerade hat, gehört in seine eigenen Felder
                if k in d:
                    eig[k] = d[k]
                else:
                    eig.pop(k, None)
            d = dict(d, wesen=self._haupt_w)
            for k, v in self._haupt.items():
                if v is None:
                    d.pop(k, None)
                else:
                    d[k] = v
        return d

    def speichern(self):
        if not self.d:
            return
        d = self._zum_speichern()
        tmp = self.datei + ".neu"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.datei)
        if jetzt() - getattr(self, "_gesichert", 0) > 3600:     # einmal pro Stunde eine Sicherheitskopie
            self._gesichert = jetzt()
            try:       # erst ganz kopieren, dann umbenennen: die Sicherung ist nie halb
                sicher = os.path.join(self.ordner, "welt-sicherung.json")
                shutil.copyfile(self.datei, sicher + ".neu")
                os.replace(sicher + ".neu", sicher)
            except OSError:
                pass

    # ---------- Hilfen ----------

    @property
    def w(self):
        return self.d["wesen"]

    @property
    def tag(self):
        return int(self.d["minuten"] // 1440) + 1

    @property
    def stunde(self):
        return (self.d["minuten"] % 1440) / 60.0

    def nacht(self):
        return self.stunde < 5.5 or self.stunde >= 21.5

    def uhr(self):
        return "%02d:%02d" % (int(self.stunde), int(self.stunde * 60 % 60))

    def flut(self):
        m = self.d["minuten"]
        spring = 1 + .3 * math.sin(m / (1440 * 14.77) * 2 * math.pi)
        hub = 13 * spring * math.sin(m / 745.0 * 2 * math.pi)
        sf = self.d.get("besonders", {}).get("springflut")
        extra = 0
        if sf and sf["von"] <= m <= sf["bis"]:      # sanft an- und abschwellend
            extra = 16 * math.sin((m - sf["von"]) / (sf["bis"] - sf["von"]) * math.pi)
        return MEER + hub + extra + (9 if self.d["wetter"]["art"] == "sturm" else 0)

    def flut_text(self):
        steigt = math.cos(self.d["minuten"] / 745.0 * 2 * math.pi) > 0
        h = self.flut() - MEER
        stand = "Hochwasser" if h > 8 else "Niedrigwasser" if h < -8 else "Mittlerer Wasserstand"
        return "%s, %s" % (T(stand), T("steigend") if steigt else T("fallend"))

    def boden(self, x):
        return self.d["gelaende"][int(max(0, min(BREITE - 1, x)))]

    # ---- Wasser: Das Meer kommt nur so weit, wie es über das Gelände fliessen kann. Hinter einem Damm bleibt es
    # trocken, bis die Flut darüber steigt. Was dann in einer Senke steht, bleibt dort (Stau), bis es versickert.
    def _paesse(self):
        """Für jede Stelle die niedrigste Schwelle zwischen ihr und einem Rand: so hoch muss das Meer steigen,
        um dorthin zu kommen. Zugleich, wie hoch Wasser in einer Senke höchstens stehen kann."""
        key = (id(self.d["gelaende"]), self.gel_version)
        if getattr(self, "_pass_key", None) != key:
            g, n = self.d["gelaende"], len(self.d["gelaende"])
            links, m = [0] * n, -1e9
            for i in range(n):
                m = max(m, g[i])
                links[i] = m
            pas, m = [0] * n, -1e9
            for i in range(n - 1, -1, -1):
                m = max(m, g[i])
                pas[i] = min(m, links[i])
            self._pass, self._pass_key, self._stau_lev = pas, key, None
            # Senken, in denen Wasser stehen bleiben kann (mindestens 3 tief): (von, bis, tiefste Stelle)
            self._becken, i = [], 0
            while i < n:
                if pas[i] > g[i]:
                    j = i
                    while j < n and pas[j] > g[j]:
                        j += 1
                    p = min(range(i, j), key=lambda k: g[k])
                    if pas[p] - g[p] >= 3:
                        self._becken.append((i, j - 1, p))
                    i = j
                else:
                    i += 1
        return self._pass

    def _stau_neu(self):
        """Wo stehendes Wasser ist, und wie hoch es steht (Liste pro Stelle, None = keins)."""
        pas, g = self._paesse(), self.d["gelaende"]
        lev, neu = [None] * len(g), []
        for p, lv in self.d.get("stau", []):
            p = int(p)
            if not 0 <= p < len(g):
                continue
            lv = min(lv, pas[p])
            if lv <= g[p] + .3:
                continue
            a = b = p
            while a > 0 and g[a - 1] < lv:
                a -= 1
            while b < len(g) - 1 and g[b + 1] < lv:
                b += 1
            p = min(range(a, b + 1), key=lambda k: g[k])     # das Wasser sammelt sich an der tiefsten Stelle
            if lev[p] is not None:                            # zwei Becken sind zusammengelaufen
                continue
            for k in range(a, b + 1):
                lev[k] = lv if lev[k] is None else max(lev[k], lv)
            neu.append([p, round(lv, 2)])
        self.d["stau"] = neu
        self._stau_lev = lev

    def tiefe(self, x):
        """Wie tief das Wasser an x ist. Negativ: so weit fehlt noch, bis Wasser dort steht."""
        i = int(max(0, min(BREITE - 1, x)))
        pas, b, f = self._paesse(), self.d["gelaende"][i], self.flut()
        t = f - b if f > pas[i] else f - pas[i]
        if self._stau_lev is None:
            self._stau_neu()
        s = self._stau_lev[i]
        return max(t, s - b) if s is not None else t

    def stau_flaechen(self):
        """Für die Ansicht: [von, bis, Wasserhöhe] jeder stehenden Wasserfläche."""
        self.tiefe(0)
        out, lev, i = [], self._stau_lev, 0
        while i < len(lev):
            if lev[i] is not None:
                j = i
                while j + 1 < len(lev) and lev[j + 1] == lev[i]:
                    j += 1
                out.append([i, j, round(lev[i], 1)])
                i = j + 1
            else:
                i += 1
        return out

    def _wasser_tick(self, std):
        """Einmal pro Inselminute: Die Flut füllt Senken, Regen sammelt sich, Sonne und Boden trinken es weg."""
        self._wasser_std = getattr(self, "_wasser_std", 0) + std
        if self._wasser_std < 1 / 60.0:
            return
        std, self._wasser_std = self._wasser_std, 0
        pas, g, f, we = self._paesse(), self.d["gelaende"], self.flut(), self.d["wetter"]
        if "stau" not in self.d:        # Umstellung: Was bisher als Wasser galt, bleibt Wasser
            self.d["stau"] = [[p, min(f, pas[p])] for a, b, p in self._becken if g[p] < f]
        alt = {int(p): lv for p, lv in self.d.get("stau", [])}
        regen = we["art"] in ("regen", "sturm")
        neu = []
        for a, b, p in self._becken:
            lv = next((v for k, v in alt.items() if a <= k <= b), None)
            if f > pas[p]:                       # das Meer steht darüber: die Senke läuft voll
                lv = max(lv or 0, f)
            elif regen and we["naesse"] > .6 and lv is None and self.rnd.random() < std * 2:
                lv = g[p] + .5                   # kräftiger Regen sammelt sich in der Senke
            if lv is None:
                continue
            if regen:       # Regen allein macht nur Pfützen, der Rest versickert
                lv = max(lv, min(lv + std * 3 * we["naesse"], g[p] + 4))
            else:
                lv -= std * (.15 + (.25 if we["art"] == "klar" and not self.nacht() else 0)
                             + (.25 if self.trocken() else 0))
            neu.append([p, lv])
        self.d["stau"] = neu
        self._stau_neu()

    def _id(self):
        i = self.d["naechste_id"]
        self.d["naechste_id"] = i + 1
        return i

    def _natur(self, art, x, g=1.0, **mehr):
        o = {"id": self._id(), "art": art, "x": round(x, 1), "g": round(g, 3),
             "v": self.rnd.randrange(1000), "vorrat": 3}
        o.update(mehr)
        self.d["natur"].append(o)
        self.version += 1
        return o

    def finde(self, i):
        for liste in (self.d["werke"], self.d["natur"]):
            for o in liste:
                if o["id"] == i:
                    return o
        return None

    def werk_basis(self, o, tiefe=0):
        """Höhe der Unterkante eines Werks (Boden oder Oberkante dessen, worauf es steht)."""
        unten = next((u for u in self.d["werke"] if u["id"] == o.get("auf")), None)
        if unten and tiefe < 12:
            return self.werk_basis(unten, tiefe + 1) + unten["h"]
        x = int(o["x"])
        b = max(2, o["b"] // 4)
        return min(self.boden(x - b), self.boden(x), self.boden(x + b))

    def schreibe(self, text, art="notiz"):
        self.d["tagebuch"].append({"tag": self.tag, "uhr": self.uhr(), "art": art,
                                   "text": kurz(text, 900)})
        del self.d["tagebuch"][:-500]
        if self.mitschrift and self.d.get("wesen"):
            self.mitschrift(self.tag, self.uhr(), getattr(self, "_gezielt_wer", None) or self.rufname(self.w),
                            T("Tagebuch: ") + kurz(text, 400))

    def ereignis(self, text, lehre=None):
        """Etwas ist passiert. Das Wesen nimmt es wahr und kann daraus lernen."""
        e = {"tag": self.tag, "uhr": self.uhr(), "text": kurz(text, 400), "lehre": lehre, "wichtig": wichtigkeit(text)}
        if self.mitschrift:     # für die Tagesprüfung, die Wesen sehen das nie
            self.mitschrift(self.tag, e["uhr"], T("alle") if getattr(self, "_alle", False) else
                            getattr(self, "_gezielt_wer", None) or self.rufname(self.w), e["text"])
        reiz = ist_reiz(e["text"])
        if getattr(self, "_alle", False):       # etwas, das alle auf der Insel erleben (Wetter, Strandgut ...)
            for g in self.lebende() or [self.w]:
                liste = self._liste(g, "ereignisse")
                liste.append(dict(e))
                del liste[:-60]
                if reiz:
                    g["reiz"] = jetzt()
            return
        if reiz:
            self.w["reiz"] = jetzt()
        self.d["ereignisse"].append(e)
        del self.d["ereignisse"][:-60]

    def lerne(self, text):
        text = kurz(text, 200)
        if len(text) < 6:
            return
        worte = set(re.findall(r"\w{4,}", text.lower()))
        for e in self.w["erkenntnisse"]:
            alt = set(re.findall(r"\w{4,}", e["text"].lower()))
            if worte and len(worte & alt) / float(len(worte | alt)) > .6:
                e["sicher"] = min(9, e["sicher"] + 1)
                e["tag"] = self.tag
                return
        self.w["erkenntnisse"].append({"text": text, "sicher": 1, "tag": self.tag})
        if len(self.w["erkenntnisse"]) > 30:
            weg = min(self.w["erkenntnisse"][:-3], key=lambda e: (e["sicher"], e["tag"]))
            self.w["erkenntnisse"].remove(weg)

    def weiss(self, *stichworte):
        return any(s in e["text"].lower() for e in self.w["erkenntnisse"] for s in stichworte)

    def stufe(self, was):
        return int(math.sqrt(self.w["koennen"].get(was, 0) / 2.0))

    def uebe(self, was):
        alt = self.stufe(was)
        self.w["koennen"][was] = self.w["koennen"].get(was, 0) + 1
        if self.stufe(was) > alt:
            self.ereignis(T("Beim %s merkst du, dass du geschickter geworden bist.") % tun(was))

    def gib(self, was, n=1):
        inv = self.w["inventar"]
        inv[was] = min(60, inv.get(was, 0) + n)

    def nimm(self, was, n=1):
        inv = self.w["inventar"]
        if inv.get(was, 0) < n:
            return False
        inv[was] -= n
        if inv[was] <= 0:
            del inv[was]
        return True

    # ---------- Der Lauf der Zeit ----------

    def tick(self, dt, taglaenge):
        """dt in echten Sekunden, taglaenge = echte Sekunden pro Welttag."""
        if not self.d:
            return
        minuten = dt * 1440.0 / taglaenge
        alt_tag = self.tag
        self.d["minuten"] += minuten
        std = minuten / 60.0
        self.nachfolge_pruefen()
        # Was alle auf der Insel erleben: Wetter, Natur, Meer
        self._alle = True
        try:
            self._wetter(std)
            self._besonders(std)
            self._natur_tick(std)
            self._meer_tick(std)
            self._wasser_tick(std)
            if self.tag != alt_tag:
                self.ereignis(T("Ein neuer Tag beginnt, es ist Tag %d.") % self.tag)
        finally:
            self._alle = False
        if self.d["wesen"]["zustand"] == "tot" and not self.lebende():   # die Insel lebt weiter, bis ein Ei schlüpft
            if self.d["minuten"] >= self.d.get("ei_bei", float("inf")):
                self.nachfolger()
            return
        for g in self.lebende():
            try:
                with self.als(g):
                    self._wesen_tick(std, dt)
            except Exception as x:      # ein Fehler bei einem Wesen hält nicht die ganze Insel an
                if jetzt() - getattr(self, "_fehler_zeit", 0) > 60:
                    self._fehler_zeit = jetzt()
                    traceback.print_exc()
                    if self.mitschrift:
                        self.mitschrift(self.tag, self.uhr(), self.rufname(g), T("Programmfehler: %r") % x)

    def _wesen_tick(self, std, dt):
        """Was für ein einzelnes Wesen in dieser Zeit geschieht."""
        w = self.w
        if w["zustand"] == "tot":
            return
        ab = w.get("abschied")
        if ab and self.tag > ab["tag"] and self.stunde >= 6:
            self.sterben("abschied", ab.get("worte", ""))
            return
        if w["zustand"] == "schlaf" and self.nacht() and \
                self.tag - w.get("geburtstag", 1) > w.get("lebensdauer", 400):
            self.sterben("alter")
            return
        if self.tiefe(w["x"]) > 16 and w["energie"] < 25 and self.rnd.random() < std * .3:
            self.sterben("meer")
            return
        self._koerper_tick(std)
        if w["zustand"] == "tot":
            return
        self._anlage_tick(std)
        if w.get("hoehe") and w.get("sitzt_auf") and not self.finde(w["sitzt_auf"]):
            h = w["hoehe"]
            w["hoehe"] = 0       # was es trug, ist weg
            self.sturz(h, T("Unter dir war plötzlich nichts mehr"))
        self._neigung_tick(std)
        self.gesellschaft_tick(std)
        self._bewegung(dt)

    def _wetter(self, std):
        we, r = self.d["wetter"], self.rnd
        vorgabe = self.vorgabe
        if (vorgabe and vorgabe != we["art"]) or (not vorgabe and self.d["minuten"] > we["bis"]):
            folge = {"klar": ["klar", "wolkig", "wolkig", "nebel", "wind"],
                     "wolkig": ["klar", "klar", "regen", "regen", "wind"],
                     "regen": ["wolkig", "klar", "sturm", "nebel"],
                     "sturm": ["regen", "wolkig", "wind"],
                     "wind": ["wolkig", "klar", "sturm", "regen"],
                     "nebel": ["klar", "wolkig"]}
            alt, neu = we["art"], r.choice(folge[we["art"]])
            if vorgabe:
                neu = vorgabe
            elif self.trocken() and neu in ("regen", "sturm"):
                neu = r.choice(["klar", "klar", "wind", "wolkig"])
            we["art"] = neu
            we["bis"] = self.d["minuten"] + 60 * r.uniform(2, 4 if neu == "sturm" else 8)
            if neu != alt:
                self.ereignis(T({"klar": "Der Himmel reisst auf.", "wolkig": "Wolken ziehen auf.",
                                 "regen": "Es beginnt zu regnen.", "nebel": "Nebel kommt vom Meer.",
                                 "sturm": "Ein Sturm bricht los.", "wind": "Wind kommt auf."}[neu]))
            if alt == "sturm":
                for _ in range(r.randint(1, 3)):
                    self._anschwemmen()
            b = self.besonders
            if alt in ("regen", "sturm") and neu in ("klar", "wolkig") and 7 <= self.stunde <= 18.5 and r.random() < .5:
                b["regenbogen_bis"] = self.d["minuten"] + 60 * r.uniform(.5, 1.5)
                self.ereignis(T("Über dem Meer steht ein Regenbogen."), T("Nach dem Regen kommt manchmal ein Regenbogen."))
        ziel = {"sturm": 1.0, "wind": .75, "regen": .4, "wolkig": .3}.get(we["art"], .12)
        we["wind"] += (ziel - we["wind"]) * min(1, std * 2)
        nass = 1 if we["art"] in ("regen", "sturm") else 0
        b = self.besonders     # wie lange es schon nass ist: Grundlage für Hangrutsche
        b["nass_std"] = max(0, b.get("nass_std", 0) + (std if nass else -std * .5))
        we["naesse"] += (nass - we["naesse"]) * min(1, std * (.8 if nass else .12))

    # ---------- Seltene Ereignisse (gewürfelt, wie alles in der Welt) ----------

    @property
    def besonders(self):
        return self.d.setdefault("besonders", {})

    def trocken(self):
        return self.d.get("besonders", {}).get("trocken_bis", 0) > self.d["minuten"]

    def aktiv(self, name):
        return self.besonders.get(name + "_bis", 0) > self.d["minuten"]

    def besonderes_text(self):
        """Was gerade Aussergewöhnliches zu sehen ist, für das Wesen in Worten."""
        t = [T(text) for name, text in (("regenbogen", "ein Regenbogen steht am Himmel"),
                                     ("nordlicht", "grüne Lichter flackern am Nachthimmel"),
                                     ("sternschnuppen", "Sternschnuppen fallen"),
                                     ("trocken", "seit Tagen kein Regen, alles ist trocken")) if self.aktiv(name)]
        sf = self.besonders.get("springflut")
        if sf and sf["von"] <= self.d["minuten"] <= sf["bis"]:
            t.append(T("das Meer steht ungewöhnlich hoch"))
        return ", ".join(t)

    def _besonders(self, std):
        r, b, m, we = self.rnd, self.besonders, self.d["minuten"], self.d["wetter"]
        klar_nacht = self.nacht() and we["art"] == "klar"
        # Blitzschlag: nur im Sturm, trifft am ehesten einen grossen Baum
        if we["art"] == "sturm" and r.random() < std / 5.0:
            baeume = [n for n in self.d["natur"] if n["art"] == "baum" and n["g"] > .5 and not n.get("verkohlt")]
            if baeume:
                n = max(r.sample(baeume, min(3, len(baeume))), key=lambda n: n["g"] + self.boden(n["x"]) / 200.0)
                n.update(verkohlt=True, vorrat=2)
                b["blitz"] = {"nr": b.get("blitz", {}).get("nr", 0) + 1, "x": n["x"], "minuten": m}
                if r.random() < .5:
                    self._natur("feuer", n["x"] + r.uniform(-6, 6), 1.0)
                self.version += 1
                self.ereignis(T("Ein Blitz ist krachend in einen Baum gefahren. Er ist jetzt schwarz und verkohlt."),
                              T("Im Sturm schlägt der Blitz in hohe Bäume."))
                for g in self.lebende():
                    if abs(g["x"] - n["x"]) < 60:
                        g["laune"] = max(0, g["laune"] - 8)
                        self.erzaehle(g, T("Der Blitz war ganz nah. Dein Herz rast."))
                    if abs(g["x"] - n["x"]) < 14 and r.random() < .08:
                        self._alle = False
                        try:
                            with self.als(g):
                                self.sterben("blitz")
                        finally:
                            self._alle = True
        # Sternschnuppen: in manchen klaren Nächten für eine Weile
        if klar_nacht and not self.aktiv("sternschnuppen") and r.random() < std / 25.0:
            b["sternschnuppen_bis"] = m + 60 * r.uniform(.5, 1.5)
            self.ereignis(T("Sternschnuppen fallen über dem Meer."))
        # Nordlicht: sehr selten
        if klar_nacht and not self.aktiv("nordlicht") and r.random() < std / 120.0:
            b["nordlicht_bis"] = m + 60 * r.uniform(1.5, 3)
            self.ereignis(T("Am Himmel wehen grüne Lichter wie Vorhänge."))
        if not self.nacht():
            b["nordlicht_bis"] = min(b.get("nordlicht_bis", 0), m)
            b["sternschnuppen_bis"] = min(b.get("sternschnuppen_bis", 0), m)
        if we["art"] in ("regen", "sturm", "nebel"):
            b["regenbogen_bis"] = min(b.get("regenbogen_bis", 0), m)
        # Springflut: selten, nachts, ein paar Stunden lang
        sf = b.get("springflut")
        if self.nacht() and not (sf and sf["bis"] > m - 1440 * 3) and r.random() < std / 300.0:
            b["springflut"] = sf = {"von": m, "bis": m + 60 * r.uniform(3, 4.5), "fund": False}
            self.ereignis(T("Das Meer steigt höher als sonst."), T("Manchmal kommt eine Springflut, höher als jede Flut."))
        if sf and not sf["fund"] and m > sf["bis"]:
            sf["fund"] = True
            for _ in range(r.randint(1, 2)):
                self._natur("strandgut", r.uniform(290, 420), inhalt=T(r.choice(FUNDE)))
            self.ereignis(T("Die Springflut hat sich zurückgezogen und etwas Seltenes liegen lassen."),
                          T("Nach einer Springflut lohnt es sich, den Strand abzusuchen."))
        # Trockenzeit: etwa alle zwei Wochen ein paar Tage ohne Regen
        if self.vorgabe and self.trocken() and we["art"] in ("regen", "sturm"):
            b["trocken_bis"] = m      # echter Regen beendet die Trockenzeit
        if not self.vorgabe and not self.trocken() and b.get("trocken_bis", 0) < m - 1440 * 5 \
                and r.random() < std / (24 * 14.0):
            b["trocken_bis"] = m + 1440 * r.uniform(3, 5)
            if we["art"] in ("regen", "sturm"):
                we["bis"] = m
            self.ereignis(T("Eine Trockenzeit beginnt. Die Luft ist staubig."), T("Manchmal regnet es tagelang nicht."))
        elif b.get("trocken_bis", 0) and not self.trocken() and not b.get("trocken_ende_gemeldet"):
            b["trocken_ende_gemeldet"] = True
            self.ereignis(T("Die Trockenzeit ist vorbei."))
        if self.trocken():
            b.pop("trocken_ende_gemeldet", None)
        # Hangrutsch: nach langem Regen rutscht an einer steilen Stelle Erde ab
        if b.get("nass_std", 0) > 8 and r.random() < std / 40.0:
            self._hangrutsch()
            b["nass_std"] = 0

    def _hangrutsch(self):
        r, gel = self.rnd, self.d["gelaende"]
        steil = [(abs(gel[x + 12] - gel[x - 12]), x) for x in range(460, 1075, 5)]
        steil = [x for s, x in steil if s >= 10]
        if not steil:
            return
        x = r.choice(steil)
        hoch, tief = (x - 12, x + 12) if gel[x - 12] > gel[x + 12] else (x + 12, x - 12)
        richtung = 1 if tief > hoch else -1
        menge = r.uniform(4, 8)
        # oben wird abgetragen, unten aufgeschüttet, weich auslaufend
        for i in range(-16, 17):
            f = math.cos(i / 16.0 * math.pi / 2)
            for xx, d in ((hoch + i, -menge * f), (tief + richtung * 10 + i, menge * f * .8)):
                if 0 <= xx < len(gel) and gel[xx] >= MEER + 6:    # der Meeresboden bleibt, wo er ist
                    gel[xx] = int(round(max(MEER + 6, min(BODEN_MAX, gel[xx] + d))))
        self.gel_version += 1
        self.version += 1
        lo, hi = min(hoch, tief) - 20, max(hoch, tief) + 30
        weg = [o for o in self.d["werke"] if lo < o["x"] < hi and not o.get("auf") and r.random() < .5]
        for o in weg:
            self._werk_weg(o)
        for n in [n for n in self.d["natur"] if lo < n["x"] < hi and n["art"] in ("blume", "busch", "pilz")]:
            if r.random() < .6:
                self.d["natur"].remove(n)
        for _ in range(r.randint(1, 2)):
            self._natur("stein", tief + richtung * r.uniform(8, 24), r.uniform(.4, .8))
        for o in weg:
            self._verlust(o, 8)
        self.ereignis(T("Bei %d ist der Hang abgerutscht%s.") % (x, T(", und hat «%s» mitgerissen") % weg[0]["name"] if weg else ""),
                      T("Nach langem Regen rutscht der Hang an steilen Stellen."))

    def _anschwemmen(self):
        if sum(1 for n in self.d["natur"] if n["art"] == "strandgut" and not n.get("abgelegt")) < 5:
            self._natur("strandgut", self.rnd.uniform(290, 385), inhalt=T(self.rnd.choice(STRANDGUT)))
            self.ereignis(T("Das Meer hat etwas am Strand liegen lassen."))

    def _natur_tick(self, std):
        r, nass = self.rnd, self.d["wetter"]["naesse"]
        for n in list(self.d["natur"]):
            a = n["art"]
            if a == "feuer":
                wind = {"wind": .6, "sturm": 1.2}.get(self.d["wetter"]["art"], 0)
                n["g"] -= std / (10.0 if self.trocken() else 6.0) * (3 if nass > .6 else 1) * (1 + wind)
                if self.tiefe(n["x"]) > 0:
                    n["g"] = 0
                elif wind and self.trocken() and n["g"] > .3 and r.random() < std * wind * .5:
                    self._feuer_springt(n)
                if n["g"] <= 0:
                    self.d["natur"].remove(n)
                    self.version += 1
                    if nass > .6:
                        self.ereignis(T("Der Regen hat das Feuer gelöscht."),
                                      T("Feuer und Regen vertragen sich nicht."))
                continue
            if n.get("verkohlt"):
                if r.random() < std / (24 * 20.0):     # nach Wochen fällt der Stumpf, ein neuer Baum keimt
                    self.d["natur"].remove(n)
                    self._natur("baum", n["x"] + r.uniform(-15, 15), .05)
                continue
            if a in ("blume", "busch", "pilz") and self.trocken():
                if n["g"] > .25:      # in der Trockenzeit welkt es, statt zu wachsen
                    alt = int(n["g"] * 10)
                    n["g"] = max(.25, n["g"] - std / 60.0)
                    if int(n["g"] * 10) != alt:
                        self.version += 1
                continue
            if a in ("baum", "busch", "blume", "pilz", "schilf"):
                tempo = {"baum": 60.0, "busch": 30.0, "blume": 12.0, "pilz": 10.0, "schilf": 20.0}[a]
                alt = int(n["g"] * 10)
                n["g"] = min(1, n["g"] + std / tempo * (.4 + nass * 1.4))
                if int(n["g"] * 10) != alt:
                    self.version += 1
                mund = 1 + .6 * (len(self.lebende()) - 1)      # mehr Wesen, mehr wächst nach (die Insel trägt sie)
                if n["vorrat"] < 3 and r.random() < std / 14.0 * (.5 + nass) * mund:
                    n["vorrat"] += 1
                    self.version += 1
        if r.random() < std / 30.0 and len(self.d["natur"]) < 110:
            art = r.choice(["blume", "blume", "pilz", "busch", "baum", "schilf"])
            bereich = {"pilz": (850, 1040), "schilf": (385, 440), "baum": (560, 1040)}.get(art, (440, 1040))
            self._natur(art, r.uniform(*bereich), .05)
        if r.random() < std / 40.0:
            self._anschwemmen()

    def _feuer_springt(self, f):
        """Trockenzeit und Wind: Funken fliegen auf nahe Bäume, Büsche oder Werke aus Holz und Fasern."""
        nah = [n for n in self.d["natur"] if n["art"] in ("baum", "busch", "schilf") and not n.get("verkohlt")
               and 4 < abs(n["x"] - f["x"]) < 50]
        werke = [o for o in self.d["werke"] if abs(o["x"] - f["x"]) < 45 and
                 {"holz", "faser"} & set(o.get("stoffe", []))]
        if werke and (not nah or self.rnd.random() < .4):
            o = self.rnd.choice(werke)
            self._werk_weg(o)
            self.ereignis(T("Funken vom Feuer haben «%s» angesteckt. Es ist verbrannt.") % o["name"],
                          T("Bei Wind und Trockenheit springt Feuer auf Holz über."))
            self._verlust(o, 12)
            self.version += 1
            return
        if not nah:
            return
        n = self.rnd.choice(nah)
        if n["art"] == "baum":
            n.update(verkohlt=True, vorrat=0)
        else:
            self.d["natur"].remove(n)
        if sum(1 for k in self.d["natur"] if k["art"] == "feuer") < 4:
            self._natur("feuer", n["x"], .8)
        self.version += 1
        self.ereignis(T("Der Wind hat das Feuer weitergetragen. Jetzt brennt %s.") %
                      T("ein Baum" if n["art"] == "baum" else "ein Busch" if n["art"] == "busch" else "das Schilf"),
                      T("Bei Wind und Trockenheit springt Feuer über."))

    def _verlust(self, o, wieviel):
        """Ein Werk ist weg: Das trifft das Wesen, das es gebaut hat (früher immer das Hauptwesen)."""
        g = self.erbauer(o)
        g = g or (self.d["wesen"] if not o.get("von") and not o.get("von_wid") else None)
        if g and g["zustand"] != "tot":
            g["laune"] = max(0, min(100, g["laune"] - wieviel))

    def _meer_tick(self, std):
        # Die Wahrscheinlichkeiten hängen an der Zeit: es reicht, etwa einmal pro Inselminute nachzusehen
        self._meer_std = getattr(self, "_meer_std", 0) + std
        if self._meer_std < 1 / 60.0:
            return
        std, self._meer_std = self._meer_std, 0
        flut, r = self.flut(), self.rnd
        sturm = self.d["wetter"]["art"] == "sturm"
        for o in list(self.d["werke"]):
            if o not in self.d["werke"]:
                continue
            if o["fertig"] < 1:
                continue
            wackel = self.wackelig(o)
            if wackel and r.random() < std * wackel:
                self._werk_weg(o)
                self.ereignis(T("«%s» ist eingestürzt. %s") % (o["name"], T(self._wackel_grund)),
                              T("Was keinen festen Grund hat, fällt um."))
                self._verlust(o, 6)
                continue
            if o.get("auf"):
                continue
            t = self.tiefe(o["x"])      # am trockenen Hang liegt der Fuss tiefer als der Boden in der Mitte
            if t > 0 and self.werk_basis(o) < self.boden(o["x"]) + t - 2 and r.random() < std / (3.0 if sturm else 9.0):
                self._werk_weg(o)
                self.ereignis(T("Das Meer hat «%s» geholt.") % o["name"],
                              T("Was zu nahe am Wasser steht, holt die Flut."))
                self._verlust(o, 12)
        for n in list(self.d["natur"]):
            if n["art"] in ("blume", "busch", "baum") and self.tiefe(n["x"]) > 5:
                if r.random() < std / 3.0:
                    self.d["natur"].remove(n)
                    self.version += 1

    def wackelig(self, o):
        """Wie wahrscheinlich ein Werk pro Stunde einstürzt (0 = steht fest). Grund in self._wackel_grund."""
        wind = {"sturm": 1.0, "wind": .35}.get(self.d["wetter"]["art"], 0)
        b = max(4, o["b"])
        unten = next((u for u in self.d["werke"] if u["id"] == o.get("auf")), None)
        if unten:
            if b > unten["b"] * 1.6 + 8:
                self._wackel_grund = "Es war viel breiter als das, worauf es stand."
                return .15 + wind * .5
        else:       # Boden unter den Füssen, verglichen mit dem Boden beim Bauen
            boeden = self._fuesse(o)
            alt = o.setdefault("grund", boeden)
            weg = max(a - n for a, n in zip(alt, boeden))
            if weg > max(10, o["h"] * .5):
                self._wackel_grund = "Der Boden darunter war weggebrochen."
                return 1.5
        gesamt = self.werk_basis(o) + o["h"] - self.boden(o["x"])
        if gesamt / float(b) > 4 and wind:
            self._wackel_grund = "Es war zu hoch und zu schmal für den Wind."
            return wind * .25
        if unten and gesamt > 50 and wind >= 1:
            self._wackel_grund = "Der Sturm hat den hohen Stapel umgeworfen."
            return .04 / (1 + self.baukunst(o))
        if gesamt > 38 and wind >= 1:
            self._wackel_grund = "Der Sturm hat es umgeworfen. Hohe Dinge fallen im Sturm."
            return .022 / (1 + self.baukunst(o))
        return 0

    def werk_steckbrief(self, o):
        """Alles, was man über ein Werk wissen kann, wenn man es anklickt."""
        unten = next((u for u in self.d["werke"] if u["id"] == o.get("auf")), None)
        oben = [u["name"] for u in self.d["werke"] if u.get("auf") == o["id"]]
        stoffe = [s for s in o.get("stoffe", []) if s in BAUSTOFFE]
        menge = o.get("menge") or {}
        name = o["name"]
        g = self.erbauer(o)
        buch = self.d["tagebuch"] if not g or g is self.w else g.get("eigen", {}).get("tagebuch", [])
        erwaehnt = [{"tag": e["tag"], "text": e["text"]} for e in buch
                    if "«%s»" % name in e["text"] or (len(name) > 5 and name in e["text"])][-3:]
        return {"id": o["id"], "name": name, "text": o.get("text", ""), "gedanke": o.get("gedanke", ""),
                "von": o.get("von", ""), "tag": o.get("tag"), "umgebaut": o.get("umgebaut"),
                "fertig": o.get("fertig", 1), "leuchtet": bool(o.get("leuchtet")),
                "breite": o["b"], "hoehe": o["h"], "ort": W(self.ort_name(o["x"])),
                "ueber_boden": round(self.werk_basis(o) + o["h"] - self.boden(o["x"])),
                "auf": unten["name"] if unten else "", "traegt": oben,
                "stoffe": ["%s%s" % ("%d " % menge[s] if menge.get(s) else "", N(s)) for s in stoffe],
                "eingebaut": [s for s in o.get("stoffe", []) if s not in BAUSTOFFE],
                "wackelig": bool(self.wackelig(o)), "erwaehnt": erwaehnt}

    def _fuesse(self, o):
        x, h = int(o["x"]), max(4, o["b"]) // 2
        return [self.boden(x - h), self.boden(x), self.boden(x + h)]

    def _werk_weg(self, o):
        if o in self.d["werke"]:
            self.d["werke"].remove(o)
        for u in self.d["werke"]:
            if u.get("auf") == o["id"]:
                u["auf"] = None     # fällt auf den Boden
        self.version += 1

    def _koerper_tick(self, std):
        w = self.w
        if w["zustand"] == "tot":
            return
        kalt = self.kaelte()
        if self.tiefe(w["x"]) > 14 and not w.get("hoehe"):      # wer nicht stehen kann, muss strampeln
            traegt = any(self.taugt(d, {"schwimmen"}) for d in w["dinge"][:30]) or self.merkmal("schwanz") == "flosse"
            w["energie"] = max(0, w["energie"] - std * (2.5 if traegt else 6))
        if w["zustand"] == "schlaf":
            w["energie"] = min(100, w["energie"] + std * 12 * (1 - kalt * .5))
            w["satt"] = max(0, w["satt"] - std * 1.5)
            geschuetzt = self.dach(w["x"])
            if self.tiefe(w["x"]) > 4:      # das Wasser kommt: niemand schläft weiter, wenn es nass wird
                w["zustand"] = "wach"
                self.ereignis(T("Kaltes Wasser weckt dich. Die Flut ist bis zu dir gekommen."),
                              T("Wer zu nahe am Wasser schläft, wird von der Flut geweckt."))
            elif self.d["wetter"]["art"] == "sturm" and not geschuetzt and self.rnd.random() < std * .5:
                w["zustand"] = "wach"
                w["laune"] -= 6
                self.ereignis(T("Der Sturm hat dich geweckt. Du bist nass."),
                              T("Wer unter freiem Himmel schläft, wird im Sturm nass."))
            elif w["satt"] <= 0 and w.get("hunger_std", 0) > 6 and w["energie"] > 40:
                w["zustand"] = "wach"
                self.ereignis(T("Der Hunger hat dich geweckt."))
            elif (w["energie"] >= 96 and not self.nacht()) or (w["energie"] > 80 and 6.5 < self.stunde < 20):
                w["zustand"] = "wach"
                w["langeweile"] = 15
                self.ereignis(T("Du bist ausgeschlafen."))
        else:
            akt = w["aktion"] or {}
            schwer = SCHWER.get(akt.get("art"), 0) if akt.get("da") else 0
            leicht = .7 if akt.get("art") in LEICHT else 1
            gross = {"klein": .9, "mittel": 1.12, "gross": 1.3}.get(self.merkmal("groesse"), 1)
            w["energie"] = max(0, w["energie"] - std * 4 * leicht * (1 + schwer))
            w["satt"] = max(0, w["satt"] - std * 3.5 * leicht * (1 + schwer * .6) * gross)
            sonne = not self.nacht() and self.d["wetter"]["art"] == "klar" and not self.dach(w["x"])
            if self.merkmal("ohren") == "blatt" or self.merkmal("kopfschmuck") == "bluete":
                if sonne and not self.trocken():
                    w["energie"] = min(100, w["energie"] + std * 1.5)      # Blätter fangen Sonne
                elif self.trocken() or self.nacht():
                    w["energie"] = max(0, w["energie"] - std * 1.0)
            if self.merkmal("koerper") == "zottig" and sonne and self.trocken():
                w["energie"] = max(0, w["energie"] - std * 1.5)         # im dicken Fell wird es heiss
            w["langeweile"] = min(100, w["langeweile"] + std * 4)
            w["energie"] = max(0, w["energie"] - std * 2.5 * kalt)       # frieren kostet Kraft
            if kalt > .5 and not w.get("kalt_gemerkt_tag") == self.tag:
                w["kalt_gemerkt_tag"] = self.tag
                self.ereignis(T("Dir ist kalt. Das zehrt an dir."), T("Kälte, Nässe und Wind kosten Kraft. Feuer und ein Dach schützen."))
            if w["energie"] < 6 and not w["aktion"] and self.tiefe(w["x"]) <= 4:
                w["zustand"] = "schlaf"
                self.ereignis(T("Dir sind die Augen zugefallen."))
        # Hunger: lange gar nichts gegessen schwächt, und irgendwann ist es zu spät
        if w["satt"] <= 0:
            alt = w.get("hunger_std", 0)
            w["hunger_std"] = alt + std
            w["energie"] = max(0, w["energie"] - std * 2)
            if alt < 8 <= w["hunger_std"]:
                self.ereignis(T("Du bist schwach vor Hunger. Dir ist schwindlig."), T("Ohne Essen werde ich schwach."))
            if alt < 24 <= w["hunger_std"]:
                self.ereignis(T("Der Hunger tut weh. Lange hältst du das nicht mehr aus."), T("Ohne Essen sterbe ich."))
            if w["hunger_std"] >= 36:
                self.sterben("hunger")
                return
        else:
            w["hunger_std"] = 0
        ziel = 55 + (w["satt"] - 50) * .25 + (w["energie"] - 50) * .15 - w["langeweile"] * .12
        ziel -= w["eigenschaften"]["schwermut"] * .12
        if self.d["wetter"]["art"] == "klar":
            ziel += 6
        ziel -= kalt * 8
        if self.feuerstelle_nah():
            ziel += 3       # am Feuer ist es gemütlich
        ziel += w.get("wetterherz", {}).get(self.d["wetter"]["art"], 0)    # jedes Gemüt erlebt Wetter anders
        ziel -= sum(max(0, b["drang"] - 50) * .15 for b in w.get("beduerfnisse", {}).values())   # was ihm fehlt
        ziel += self.sozial_laune()       # Gesellschaft, Einsamkeit, Trauer
        w["laune"] += (ziel - w["laune"]) * min(1, std * .15)
        w["laune"] = max(0, min(100, w["laune"]))

    def _anlage_tick(self, std):
        """Still mitzählen, wie das Wesen lebt. Einmal am Morgen formt das langsam den Körper."""
        w, we = self.w, self.d["wetter"]
        an = w.setdefault("anlage", {})
        add = lambda k, v: an.__setitem__(k, an.get(k, 0) + v)
        akt = w["aktion"] or {}
        wach = w["zustand"] != "schlaf"
        if self.tiefe(w["x"]) > 4:
            add("wasser", std)
        if w.get("hoehe"):
            add("klettern", std * .2)       # oben sitzen übt wenig, hinaufklettern viel (siehe klettern)
        if wach and self.nacht():
            add("nacht", std)
        if self.kaelte() > .5:
            add("kaelte", std)
        if wach and akt.get("da") and SCHWER.get(akt.get("art"), 0) >= .6:
            add("arbeit", std)
        if wach and self.aktiv("nordlicht"):
            add("licht", std * .5)
        if w["inventar"].get("leuchtstoff"):
            add("licht", std * .1)
        if wach and not self.nacht() and we["art"] == "klar" and akt.get("art") in LEICHT and not self.dach(w["x"]):
            add("sonne", std)
        if self.stunde >= 6 and w.get("anlage_tag", 0) < self.tag:
            w["anlage_tag"] = self.tag
            self._entwickeln()

    def _entwickeln(self):
        w, k, r = self.w, self.w["koerper"], self.rnd
        an = w["anlage"]
        for anlage, schwelle, merkmal, schritte, vorher, danach in ENTWICKLUNG:
            wert = an.get(anlage, 0)
            weiter = [s for s in schritte if s != k.get(merkmal)]
            if merkmal == "groesse" or merkmal == "beine":       # nur Schritt für Schritt
                reihe = MERKMALE[merkmal]
                i = reihe.index(k[merkmal]) if k.get(merkmal) in reihe else 0
                weiter = [reihe[i + 1]] if i + 1 < len(reihe) and reihe[i + 1] in schritte else []
            if not weiter:
                continue
            if wert >= schwelle and r.random() < .5:
                k[merkmal] = weiter[0]
                an[anlage] = 0
                w.setdefault("entwickelt", [])
                w["entwickelt"] = (w["entwickelt"] + [merkmal])[-10:]
                self.ereignis(T(danach))
                self.schreibe(T("Mein Körper hat sich von selbst verändert: %s Ich weiss nicht, warum.") % T(danach), "verwandlung")
                self.version += 1
            elif wert >= schwelle / 2 and w.get("gespuert", {}).get(anlage) != self.tag:
                w.setdefault("gespuert", {})[anlage] = self.tag
                self.ereignis(T(vorher))
        for a in an:         # wer anders lebt, verliert die Anlage langsam wieder
            an[a] = round(an[a] * .8, 3)

    def dunkel(self):
        """Ob das Wesen gerade schlecht sieht: Nacht, ohne Feuer, Nordlicht oder Augen für die Nacht."""
        return self.nacht() and not self.feuerstelle_nah() and not self.aktiv("nordlicht") and \
            self.merkmal("augen") not in ("gross", "drei")

    def feuerstelle_nah(self, weite=45):
        f = self.feuerstelle()
        return bool(f and abs(f["x"] - self.w["x"]) < weite)

    def merkmal(self, m):
        return str(self.w.get("koerper", {}).get(m, ""))

    def sturz(self, hoehe, wie):
        """Ein Fall: Je höher, desto schlimmer. Aus grosser Höhe kann es tödlich sein."""
        w = self.w
        w["hoehe"] = 0
        w.pop("sitzt_auf", None)
        if self.tiefe(w["x"]) > 10:       # Wasser fängt auf
            self.ereignis(T("%s und bist ins Wasser gefallen. Das hat dich aufgefangen.") % wie, T("Wasser fängt einen Sturz auf."))
            return
        schaden = 4 + hoehe * .3
        w["energie"] = max(0, w["energie"] - schaden)
        w["laune"] = max(0, w["laune"] - min(20, 4 + hoehe * .12))
        if hoehe > 80:
            self.ereignis(T("%s, aus grosser Höhe. Du bist hart aufgeschlagen, alles tut weh.") % wie,
                          T("Aus grosser Höhe zu fallen ist gefährlich."))
            if w["energie"] < 15 and self.rnd.random() < .35:
                self.sterben("sturz")
        elif hoehe > 30:
            self.ereignis(T("%s und hinuntergefallen. Es tat weh.") % wie, T("Wer hoch klettert, kann fallen."))
        else:
            self.ereignis(T("%s und ein Stück hinuntergefallen. Nur ein blauer Fleck.") % wie)

    def dach(self, x):
        """Ob an x ein Werk steht, das wie ein Dach schützt: breit und hoch genug, direkt darüber."""
        return any(o.get("fertig", 1) >= 1 and o["b"] >= 24 and o["h"] >= 22 and abs(o["x"] - x) < o["b"] / 2.0
                   for o in self.d["werke"])

    def kaelte(self):
        """Wie sehr das Wesen gerade friert (0 bis 1): Nacht, Regen, Sturm, Nässe. Feuer und Dach schützen."""
        w, we = self.w, self.d["wetter"]
        k = (.35 if self.nacht() else 0) + {"regen": .35, "sturm": .6, "nebel": .15, "wind": .15}.get(we["art"], 0)
        if self.tiefe(w["x"]) > 4:
            k += .3
        k += max(0, we.get("naesse", 0) - .4) * .25       # nach dem Regen ist noch alles feucht
        if not k:
            return 0
        if self.feuerstelle_nah():
            return 0
        if self.dach(w["x"]) and self.tiefe(w["x"]) <= 0:
            k = (.35 if self.nacht() else 0) * .3       # unter Dach: kein Regen, kein Wind, nur etwas Nachtkühle
        if self.merkmal("koerper") == "zottig":
            k *= .5
        if self.merkmal("groesse") == "gross":
            k *= .8          # ein grosser Körper kühlt langsamer aus
        return min(1.0, k)

    def _bewegung(self, dt):
        w = self.w
        akt = w["aktion"]
        if w["zustand"] in ("schlaf", "tot") or not akt:
            return
        if w.get("innehalten", 0) > self.d["minuten"] and not akt.get("mit"):
            return          # jemand will etwas von ihm: es bleibt kurz stehen
        if akt.get("mit") and akt["da"]:        # der andere ist weitergegangen: nachgehen, statt zu scheitern
            o = self.wesen_von(akt["mit"])
            if o and o["zustand"] != "tot" and abs(o["x"] - w["x"]) > 60:
                akt["da"] = False
        if akt.get("mit") and not akt["da"] and not self.folge_partner(akt, dt):
            return
        if abs(akt["x"] - w["x"]) > 1.5 and not akt["da"]:
            w["hoehe"] = 0          # wer losgeht, klettert zuerst hinunter
            schritt = TEMPO * dt * (.6 if w["satt"] < 10 or w["energie"] < 15 else 1)
            if self.tiefe(w["x"]) > 5:
                schritt *= .6
            diff = akt["x"] - w["x"]
            w["blick"] = 1 if diff > 0 else -1
            w["x"] += max(-schritt, min(schritt, diff))
            return
        akt["da"] = True
        akt["zeit"] += dt
        werk = next((o for o in self.d["werke"] if o["id"] == akt.get("werk")), None)
        if werk and werk["fertig"] < 1:
            neu = min(1, akt["zeit"] / akt["dauer"])
            if int(neu * len(werk["teile"])) != int(werk["fertig"] * len(werk["teile"])):
                self.version += 1
            werk["fertig"] = round(neu, 3)
        if akt["zeit"] >= akt["dauer"]:
            self._abschluss(akt)

    # ---------- Handlungen ----------

    def ort(self, ziel, sonst=None):
        """Wandelt eine Ortsangabe in (x, Objekt) um."""
        s = kurz(ziel, 60).lower()
        m = re.search(r"#?\s*(\d+)", s)
        if m:
            o = self.finde(int(m.group(1)))
            if o:
                return o["x"], o
            if GEH_MIN - 20 <= int(m.group(1)) < BREITE and "#" not in s:
                return float(max(GEH_MIN, min(GEH_MAX, int(m.group(1))))), None
        for name, x in self.d["orte"].items():
            if name.lower() in s:
                return x, None
        for name, x in ORTE.items():
            if name in s or (name == "hügel" and "huegel" in s) or re.search(r"\b%s\b" % sprache.ORTE[name], s):
                return x + self.rnd.uniform(-45, 45), None
        if s:
            for g in sorted(self.andere(), key=lambda g: -len(g.get("name") or "")):     # zu einem anderen Wesen
                if g.get("name") and g["name"].lower() in s:
                    return g["x"] + (14 if g["x"] < self.w["x"] else -14), None
            for o in self.d["werke"]:
                if o["name"].lower() in s:
                    return o["x"], o
        return (sonst if sonst is not None else self.w["x"]), None

    def quelle(self, was):
        arten = {"holz": ["baum"], "stein": ["stein"], "beere": ["busch"], "pilz": ["pilz"],
                 "samen": ["blume", "busch"], "faser": ["schilf", "busch"]}.get(was)
        if was in ("muschel", "sand"):
            return {"x": self.rnd.uniform(300, 380)}
        if not arten:
            return None
        reif = REIF_ESSEN if was in ("beere", "pilz") else .45
        kand = [n for n in self.d["natur"] if n["art"] in arten and n["vorrat"] > 0 and n["g"] > reif]
        return min(kand, key=lambda n: abs(n["x"] - self.w["x"]) + self.rnd.uniform(0, 60)) if kand else None

    def feuerstelle(self):
        f = [n for n in self.d["natur"] if n["art"] == "feuer"]
        return min(f, key=lambda n: abs(n["x"] - self.w["x"])) if f else None

    def platz(self, x, b):
        """Sucht nahe x einen freien Bauplatz mit Breite b."""
        for d in range(0, 420, 8):
            for v in (1, -1):
                k = x + d * v
                if GEH_MIN + b / 2 < k < GEH_MAX - b / 2 and all(
                        o.get("auf") or abs(o["x"] - k) > (o["b"] + b) / 2 * .72 + 2 for o in self.d["werke"]):
                    return k
        return None

    def moeglich(self):
        """Welche Handlungen gerade Sinn ergeben. Wiederholungen fallen weg."""
        w, inv = self.w, self.w["inventar"]
        nat = {n["art"] for n in self.d["natur"]}
        m = dict(AKTIONEN)
        m.update(self.sozial_moeglich())
        weg = []
        if not inv.get("beere") and not inv.get("pilz") and not self._essbares_ding():
            weg.append("essen")
        if self.baumaterial() < 3:
            weg.append("bauen")
        if not self.d["werke"] or self.baumaterial() < 2:
            weg.append("umbauen")
        if not w["dinge"]:
            weg.append("aufstellen")
        if not inv.get("samen"):
            weg.append("pflanzen")
        if inv.get("holz", 0) < (1 if "feuer" in nat else 2):      # nachlegen geht schon mit einem
            weg.append("feuer")
        if inv.get("lehm", 0) + inv.get("sand", 0) + inv.get("stein", 0) < 1:
            weg.append("aufschuetten")
        if sum(v for v in inv.values()) + len(w["dinge"]) < 2:
            weg.append("experimentieren")
        # Dreimal kurz hintereinander am selben gescheitert: es lässt es eine Weile ruhen
        for f in w.get("fehlschlaege", []):
            # Sammeln ruht nur für den Stoff, der fehlte (siehe _beginne), nicht für alle
            if f["aktion"] != "sammeln" and self._ruht(f):
                weg.append(f["aktion"])
        if not nat & {"strandgut", "kiste", "zettel"}:
            weg.append("untersuchen")
        if w["verwandelt_tag"] >= self.tag or "verwandeln" not in w.get("faehigkeiten", []):
            weg.append("verwandeln")      # erst, wenn es selbst gemerkt hat, dass es das kann
        if w["energie"] > (92 if self.nacht() else 60):
            weg.append("schlafen")
        if len(w["letzte"]) >= 3 and len(set(w["letzte"][-3:])) == 1:
            weg.append(w["letzte"][-1])
        if "zettel" in w["letzte"][-6:]:
            weg.append("zettel")
        if not w["dinge"]:
            weg.append("ablegen")
        if not [n for n in self.d["natur"] if n["art"] == "baum" and not n.get("verkohlt")] and not self.d["werke"]:
            weg.append("klettern")
        if w.get("abschied") or self.tag - w.get("geburtstag", 1) < 5:
            weg.append("sterben")
        if not w.get("abschied"):
            weg.append("bleiben")
        # Was es selbst erfunden hat, kann es wieder tun, wie jede andere Handlung
        for k, v in sorted(w.get("eigene", {}).items(), key=lambda kv: -kv[1]["n"])[:12]:
            m[k] = T("%s (deine eigene Erfindung)") % v["beschreibung"]
        for a in weg:
            m.pop(a, None)
        return m

    def _ruht(self, f):
        """Eine Regel für alle: dreimal kurz hintereinander gescheitert, dann ruht es drei Inselstunden."""
        return f.get("serie", 1) >= 3 and self.d["minuten"] - f.get("min", -9999) < RUH_MIN

    def warum_nicht(self, a):
        """Warum eine Handlung gerade nicht geht, in Worten, damit es daraus lernen kann."""
        w, inv = self.w, self.w["inventar"]
        if a not in AKTIONEN and a not in SOZIAL and a not in w.get("eigene", {}):
            return T("«%s» kennst du nicht. Mit «erfinden» kannst du Neues tun.") % W(a)
        f = next((f for f in w.get("fehlschlaege", []) if f["aktion"] == a and self._ruht(f)), None)
        if f:
            return T("Das ist eben dreimal nicht gegangen (%s). Lass es eine Weile ruhen.") % f["grund"][:100]
        if len(w["letzte"]) >= 3 and len(set(w["letzte"][-3:])) == 1 and w["letzte"][-1] == a:
            return T("Das hast du gerade dreimal hintereinander getan. Mach zuerst etwas anderes.")
        return T({"essen": "Du hast nichts zu essen bei dir. Sammle zuerst Beeren oder Pilze.",
                "bauen": "Zum Bauen brauchst du mindestens 3 Baustoffe.",
                "umbauen": "Zum Umbauen brauchst du ein Werk und mindestens 2 Baustoffe.",
                "aufstellen": "Du trägst kein Ding, das du aufstellen könntest.",
                "pflanzen": "Zum Pflanzen brauchst du Samen.",
                "feuer": "Für ein neues Feuer brauchst du 2 Holz, zum Nachlegen 1.",
                "aufschuetten": "Zum Aufschütten brauchst du Lehm, Sand oder Stein.",
                "experimentieren": "Zum Experimentieren brauchst du mindestens zwei Stoffe oder Dinge.",
                "untersuchen": "Gerade liegt nichts herum, das man untersuchen könnte.",
                "verwandeln": "Du weisst noch nicht, dass du das kannst, oder hast dich heute schon verändert.",
                "schlafen": "Du bist gar nicht müde.",
                "zettel": "Du hast eben erst einen Zettel geschrieben.",
                "ablegen": "Du trägst nichts, was du hinlegen könntest.",
                "klettern": "Es gibt nichts, worauf du klettern könntest.",
                "sterben": "Dafür bist du noch zu jung." if self.tag - w.get("geburtstag", 1) < 5 else "Du hast schon Abschied genommen.",
                "bleiben": "Du hast keinen Abschied genommen, den du absagen könntest.",
                "helfen": "Gerade tut niemand etwas, wobei man helfen könnte.",
                "geben": "Du hast nichts, was du schenken könntest.",
                "nehmen": "Die anderen haben nichts, was man nehmen könnte."}.get(a, "Das geht gerade nicht."))

    def baumaterial(self):
        return sum(n for k, n in self.w["inventar"].items() if k in BAUSTOFFE)

    def grenzen(self):
        """Wie gross und kompliziert das Wesen schon bauen kann."""
        s = self.stufe("bauen")
        return {"teile": min(20, 5 + 2 * s), "mass": min(96, 34 + 8 * s)}

    def beginne(self, e):
        """Startet eine Handlung. Gibt False zurück, wenn sie nicht geht, und merkt sich dann, warum."""
        ev = self.d["ereignisse"]
        self.grund, vorher = None, (ev[-1] if ev else None)
        ok = self._beginne(e)
        if not ok:
            a = kurz(e.get("aktion"), 30).lower().replace("ü", "ue")
            ev = self.d["ereignisse"]
            grund = self.grund or (ev[-1]["text"] if ev and ev[-1] is not vorher else None)
            if grund and (a in AKTIONEN or a in SOZIAL or a in self.w.get("eigene", {})):
                self.misslungen(a, grund)
            self.grund = grund
        return ok

    def misslungen(self, a, grund):
        """Ein Fehlversuch mit Grund und Umständen. Kein Verbot: Unter anderen Umständen darf es wieder probieren."""
        w = self.w
        name = w.get("eigene", {}).get(a, {}).get("name") or a
        lage = "%s, %s" % (T("nachts") if self.nacht() else T("tagsüber"), W(self.d["wetter"]["art"]))
        liste = w.setdefault("fehlschlaege", [])
        grund = kurz(grund, 160)
        alt = next((f for f in liste if f["aktion"] == a and f["grund"] == grund), None)
        jetzt_min = self.d["minuten"]
        if alt:
            liste.remove(alt)
            serie = alt.get("serie", 1) + 1 if jetzt_min - alt.get("min", -9999) < 240 else 1
            alt.update(n=alt["n"] + 1, tag=self.tag, lage=lage, min=jetzt_min, serie=serie)
            alt.pop("geklappt", None)
        else:
            alt = {"aktion": a, "name": name, "grund": grund, "lage": lage, "tag": self.tag, "n": 1,
                   "min": jetzt_min, "serie": 1}
        liste.append(alt)
        del liste[:-24]
        self._pech = True
        w.pop("kurzplan", None)     # was danach kommen sollte, passt nicht mehr

    def _beginne(self, e):
        w, r = self.w, self.rnd
        a = kurz(e.get("aktion"), 30).lower().replace("ü", "ue")
        if a not in self.moeglich():
            self.grund = self.warum_nicht(a)
            return False
        # Die Insel ist endlich: Das erfährt es, statt dass die Handlung still verschwindet
        if a in ("bauen", "aufstellen") and len(self.d["werke"]) >= WERKE_MAX:
            self.grund = T("Die Insel ist voll gebaut. Für ein neues Werk müsste zuerst ein altes weg.")
            return False
        if a == "pflanzen" and len(self.d["natur"]) >= NATUR_MAX:
            self.grund = T("Die Insel ist dicht bewachsen. Ein neuer Samen findet keinen Platz mehr.")
            return False
        was, text = kurz(e.get("was"), 60), kurz(e.get("text"), 400)
        x, obj = self.ort(e.get("ziel"))
        m = re.search(r"#\s*(\d+)", kurz(e.get("ziel"), 60))
        if m and not obj:
            self.grund = T("#%s gibt es nicht (mehr).") % m.group(1)
        if a in ("betrachten", "ruhen") and not obj and self.tiefe(x) > 2:
            # Das Meer anschauen heisst: am Ufer stehen, nicht hineinlaufen
            trocken = [s for s in range(int(GEH_MIN), int(GEH_MAX), 4) if self.tiefe(s) <= -2]
            if trocken:
                x = float(min(trocken, key=lambda s: abs(s - x)))
        akt = {"art": a, "x": x, "dauer": 5.0, "zeit": 0.0, "da": False, "was": was, "text": text,
               "obj": obj["id"] if obj else None}
        if a in SOZIAL or (a == "spielen" and self.partner_genannt(e)):
            if not self.sozial_beginne(a, e, akt):
                return False
            akt["x"] = float(max(GEH_MIN, min(GEH_MAX, akt["x"])))
            w["hoehe"] = 0
            w["aktion"] = akt
            w["letzte"] = (w["letzte"] + [a])[-12:]
            return True

        if a == "sammeln":
            stoff = finde(was + " " + text, sprache.STOFFE, ("holz", "stein", "sand", "faser", "muschel", "beere",
                                                            "samen", "pilz")) or r.choice(["holz", "stein", "faser"])
            hunger = stoff in ("beere", "pilz") and w["satt"] < 30      # wer hungert, sucht weiter
            if not hunger and any(f["aktion"] == "sammeln" and stoff_im(stoff, f["grund"]) and self._ruht(f)
                                  for f in w.get("fehlschlaege", [])):
                self.grund = T("%s hast du eben dreimal vergeblich gesucht. Lass es eine Weile ruhen.") % N(stoff)
                return False
            q = self.quelle(stoff)
            if not q:
                self.grund = T("Du findest gerade nirgends %s.") % N(stoff)
                return False
            akt.update(x=q["x"], was=stoff, obj=q.get("id"), dauer=7.0)
        elif a == "gehen":
            akt["dauer"] = 1.5
            if abs(x - w["x"]) < 8 and not obj:
                akt["x"] = r.uniform(300, 1040)
        elif a == "schlafen":
            akt["dauer"] = 2.0
            if self.tiefe(w["x"]) > 2:      # zum Schlafen ans Ufer
                land = [x for x in range(GEH_MIN, GEH_MAX, 4) if self.tiefe(x) < -2]
                if land:
                    akt["x"] = float(min(land, key=lambda x: abs(x - w["x"])))
        elif a in ("ruhen", "betrachten"):
            akt["dauer"] = 14.0
        elif a == "spielen":
            akt["dauer"] = 10.0
        elif a == "abreissen":
            ding = self._ding_gemeint(e)
            if ding and obj and self.taugt(ding, NUTZEN["abreissen"]):
                ding = None         # «mit dem Hammer abreissen» meint den Hammer als Werkzeug
            if ding and (not obj or obj["art"] != "werk" or ding.lower() in kurz(e.get("was"), 60).lower()):
                akt.update(x=w["x"], obj=None, ding=ding, dauer=9.0)
            elif not obj or obj["art"] in ("zettel", "kiste", "strandgut", "feuer", "grab", "spur"):
                self.grund = self.grund or T("Da war nichts, was sich abreissen liess.")
                return False
            else:
                akt["dauer"] = 9.0
        elif a in ("graben", "aufschuetten"):
            akt["dauer"] = 11.0
            if a == "aufschuetten" and sum(w["inventar"].get(s, 0) for s in ("lehm", "sand", "stein")) < 1:
                self.grund = T("Zum Aufschütten braucht es Lehm, Sand oder Stein.")
                return False
            if re.search(r"meer|\bsea\b|ocean", (kurz(e.get("ziel"), 60) + " " + was).lower()) and not obj:
                akt["x"] = self._meerstelle(e)
        elif a in ("schwimmen", "tauchen"):
            akt.update(x=self._meerstelle(e), dauer=12.0 if a == "schwimmen" else 10.0)
        elif a == "klettern":
            if not obj or obj["art"] not in ("baum", "werk") or obj.get("verkohlt"):
                baeume = [n for n in self.d["natur"] if n["art"] == "baum" and not n.get("verkohlt")] + self.d["werke"]
                obj = min(baeume, key=lambda n: abs(n["x"] - w["x"]))
            akt.update(x=obj["x"], obj=obj["id"], dauer=8.0)
        elif a == "ablegen":
            ding = self._ding_gemeint(e) or (w["dinge"][0] if w["dinge"] else None)
            if not ding:
                self.grund = T("Du trägst nichts, was du hinlegen könntest.")
                return False
            akt.update(x=w["x"], ding=ding, dauer=3.0)
        elif a == "untersuchen":
            if not obj or obj["art"] not in ("strandgut", "kiste", "zettel"):
                kand = [n for n in self.d["natur"] if n["art"] in ("strandgut", "kiste", "zettel")]
                obj = min(kand, key=lambda n: abs(n["x"] - w["x"]))
            akt.update(x=obj["x"], obj=obj["id"])
        elif a == "experimentieren":
            stoffe = [ID(s, sprache.STOFFE) for s in re.findall(r"[a-zäöü]+", (was + " " + text).lower())]
            stoffe = [s for s in stoffe if s in w["inventar"]][:2]
            dinge = self._dinge_gemeint(e)[:2]
            if dinge and len(dinge) + len(stoffe) >= 2:     # auch Dinge, die es trägt, kann es zusammenbringen
                teile = (dinge + stoffe)[:2]
                akt.update(was="+".join(teile), dinge=dinge, dauer=9.0)
            else:
                if len(stoffe) == 1 and w["inventar"][stoffe[0]] >= 2:
                    stoffe *= 2
                if len(stoffe) < 2 or (stoffe[0] == stoffe[1] and w["inventar"][stoffe[0]] < 2):
                    self.grund = T("Zum Experimentieren braucht es zwei Stoffe oder Dinge, die du wirklich bei dir hast.")
                    return False
                akt.update(was="+".join(stoffe), dauer=9.0)
            f = self.feuerstelle()
            if f:
                akt["x"] = f["x"] + 14
        elif a in ("bauen", "umbauen", "aufstellen"):
            if not self._bau_start(akt, e, obj):
                return False
        elif a == "benennen":
            if len(text or was) < 2:
                self.grund = T("Zum Benennen braucht es einen Namen.")
                return False
            if re.search(r"\b(ich|mich|mir|selbst|me|myself|i|self)\b", kurz(e.get("ziel")).lower()):
                akt["was"] = "ich"
            if not kurz(text or was, 30).strip(" «».\"'!?,;:-"):
                self.grund = T("Zum Benennen braucht es einen Namen aus Buchstaben.")
                return False
            akt["dauer"] = 3.0
        elif a == "zettel":
            if len(text) < 2:
                self.grund = T("Ein Zettel ohne Text ist kein Zettel.")
                return False
            akt["x"] = w["x"]
        elif a == "verwandeln":
            akt.update(x=w["x"], dauer=8.0)
        elif a in ("sterben", "bleiben"):
            akt.update(x=w["x"], dauer=4.0)
        elif a == "erfinden" or a in w.get("eigene", {}):
            if a == "erfinden":
                wk = self.pruefe_wirkung(e.get("wirkung"))
                if not wk:
                    self.grund = T("Die Idee war noch zu unklar, um sie wirklich zu tun.")
                    return False
                a = self._eigen_name(wk["name"])
                eigene = w.setdefault("eigene", {})
                if a not in eigene:
                    eigene[a] = {"name": wk["name"], "beschreibung": wk["beschreibung"], "wirkung": wk,
                                 "n": 0, "tag": self.tag}
                    if len(eigene) > 30:      # Vergessenes macht Platz
                        del eigene[min((k for k in eigene if k != a), key=lambda k: (eigene[k]["n"], eigene[k]["tag"]))]
                else:
                    eigene[a]["wirkung"] = wk
            wk = w["eigene"][a]["wirkung"]
            klein = {x.lower(): x for x in w["dinge"]}
            fehlt = [s for s, n in wk["braucht"].items()
                     if w["inventar"].get(s, 0) < n and s.lower() not in klein]
            if fehlt:
                self.grund = T("Für «%s» fehlt dir: %s.") % (wk["name"], ", ".join(W(s) for s in fehlt))
                return False
            if not e.get("ziel"):
                akt["x"] = w["x"]
            akt.update(art=a, dauer=wk["dauer"], wirkung=wk)
        self._werkzeug_waehlen(akt, e)
        if akt.get("werkzeug") and a in ("abreissen", "bauen", "umbauen"):
            akt["dauer"] = round(akt["dauer"] * (.55 if a == "abreissen" else .75), 1)
        akt["x"] = float(max(GEH_MIN, min(GEH_MAX, akt["x"])))
        if a not in ("klettern", "ruhen", "betrachten", "schlafen", "zettel", "benennen", "essen", "spielen",
                     "verwandeln", "sterben", "bleiben"):
            w["hoehe"] = 0          # für alles andere steigt es zuerst hinunter
        w["aktion"] = akt
        w["letzte"] = (w["letzte"] + [a])[-12:]
        return True

    def _pruefe_teile(self, roh, mass, n_max, stoffe):
        """Macht aus einem LLM-Entwurf eine gültige Liste von Formen."""
        out = []
        grund = MATERIALFARBE.get(stoffe[0] if stoffe else "holz", "#8a5f3c")
        for t in (roh if isinstance(roh, list) else [])[:n_max]:
            if not isinstance(t, dict):
                continue
            form = kurz(t.get("form"), 12).lower()
            form = next((f for f in ("rechteck", "kreis", "dreieck", "linie", "bogen")
                         if f in form or sprache.TEILFORMEN[f] in form), "rechteck")
            x, y = zahl(t.get("x")), zahl(t.get("y"))
            b, h = zahl(t.get("b", t.get("breite")), 6), zahl(t.get("h", t.get("hoehe")), 6)
            if form != "linie":
                b, h = max(1, abs(b)), max(1, abs(h))
            out.append({"form": form, "x": x, "y": max(0, y), "b": b, "h": h,
                        "farbe": farbe(t.get("farbe"), grund)})
        if not out:
            return None
        x0 = min(min(t["x"], t["x"] + t["b"]) for t in out)
        x1 = max(max(t["x"], t["x"] + t["b"]) for t in out)
        y0 = min(min(t["y"], t["y"] + t["h"]) for t in out)
        y1 = max(max(t["y"], t["y"] + t["h"]) for t in out)
        gross = max(x1 - x0, y1 - y0, 1)
        f = min(1.0, mass / gross)
        if gross < 10:
            f = 14.0 / gross
        for t in out:
            t["x"] = round((t["x"] - x0) * f, 1)
            t["y"] = round((t["y"] - y0) * f, 1)
            t["b"], t["h"] = round(t["b"] * f, 1), round(t["h"] * f, 1)
        return out, max(4, int(round((x1 - x0) * f))), max(3, int(round((y1 - y0) * f)))

    def _bau_start(self, akt, e, obj):
        w, r = self.w, self.rnd
        a, g = akt["art"], self.grenzen()
        stoffe = sorted((k for k in w["inventar"] if k in BAUSTOFFE), key=lambda k: -w["inventar"][k])
        entwurf = e.get("entwurf") if isinstance(e.get("entwurf"), dict) else {}
        ding = None
        if a == "aufstellen":
            s = (akt["was"] + " " + akt["text"]).lower()
            ding = next((d for d in w["dinge"] if d.lower() in s or (s.strip() and s.strip() in d.lower())), None)
            ding = ding or self._ding_gemeint(e) or (w["dinge"][0] if len(w["dinge"]) == 1 else None)
            if not ding:
                self.grund = T("Welches Ding? Nenne eines, das du bei dir hast.")
                return False
            stoffe = stoffe or ["holz"]
        if a == "umbauen":
            if not obj or obj["art"] != "werk":
                self.grund = self.grund or T("Umbauen geht nur bei einem Werk, das schon steht.")
                return False
        if e.get("grosswerk"):
            g = {"teile": 36, "mass": 120}
        gp = self._pruefe_teile(entwurf.get("teile"), g["mass"], g["teile"], stoffe)
        if not gp:
            gp = self._pruefe_teile(vorlage(r, stoffe, g["mass"] * r.uniform(.5, 1)), g["mass"], 20, stoffe)
        teile, b, h = gp
        if a != "aufstellen":   # Baukosten nach Fläche, bei wenig Material wird es kleiner
            kosten = max(2, int(sum(abs(t["b"] * t["h"]) for t in teile) / 170))
            vorhanden = self.baumaterial()
            if kosten > vorhanden:
                f = max(.7 if e.get("grosswerk") else .35, math.sqrt(vorhanden / float(kosten)))
                teile = [dict(t, **{k: round(t[k] * f, 1) for k in "xybh"}) for t in teile]
                b, h, kosten = max(4, int(b * f)), max(3, int(h * f)), vorhanden
            genutzt = []
            extra = self._ding_gemeint(e) if a == "bauen" else None
            if extra and self.taugt(extra, NUTZEN["bauen"]):
                extra = None        # mit dem Hammer baut man, man verbaut ihn nicht
            info = self.dingwesen(extra) if extra else None
            if info and info.get("faerbt"):      # Farbe verbaut man nicht, man malt damit an
                self.weg(extra, T("beim Bauen zum Anmalen verbraucht"))
                teile = [dict(t, farbe=info["faerbt"]) for t in teile]
                self.ereignis(T("Du hast das Werk mit «%s» angemalt.") % dingkern(extra), T("Farbe macht Dinge farbig."))
                extra = None
            elif info and not info.get("stoff"):
                self.ereignis(T("«%s» lässt sich nicht verbauen, es hält nichts zusammen.") % dingkern(extra))
                extra = None
            if extra:       # ein Ding aus dem Besitz wird eingebaut und macht das Werk billiger
                self.weg(extra, T("in ein Werk eingebaut"))
                genutzt.append(extra)
                kosten = max(1, kosten - 3)
            menge = {}
            for s in stoffe:
                n = min(kosten, w["inventar"].get(s, 0))
                if n > 0:
                    self.nimm(s, n)
                    genutzt.append(s)
                    menge[s] = n
                    kosten -= n
                if kosten <= 0:
                    break
        else:
            self.weg(ding, T("als Werk aufgestellt"))
            genutzt, menge = [ding], {}
        leuchtend = bool({"leuchtstoff", "kohle"} & set(genutzt)) or \
            any("leuchtend" in self.eigenschaften_von(g) for g in genutzt if g not in BAUSTOFFE)
        leuchtet = leuchtend and (a == "aufstellen" or bool(entwurf.get("leuchtet")))
        name = kurz(entwurf.get("name") or akt["was"] or ding or T("Namenloses"), 40)
        if a == "umbauen":
            self.werk_zerstoert(obj, "umgebaut", .5)
            obj.update(teile=teile, b=b, h=h, fertig=0.0, umgebaut=self.tag, grund=None,
                       leuchtet=leuchtet or obj.get("leuchtet", False),
                       stoffe=sorted(set(obj.get("stoffe", []) + genutzt)),
                       menge={s: obj.get("menge", {}).get(s, 0) + menge.get(s, 0) for s in set(obj.get("menge", {})) | set(menge)})
            obj["grund"] = self._fuesse(obj)       # neue Form, neue Füsse: der Boden darunter gilt neu
            akt.update(werk=obj["id"], x=obj["x"], dauer=14.0 + len(teile) * 1.5)
            self.version += 1
            return True
        auf = None
        if obj and obj["art"] == "werk" and self.werk_basis(obj) + obj["h"] + h < HOEHE - 12 \
                and not any(u.get("auf") == obj["id"] for u in self.d["werke"]):
            auf, x = obj["id"], obj["x"]
        else:
            x = self.platz(akt["x"], b)
            if x is None:
                self.ereignis(T("Du findest keinen freien Platz zum Bauen."), T("Wo alles voll ist, muss etwas weg."))
                for s in genutzt:      # alles zurück, was dafür genommen wurde
                    if s in BAUSTOFFE:
                        self.gib(s, menge.get(s, 1))
                    else:
                        self.trage(s)
                return False
        o = {"id": self._id(), "art": "werk", "name": name, "x": round(x, 1), "b": b, "h": h,
             "teile": teile, "fertig": 0.0, "tag": self.tag, "auf": auf, "leuchtet": leuchtet,
             "stoffe": genutzt, "menge": menge, "text": kurz(akt["text"], 200)}
        o["grund"] = self._fuesse(o)
        o["von"] = self.rufname(w)
        o["von_wid"] = w.get("wid")
        o["gedanke"] = kurz(w.get("gedanke"), 200)
        self.d["werke"].append(o)
        self.version += 1
        akt.update(werk=o["id"], x=x - b / 2 - 8 if x - b / 2 > GEH_MIN + 10 else x + b / 2 + 8,
                   dauer=14.0 + len(teile) * 1.5)
        return True

    def _abschluss(self, akt):
        """Die Handlung ist fertig: Folgen in der Welt und im Wesen."""
        w, r, a = self.w, self.rnd, akt["art"]
        w["aktion"] = None
        self._pech = False
        obj = self.finde(akt["obj"]) if akt.get("obj") else None
        was, text, glueck = akt["was"], akt["text"], 0.0

        if akt.get("mit"):          # mit einem anderen Wesen
            glueck = self.sozial_abschluss(akt)
        elif a in ("schwimmen", "tauchen", "klettern", "ablegen"):
            glueck = self._frei(akt, obj)
        elif a == "sammeln":
            if akt.get("obj") and (not obj or obj["vorrat"] < 1):
                self.ereignis(T("Da war nichts mehr zu holen."))
                glueck = -2
            elif was in ("sand", "muschel") and self.tiefe(akt["x"]) > 3:
                self.ereignis(T("Wo du %s sammeln wolltest, steht jetzt Wasser.") % N(was),
                              T("Am Strand sammelt man am besten bei Ebbe."))
                glueck = -2
            elif self.dunkel() and r.random() < .35:
                self.ereignis(T("Im Dunkeln hast du nichts gefunden."), T("Nachts sieht man schlecht."))
                glueck = -1
            else:
                n = r.randint(1, 3) + (1 if self.stufe("sammeln") > 1 else 0)
                wz = (akt.get("werkzeug") or {}).get("art")
                if wz == "tragen" or (wz == "schneiden" and was in ("holz", "faser")):
                    n += 2
                elif wz:
                    akt["werkzeug"]["half"] = False
                if obj and obj.get("verkohlt") and was == "holz":
                    was = "kohle"
                self.gib(was, n)
                akt["menge"] = n
                if obj:
                    obj["vorrat"] -= 1
                    if obj["art"] == "pilz" and obj["vorrat"] <= 0:
                        obj.update(g=.05, vorrat=3)
                    self.version += 1
                self.ereignis(T("Du hast %d× %s gesammelt.") % (n, N(was)))
                glueck = 1
                if was == "holz" and r.random() < .12:
                    self.trage(T("ein seltsam geformter Ast"))
        elif a == "essen" and self._dinge_gemeint({"was": was, "text": text}) and not any(
                (self.d.get("dingnahrung", {}).get(x)) for x in self._dinge_gemeint({"was": was, "text": text})) and not (
                stoff_im("beere", was + text) or stoff_im("pilz", was + text)):
            x = self._dinge_gemeint({"was": was, "text": text})[0]
            self.ereignis(T("Du hast in «%s» gebissen. Das kann man nicht essen.") % dingkern(x), T("%s kann man nicht essen.") % dingkern(x))
            self.misslungen("essen", T("%s kann man nicht essen.") % dingkern(x))
            glueck = -2
        elif a == "essen" and self._essbares_ding(was + " " + text) and (
                not (w["inventar"].get("beere") or w["inventar"].get("pilz")) or self._essbares_ding(was + " " + text, True)):
            ding = self._essbares_ding(was + " " + text)      # selbst Zubereitetes: sättigt so viel, wie drin war
            self.weg(ding, T("aufgegessen"))
            plus = self.d["dingnahrung"].pop(ding, 20)
            vorher = w["satt"]
            w["satt"] = min(100, w["satt"] + plus)
            w["hunger_std"] = 0
            self.ereignis(T("Du hast «%s» gegessen.") % ding)
            akt["gegessen"] = ding
            glueck = 4 if vorher < 40 else 1
        elif a == "essen":
            stoff = "pilz" if (w["inventar"].get("pilz") and (stoff_im("pilz", was) or not w["inventar"].get("beere"))) else "beere"
            if self.nimm(stoff):
                vorher = w["satt"]
                warm = self.feuerstelle_nah()
                w["satt"] = min(100, w["satt"] + (40 if warm else 28))
                glueck = (4 if vorher < 40 else 1 if vorher < 80 else -2) + (1 if warm else 0)
                if warm:
                    self.ereignis(T("Du hast %s am Feuer gegessen. Warm macht es satter.") % N(stoff),
                                  T("Am Feuer gewärmtes Essen macht satter."))
                else:
                    self.ereignis(T("Du hast %s gegessen.") % N(stoff))
                akt["gegessen"] = stoff
                if stoff == "pilz":
                    w["leuchtet_bis"] = self.d["minuten"] + 900
                    self.ereignis(T("Dein Bauch beginnt zu leuchten."), T("Von Pilzen leuchtet man."))
                    self.vielleicht_entdecken(.08)
        elif a == "schlafen":
            w["zustand"] = "schlaf"
            self.ereignis(T("Du legst dich hin."))
        elif a == "ruhen":
            w["energie"] = min(100, w["energie"] + 3)
        elif a == "betrachten":
            ziel = obj["name"] if obj and obj["art"] == "werk" else N(obj["art"]) if obj else T("die Insel")
            if obj and obj["art"] == "grab" and obj.get("inhalt"):
                ziel += T(". Darauf steht: «%s»") % obj["inhalt"]
            self.ereignis(T("Du hast lange hingeschaut (%s).") % ziel)
            if self.nacht() and self.d["wetter"]["art"] == "klar":
                glueck = 3
        elif a == "spielen":
            w["langeweile"] = max(0, w["langeweile"] - 25)
            glueck = 2
            self.ereignis(T("Du hast gespielt%s.") % (": " + text[:90] if text else ""))
            self.vielleicht_entdecken(.015)
        elif a in ("bauen", "umbauen", "aufstellen"):
            o = self.finde(akt["werk"])
            if o:
                o["fertig"] = 1.0
                self.version += 1
                verb = T({"bauen": "gebaut", "umbauen": "umgebaut", "aufstellen": "aufgestellt"}[a])
                self.ereignis(T("Du hast «%s» %s (#%d).") % (o["name"], verb, o["id"]))
                self.schreibe(T("Ich habe «%s» %s.") % (o["name"], verb), "werk")
                glueck = 5
            else:
                self.ereignis(T("Dein Werk war weg, bevor es fertig wurde."))
                glueck = -5
        elif a == "abreissen" and akt.get("ding") in w["dinge"]:
            ding = akt["ding"]
            self.weg(ding, T("auseinandergenommen"))
            # Teile tragen nur den Kern des Namens (keine Namen in Namen). Material gibt nur ein ursprüngliches Ding,
            # nicht schon Zerlegtes oder Zusammengesetztes: sonst entstünde endlos Stoff aus dem Nichts.
            echt = not ist_teile(ding) and "Teile von" not in ding and not ist_gemischt(ding)
            teile = T("Teile von «%s»") % dingkern(ding) if not ist_teile(ding) else None
            for _ in range(r.randint(1, 2) if echt else 0):
                self.gib(r.choice(["holz", "stein", "faser"]), 1)
            if teile:
                self.trage(teile)
            rest = T(" und etwas Material") if echt else ""
            self.ereignis(T("Du hast %s auseinandergenommen.%s") % (ding, T(" Übrig sind %s%s.") % (teile, rest) if teile else
                                                                     T(" Übrig ist nur etwas Material.") if echt else
                                                                     T(" Übrig ist nichts Brauchbares.")))
            self.schreibe(T("Ich habe %s auseinandergenommen.") % ding, "werk")
            glueck = 3
        elif a == "abreissen" and obj:
            name = obj.get("name") or N(obj["art"])
            if obj["art"] == "werk":
                baustoffe = [s for s in obj.get("stoffe", []) if s in BAUSTOFFE]
                for s in obj.get("stoffe", []):
                    if s in BAUSTOFFE:      # etwa die Hälfte kommt zurück, nie mehr als verbaut
                        n = obj["menge"].get(s, 0) if obj.get("menge") else \
                            int(obj["b"] * obj["h"] / 400) // max(1, len(baustoffe))
                        # etwa die Hälfte kommt zurück, mit Werkzeug sorgfältiger mehr, aber nie alles
                        self.gib(s, max(1, int(round(n * (.85 if akt.get("werkzeug") else .6)))))
                    else:
                        self.trage(s)
                self._werk_weg(obj)
                self.werk_zerstoert(obj)
                self.schreibe(T("Ich habe «%s» abgerissen.") % name, "werk")
            else:
                stoff, n = {"baum": ("holz", 5), "stein": ("stein", 4), "busch": ("faser", 3),
                            "schilf": ("faser", 3)}.get(obj["art"], ("samen", 1))
                self.gib(stoff, n)
                self.d["natur"].remove(obj)
                self.version += 1
            self.ereignis(T("Du hast %s zerstört.") % name)
            w["langeweile"] = max(0, w["langeweile"] - 15)
            glueck = (w["eigenschaften"]["zerstoerungslust"] - 45) / 12.0
        elif a in ("graben", "aufschuetten"):
            vz, rad = (-1 if a == "graben" else 1), 13 + 2 * self.stufe(a)
            hub = 9
            werkzeug = (akt.get("werkzeug") or {}).get("name")
            if werkzeug and a == "graben":        # mit Werkzeug geht mehr in gleicher Zeit
                rad += 6
                hub *= 1.6
            if a == "aufschuetten":     # aus nichts wird nichts: je mehr Material, desto höher
                akt["n"] = 0
                for s in ("lehm", "sand", "stein"):
                    while akt["n"] < (9 if werkzeug else 6) and self.nimm(s):
                        akt["n"] += 1
                hub = 4.5 * akt["n"]
            gel, mitte = self.d["gelaende"], int(akt["x"])
            unter = self.tiefe(mitte) > 0
            for i in range(max(GEH_MIN - 3, mitte - rad), min(GEH_MAX + 3, mitte + rad)):
                d = vz * hub * (.5 + .5 * math.cos((i - mitte) / float(rad) * math.pi))
                gel[i] = int(max(BODEN_MIN, min(BODEN_MAX, round(gel[i] + d))))
            self.gel_version += 1
            self.version += 1
            erstickt = [n for n in self.d["natur"] if n["art"] == "feuer" and abs(n["x"] - mitte) < rad]
            if a == "aufschuetten" and erstickt:     # Sand und Erde ersticken ein Feuer
                for n in erstickt:
                    self.d["natur"].remove(n)
                self.ereignis(T("Das Feuer ist unter der Erde erstickt."), T("Erde und Sand löschen ein Feuer."))
            if a == "graben":
                stoff = "sand" if mitte < 420 else "lehm"
                self.gib(stoff, r.randint(2, 4) + (3 if werkzeug else 0))
                self.ereignis(T("Du hast gegraben und %s gefunden.") % N(stoff))
                if r.random() < .15:
                    fund = T(r.choice(["ein alter Knochen", "ein runder Stein mit Loch", "eine grüne Scherbe",
                                       "ein versteinertes Schneckenhaus"]))
                    self.trage(fund)
                    self.ereignis(T("Beim Graben kam etwas zum Vorschein: %s.") % fund)
                    glueck = 5
            else:
                if unter and self.tiefe(mitte) <= 0:
                    self.ereignis(T("Wo vorher Meer war, ist jetzt Land. Du hast es selbst gemacht."))
                    self.schreibe(T("Ich habe im Meer neues Land aufgeschüttet."), "entdeckung")
                    glueck = 8
                elif unter:
                    self.ereignis(T("Du hast %d Ladungen ins Meer geschüttet. Der Grund ist höher, aber noch unter Wasser.")
                                  % akt["n"])
                    glueck = 2
                else:
                    self.ereignis(T("Du hast %d Ladungen aufgeschüttet.") % akt["n"])
                    glueck = 1
        elif a == "pflanzen" and self.nimm("samen"):
            art = finde(was + " " + text, sprache.NATUR, ("baum", "busch", "blume")) or r.choice(["baum", "busch", "blume"])
            x = akt["x"]
            if self.tiefe(x) > 1:
                self.ereignis(T("Unter Wasser geht der Samen nicht auf."), T("Im Wasser wächst nichts."))
                glueck = -2
            elif x < 425 and self.boden(x) < MEER + 20:      # flacher Sandstrand
                self.ereignis(T("Im Sand geht der Samen nicht auf."), T("Im Sand wächst nichts."))
                glueck = -2
            else:
                self._natur(art, x, .04, gepflanzt=True)
                self.ereignis(T("Du hast einen Samen gepflanzt (%s).") % N(art))
                glueck = 2
        elif a == "feuer" and any(n["art"] == "feuer" and abs(n["x"] - akt["x"]) < 40 for n in self.d["natur"]):
            f = min((n for n in self.d["natur"] if n["art"] == "feuer"), key=lambda n: abs(n["x"] - akt["x"]))
            if f["g"] >= 2.5:
                self.ereignis(T("Das Feuer ist schon gross genug, mehr Holz passt nicht."))
                glueck = 0
            elif self.nimm("holz"):
                nass = self.d["wetter"]["naesse"] > .65        # dieselbe Regel wie beim Anzünden
                f["g"] = min(2.5, f["g"] + (.3 if nass else .8))
                self.version += 1
                if nass:
                    self.ereignis(T("Du hast nasses Holz nachgelegt. Es zischt und raucht, das Feuer wächst kaum."),
                                  T("Nasses Holz brennt schlecht."))
                    glueck = 0
                else:
                    self.ereignis(T("Du hast Holz nachgelegt. Das Feuer brennt wieder kräftiger."), T("Holz nachlegen hält ein Feuer am Leben."))
                    glueck = 2
            else:
                self.ereignis(T("Da brennt schon ein Feuer. Zum Nachlegen bräuchtest du Holz."))
                glueck = 0
        elif a == "feuer" and self.nimm("holz", 2):
            fx = max(GEH_MIN, akt["x"] - 16)
            if self.tiefe(fx) > 1:
                self.gib("holz", 2)
                self.ereignis(T("Im Wasser lässt sich kein Feuer machen."), T("Feuer und Wasser vertragen sich nicht."))
                glueck = -2
            elif self.d["wetter"]["naesse"] > .65:
                self.ereignis(T("Das Holz ist zu nass, es raucht nur."), T("Nasses Holz brennt nicht."))
                glueck = -3
            else:
                self._natur("feuer", fx, 1.0)
                self.ereignis(T("Das Feuer brennt."))
                glueck = 3
        elif a == "experimentieren":
            glueck = self._experiment_dinge(akt) if akt.get("dinge") else self._experiment(was)
        elif a == "untersuchen" and obj:
            self.d["natur"].remove(obj)
            self.version += 1
            inhalt = obj.get("inhalt", T("nichts"))
            if obj["art"] == "zettel":
                w["gehoert"].append({"art": "zettel", "text": inhalt})
                for p in self.d["post"]:        # der Mensch soll sehen, dass es den Zettel gefunden hat
                    if p["von"] == "mensch" and p.get("zettel") == obj["id"]:
                        p["gefunden"] = T("Tag %d, %s") % (self.tag, self.uhr())
                w["briefe"] = (w.get("briefe", []) + [{"text": kurz(inhalt, 300), "tag": self.tag,
                                                       "beantwortet": False}])[-10:]
                self.ereignis(T("Du hast einen Zettel gefunden. Darauf steht: «%s»") % inhalt)
                # Der Zettel bleibt ein Ding: es kann ihn behalten, hinlegen oder weitergeben, und andere lesen ihn
                name = T("ein Zettel vom Menschen (Tag %d)") % self.tag
                self.schrift(name, inhalt)
                w.setdefault("gelesen", []).append(name)
                self.trage(name)
            else:
                self.trage(inhalt)
                self.ereignis(T("Du hast etwas gefunden: %s%s.") % (
                    inhalt, T(". Es ist aus dem Himmel gefallen") if obj["art"] == "kiste" else ""))
            w["langeweile"] = max(0, w["langeweile"] - 30)
            glueck = 5
        elif a == "benennen":
            neu = kurz(text or was, 30).strip(" «».\"'")
            if was == "ich":
                if not w["name"]:
                    w["name"] = neu
                    self.schreibe(T("Ab heute heisse ich %s.") % neu, "geburt")
            elif obj and obj["art"] == "werk":
                obj["name"] = neu
                self.version += 1
            else:
                self.d["orte"][neu] = int(akt["x"])
                while len(self.d["orte"]) > 12:
                    self.d["orte"].pop(next(iter(self.d["orte"])))
            self.ereignis(T("Du hast einen Namen vergeben: %s.") % neu)
            glueck = 2
        elif a == "zettel":
            self.d["post"].append({"von": "wesen", "wer": self.rufname(w), "text": kurz(text, 400), "tag": self.tag,
                                   "uhr": self.uhr(), "gelesen": False})
            del self.d["post"][:-200]
            self.ereignis(T("Du hast dem Menschen einen Zettel geschrieben."))
            for b in w.get("briefe", []):
                b["beantwortet"] = True
            glueck = 2
        elif a == "verwandeln":
            glueck = 3 if self.verwandle(was, text) else -1
        elif a == "sterben":
            w["abschied"] = {"tag": self.tag, "worte": kurz(text, 400)}
            self.ereignis(T("Du hast beschlossen zu gehen. Am Morgen ist es so weit, wenn du dabei bleibst."))
            self.schreibe(T("Ich habe beschlossen zu gehen."), "notiz")
        elif a == "bleiben":
            w.pop("abschied", None)
            self.ereignis(T("Du hast es dir anders überlegt. Du bleibst."))
            self.schreibe(T("Ich bleibe doch."), "notiz")
            glueck = 4
        elif akt.get("wirkung"):
            glueck = self._eigenes(akt, obj)

        w["langeweile"] = max(0, w["langeweile"] - (12 if a not in w["letzte"][-4:-1] else 2))
        if a not in ("gehen", "schlafen", "ruhen") and a not in SOZIAL and not self._pech and glueck >= 0:
            self.uebe(a)       # geschickter wird man durch Gelingen, nicht durch Misslingen
        if akt.get("werkzeug") or akt.get("unnuetz"):
            self._werkzeug_erfahrung(akt)
        if glueck > 0 and not self._pech:     # was früher nicht ging, hat jetzt geklappt
            offen = [f for f in w.get("fehlschlaege", []) if f["aktion"] == a and "geklappt" not in f]
            if offen:
                offen[-1]["geklappt"] = self.tag
        self._fuehle(a, glueck)
        self._erfahre(akt, a, glueck)

    # ---------- Eigene Erfindungen: das LLM erfindet, die Welt prüft und setzt um ----------

    def weg(self, ding, wie):
        """Ein Ding verlässt seinen Besitz. Es merkt sich, wohin, damit es nicht mehr damit rechnet."""
        w = self.w
        if ding in w["dinge"]:
            w["dinge"].remove(ding)
        if ding in w["dinge"]:       # es trägt noch ein zweites davon
            return
        w["verloren"] = ([v for v in w.get("verloren", []) if v["ding"] != ding] +
                         [{"ding": ding, "wie": wie, "tag": self.tag}])[-10:]

    def dingwesen(self, ding):
        return self.d.get("dingwesen", {}).get(ding)

    def kenne_ding(self, ding, info):
        """Die Welt merkt sich, wie ein Ding in echt ist. Das gilt dann überall: Werkzeug, Essen, Bauen, Feuer, Farbe."""
        info = {"eigen": [e for e in info.get("eigen", []) if e in dict(DING_EIGEN)],
                "satt": int(max(0, min(100, info.get("satt") or 0))), "stoff": info.get("stoff") if info.get("stoff") in DING_STOFFE else "",
                "brennt": bool(info.get("brennt")), "faerbt": farbe(info["faerbt"]) if info.get("faerbt") else "",
                "geschaetzt": bool(info.get("geschaetzt"))}
        for feld, wert in (("dingwesen", info), ("dingeigen", info["eigen"]), ("dingnahrung", info["satt"])):
            t = self.d.setdefault(feld, {})
            t.pop(ding, None)
            if wert or feld != "dingnahrung":
                t[ding] = wert
            for k in list(t)[:-120]:
                del t[k]
        return info

    def _neu_ding(self, ding, geschenk=False):
        """Ein Ding kommt in die Welt. Selbst Gemachtes kennt die Welt schon. Ein Geschenk gilt sofort nach den
        Wortregeln, alles andere wartet aufs Gehirn. Erfundenes und Seltsames (kein echter Gegenstand) bleibt,
        wie es ist."""
        if not ding or self.dingwesen(ding) or ding in self.d.get("dingeigen", {}) or ding in self.d.get("ding_fremd", []):
            return
        if ding in self.d.get("schriften", {}):
            self.kenne_ding(ding, {"eigen": ["flach", "leicht", "biegsam"], "stoff": "papier", "brennt": True})
        elif geschenk:
            self.kenne_ding(ding, ding_schaetzen(ding))
        elif "«" in ding or ist_teile(ding) or ist_gemischt(ding):     # Bruchstücke und Mischungen
            self.d["ding_fremd"] = (self.d.get("ding_fremd", []) + [ding])[-200:]
        elif ding not in self.d.setdefault("ding_offen", []):
            self.d["ding_offen"] = (self.d["ding_offen"] + [ding])[-60:]

    def ding_fremd(self, ding):
        """Kein echter Gegenstand: die Welt legt ihm keine Physik fest, es bleibt bei dem, was sein Name sagt."""
        for feld in ("dingwesen", "dingeigen", "dingnahrung"):
            if self.d.get(feld, {}).get(ding, {}) is not None and (feld != "dingwesen" or self.dingwesen(ding)):
                if feld == "dingwesen" or self.dingwesen(ding) is None or self.dingwesen(ding).get("geschaetzt"):
                    self.d.get(feld, {}).pop(ding, None)
        self.d["ding_fremd"] = (self.d.get("ding_fremd", []) + [ding])[-200:]

    def _essbares_ding(self, gemeint="", genannt=False):
        """Ein getragenes Ding aus Essbarem (selbst zubereitet). genannt: nur wenn es ausdrücklich gemeint ist."""
        nahrung = self.d.get("dingnahrung", {})
        dinge = [x for x in self.w["dinge"] if x in nahrung]
        g = gemeint.lower()
        treffer = [x for x in dinge if g.strip() and (x.lower() in g or g.strip() in x.lower())]
        return (treffer or ([] if genannt else dinge) or [None])[0]

    def schrift(self, ding, text):
        """Ein Ding, auf dem etwas geschrieben steht (Zettel, Tagebuch). Wer es bekommt, kann es lesen."""
        s = self.d.setdefault("schriften", {})
        s[ding] = kurz(text, 600)
        for k in list(s)[:-60]:
            del s[k]

    def trage(self, ding):
        """Es nimmt ein Ding an sich. Ist es zu viel, bleibt das älteste liegen, wo es gerade ist."""
        w = self.w
        text = self.d.get("schriften", {}).get(ding)
        if text and ding not in w.setdefault("gelesen", []):       # Geschriebenes liest man, wenn man es in der Hand hat
            w["gelesen"] = (w["gelesen"] + [ding])[-40:]
            self.ereignis(T("Du liest, was in «%s» steht: «%s»") % (ding, text))
        w["dinge"].append(ding)
        self._neu_ding(ding)
        w["verloren"] = [v for v in w.get("verloren", []) if v["ding"] != ding]
        while len(w["dinge"]) > DINGE_MAX:
            alt = w["dinge"][0]
            self.weg(alt, T("liegen gelassen, weil es zu viel zu tragen war"))
            self._natur("strandgut", max(GEH_MIN, min(GEH_MAX, w["x"] + self.rnd.uniform(-10, 10))), 1.0, inhalt=alt,
                        abgelegt=True, von_wid=w.get("wid"))
            self.ereignis(T("Du kannst nicht mehr alles tragen. %s liegt jetzt hier am Boden.") % (alt[:1].upper() + alt[1:]))

    def _meerstelle(self, e):
        """Wohin im Meer: links oder rechts, sonst das nähere Ufer. Es sucht dort offenes Wasser."""
        s = " ".join(kurz(e.get(k), 60) for k in ("ziel", "was", "text")).lower()
        w, f = self.w, self.flut()
        if re.search(r"rechts|klippe|wald|right|cliff|forest|east", s):
            seite = 1
        elif re.search(r"links|strand|left|beach|west", s):
            seite = -1
        else:
            seite = 1 if w["x"] > (GEH_MIN + GEH_MAX) / 2 else -1
        mitte = (GEH_MIN + GEH_MAX) // 2
        rand = range(GEH_MAX, mitte, -2) if seite > 0 else range(GEH_MIN, mitte, 2)
        wasser = [x for x in rand if self.tiefe(x) > 6]
        if not wasser:      # hier ist kein Meer mehr, dann eben am Rand
            return float(GEH_MAX - 4 if seite > 0 else GEH_MIN + 4)
        if any(k in s for k in ("seicht", "flach", "ufer", "nah", "shallow", "shore", "near", "close")):
            seicht = [x for x in wasser if 12 < self.tiefe(x) < 22] or wasser[-max(1, len(wasser) // 3):]
            return float(self.rnd.choice(seicht))
        tief = wasser[:max(1, len(wasser) // 2)]
        return float(self.rnd.choice(tief))

    def _baumhoehe(self, n):
        v = math.sin(n["v"] * 127.1 + 11.7) * 43758.5453
        v -= math.floor(v)
        return (10 + n["g"] * (44 + v * 26)) * .72

    def _frei(self, akt, obj):
        """Schwimmen, Tauchen, Klettern, Ablegen: was die Welt daraus macht."""
        w, r, a = self.w, self.rnd, akt["art"]
        x = w["x"]
        tiefe = self.tiefe(x)
        sturm = self.d["wetter"]["art"] == "sturm"
        if a in ("schwimmen", "tauchen") and tiefe < 4:
            self.misslungen(a, T("Hier war kein Wasser, nur Boden."))
            return -1
        wz = (akt.get("werkzeug") or {}).get("art")
        # Im tiefen Wasser zahlt das Strampeln schon die Kraft (_koerper_tick), sonst die Handlung selbst
        if a == "schwimmen":
            if tiefe <= 14:
                w["energie"] = max(0, w["energie"] - (3 if wz else 6))
            if sturm and wz:
                self.ereignis(T("Im Sturm hat dich %s getragen. Die Wellen konnten dir wenig anhaben.") % akt["werkzeug"]["name"])
                return 4
            w["satt"] = max(0, w["satt"] - 3)
            if sturm:
                w["laune"] = max(0, w["laune"] - 8)
                self.ereignis(T("Du bist im Sturm geschwommen. Die Wellen haben dich herumgeworfen."),
                              T("Im Sturm ist das Meer wild."))
                return -2
            warm = "kühl und dunkel" if self.nacht() else ("warm" if self.d["wetter"]["art"] == "klar" else "frisch")
            self.ereignis(T("Du bist im Meer geschwommen. Das Wasser war %s.") % T(warm))
            self.vielleicht_entdecken(.02)
            return 4
        if a == "tauchen":
            w["energie"] = max(0, w["energie"] - (8 if tiefe <= 14 else 4))      # das Abtauchen selbst kostet
            if tiefe < 12:
                self.misslungen(a, T("Das Wasser war zu seicht zum Tauchen."))
                return -1
            # Unter Wasser gibt es keine Luft. Wie lange es aushält, wächst mit Übung (in Sekunden).
            atem = 3 + 2.5 * self.stufe("tauchen") + {"luft": 5, "schwimmen": 1}.get(wz, 0) + \
                (3 if self.merkmal("schwanz") == "flosse" else 0)
            if atem < tiefe / 6.5:       # je tiefer, desto länger muss die Luft reichen
                w["energie"] = max(0, w["energie"] - 10)
                w["laune"] = max(0, w["laune"] - 8)
                self.ereignis(T("Unter Wasser ging dir die Luft aus. Du musstest schnell hinauf und hast Wasser geschluckt."),
                              T("Unter Wasser kann ich nicht atmen. Ich muss vorher auftauchen."))
                self.misslungen(a, T("Die Luft ging aus, bevor du unten warst."))
                return -3
            self.vielleicht_entdecken(.03)
            wurf = r.random() / (2.5 if wz == "sehen" else 1) * (1.6 if self.dunkel() else 1)
            if wurf < .12:
                fund = r.choice([T(f) for f in FUNDE if T(f) not in w["dinge"]] or [T(f) for f in FUNDE])
                self.trage(fund)
                self.ereignis(T("Am Meeresgrund hast du etwas gefunden: %s.") % fund)
                self.schreibe(T("Ich bin getaucht und habe am Grund %s gefunden.") % fund, "entdeckung")
                return 7
            if wurf < .55:
                n = r.randint(1, 3)
                self.gib("muschel", n)
                self.ereignis(T("Am Meeresgrund lagen Muscheln. Du hast %d mitgenommen.") % n)
                return 4
            if wurf < .7:
                self.gib("sand", 2)
                self.ereignis(T("Am Grund ist nur Sand. Du hast eine Handvoll mitgebracht."))
                return 2
            self.ereignis(T("Unten war es %s und still. Du hast nichts gefunden.") % T("finster" if self.nacht() else "grünlich"))
            return 1
        if a == "klettern":
            if not obj:
                self.misslungen(a, T("Das, worauf du klettern wolltest, war weg."))
                return -1
            if obj["art"] == "werk" and obj.get("fertig", 1) < 1:
                self.misslungen(a, T("«%s» ist noch nicht fertig, es trägt dich nicht.") % obj["name"])
                return -1
            if obj["art"] == "werk":
                oben = self.werk_basis(obj) + obj["h"] - self.boden(obj["x"])
                name = "«%s»" % obj["name"]
            else:
                oben = self._baumhoehe(obj)
                name = T("den Baum")
            mut = w["eigenschaften"]["mut"]
            if not wz:      # ohne Seil oder Leiter kommt es nicht ganz hinauf
                oben *= .85
            halt = (.4 if self.merkmal("beine") == "6" or self.merkmal("schwanz") == "lang" else
                    .7 if self.merkmal("beine") == "4" else 1) * (1.5 if self.merkmal("groesse") == "gross" else 1)
            if wz:          # mit Seil oder Leiter rutscht es nicht ab
                pass
            elif sturm or (oben > 60 and r.random() < .12 * (1 - mut / 100.0) * halt):
                self.misslungen(a, T("Abgerutscht%s.") % (T(" im Sturm") if sturm else ""))
                self.sturz(r.uniform(.3, .8) * oben, T("Du bist von %s abgerutscht") % name)
                return -3
            w["hoehe"] = round(max(4, oben), 1)
            w["sitzt_auf"] = obj["id"]
            w.setdefault("anlage", {})["klettern"] = w["anlage"].get("klettern", 0) + .4
            w["energie"] = max(0, w["energie"] - 5)
            self.ereignis(T("Du bist auf %s geklettert. Von oben siehst du die ganze Insel.") % name)
            return 5
        if a == "ablegen":
            ding = akt.get("ding")
            if ding not in w["dinge"]:
                return 0
            self.weg(ding, T("hingelegt"))
            n = self._natur("strandgut", max(GEH_MIN, min(GEH_MAX, x + r.uniform(-6, 6))), 1.0, inhalt=ding, abgelegt=True, von_wid=w.get("wid"))
            self.ereignis(T("Du hast %s hingelegt.%s") % (ding, " (#%d)" % n["id"] if isinstance(n, dict) else ""))
            return 1
        return 0

    def _experiment_dinge(self, akt):
        """Dinge, die es trägt, zusammenbringen. Aus zweien wird eines, manchmal geht etwas kaputt."""
        w, r = self.w, self.rnd
        teile = akt["was"].split("+")
        bedarf = {t: teile.count(t) for t in teile}
        fehlt = [t for t, n in bedarf.items() if t not in w["dinge"] and w["inventar"].get(t, 0) < n]
        if fehlt:       # erst prüfen, dann nehmen: so geht nichts halb verloren
            self.misslungen("experimentieren", T("%s war nicht mehr da.") % N(fehlt[0]))
            return -1
        for t in teile:
            if t in w["dinge"]:
                self.weg(t, T("beim Experimentieren verbunden oder zerbrochen"))
            elif not self.nimm(t):
                self.misslungen("experimentieren", T("%s war nicht mehr da.") % N(t))
                return -1
        name = T(" und ").join(W(t) for t in teile)
        feuer = self.feuerstelle_nah()
        wurf = r.random()
        infos = [self.dingwesen(t) or {} for t in teile]
        farbig = [(t, i) for t, i in zip(teile, infos) if i.get("faerbt")]
        if farbig and len(teile) == 2 and len(farbig) == 1:     # Farbe macht das andere farbig, sonst nichts
            anderes = [t for t in teile if t != farbig[0][0]][0]
            neu = T("%s, angemalt") % dingkern(anderes) if not anderes.endswith(("angemalt", "painted")) else anderes
            alt = self.dingwesen(anderes) or ding_schaetzen(anderes)
            self.kenne_ding(neu, dict(alt, geschaetzt=False))
            self.d.setdefault("dingbild", {})[neu] = T("mit Farbe %s angemalt") % farbig[0][1]["faerbt"]
            self.trage(neu)
            self.ereignis(T("Du hast «%s» mit «%s» angemalt. Jetzt ist es farbig.") % (dingkern(anderes), dingkern(farbig[0][0])),
                          T("Farbe macht Dinge farbig."))
            self._versuch(T("%s: angemalt") % name)
            return 4
        brennbar = not all(i and not i.get("brennt") for i in infos)
        if feuer and wurf < .3 and brennbar:
            self.gib("kohle", 1)
            self.ereignis(T("%s sind im Feuer verbrannt. Übrig ist nur Kohle.") % name, T("Feuer frisst Dinge."))
            self.misslungen("experimentieren", T("%s sind im Feuer verbrannt.") % name)
            return -1
        if wurf < .25:
            for t in teile:
                if t in BAUSTOFFE or t in w["inventar"] or t in ("beere", "samen", "pilz"):
                    continue
                self.trage(T("Teile von «%s»") % dingkern(t) if not ist_teile(t) else t)
            self.ereignis(T("%s haben nicht zusammengepasst. Etwas ist dabei zerbrochen.") % name)
            self.misslungen("experimentieren", T("%s passten nicht zusammen.") % name)
            return 0
        neu = T("%s mit %s") % (dingkern(teile[0]), dingwort(teile[1])) if len(teile) > 1 else teile[0]
        if any(infos):      # das Verbundene hat, was seine Teile hatten
            ia, ib = (infos + [{}])[:2]
            self.kenne_ding(neu, {"eigen": sorted(set(ia.get("eigen", self.eigenschaften_von(teile[0]))) |
                                                    set(ib.get("eigen", []))),
                                  "satt": ia.get("satt", 0) + ib.get("satt", 0) if all(i.get("satt") for i in infos) else 0,
                                  "stoff": ia.get("stoff") or ib.get("stoff", ""),
                                  "brennt": any(i.get("brennt") for i in infos)})
        self.trage(neu)
        self.ereignis(T("Du hast %s verbunden. Jetzt hast du %s.") % (name, neu))
        self._versuch(T("%s: verbunden") % name)
        return 5

    def _werkzeug_waehlen(self, akt, e):
        """Ob das Wesen ein Ding als Werkzeug benutzt. Nur wenn es eines nennt, oder selten aus Zufall."""
        w, a = self.w, akt["art"]
        hilft = NUTZEN.get(a)
        if not hilft:
            return
        txt = " ".join(kurz(e.get(k), 200) for k in ("was", "text", "ziel")).lower()
        genannt = self._dinge_gemeint(e) + [s for s in w["inventar"] if w["inventar"].get(s) and werkzeugarten(s) and
                                              re.search(r"\b(mit|with) (de[mnr]|einem|einer|meine[mnr]?|my|the|a)?\s*(%s|%s)" % (s, W(s)), txt)]
        for name in genannt:
            if name == akt.get("ding"):
                continue
            if self.taugt(name, hilft):
                akt["werkzeug"] = {"name": name, "art": self.taugt(name, hilft), "zufall": False}
                return
        if genannt and a not in ("abreissen", "bauen", "experimentieren"):
            akt["unnuetz"] = genannt[0]
            return
        if a == "sammeln" and akt.get("was") not in ("holz", "faser"):
            hilft = {"tragen"}
        passend = [d for d in w["dinge"] + [s for s, n in w["inventar"].items() if n > 0]
                   if d != akt.get("ding") and self.taugt(d, hilft)]
        if passend and self.rnd.random() < .1:       # zufällig hatte es das Richtige dabei
            d = self.rnd.choice(passend)
            akt["werkzeug"] = {"name": d, "art": self.taugt(d, hilft), "zufall": True}

    def taugt(self, ding, hilft):
        """Welche der gesuchten Werkzeugarten ein Ding nach seinen Eigenschaften kann, sonst None."""
        arten = werkzeugarten(ding, self.dingbild(ding), self.d.get("dingeigen", {}).get(ding)) & set(hilft)
        return sorted(arten)[0] if arten else None

    def eigenschaften_von(self, ding):
        eigen = self.d.get("dingeigen", {}).get(ding)       # selbst gemacht: nur was das Material hergab
        return list(eigen) if eigen is not None else ding_eigenschaften(ding, self.dingbild(ding))

    def _versuch(self, text):
        v = [x for x in self.w["versuche"] if x != text]     # derselbe Versuch nur einmal, der neuste zuletzt
        self.w["versuche"] = (v + [text])[-14:]

    def _werkzeug_erfahrung(self, akt):
        w, a = self.w, akt["art"]
        mem = w.setdefault("werkzeuge", {})
        for k in list(mem)[:-40]:       # nur die letzten 40 Dinge
            del mem[k]
        if akt.get("unnuetz"):
            d = akt["unnuetz"]
            mem.setdefault(d, {})[a] = {"half": False, "tag": self.tag}
            self.ereignis(T("Du hast es mit %s versucht. Beim %s half das nicht.") % (
                _ohne_artikel(d), tun(a)))
            return
        wz = dict(akt["werkzeug"])
        wz["name"] = _ohne_artikel(wz["name"])
        if self._pech:          # es ging ohnehin schief, ob das Ding half, bleibt offen
            return
        if wz.get("half") is False:
            mem.setdefault(wz["name"], {})[a] = {"half": False, "tag": self.tag}
            return
        neu = a not in mem.get(wz["name"], {}) or not mem[wz["name"]][a]["half"]
        mem.setdefault(wz["name"], {})[a] = {"half": True, "tag": self.tag}
        if wz["zufall"]:
            self.ereignis(T("Zufällig hattest du %s in der Hand. Damit ging das %s viel besser.") % (wz["name"], tun(a)),
                          T("%s hilft beim %s.") % (wz["name"].capitalize(), tun(a)))
        else:
            self.ereignis(T("Mit %s ging das %s viel besser.") % (wz["name"], tun(a)),
                          T("%s hilft beim %s.") % (wz["name"].capitalize(), tun(a)))
        if neu:
            pass      # steht in wesen.werkzeuge, nicht noch einmal bei den Erkenntnissen
            self.schreibe(T("Ich habe gemerkt: Mit %s geht das %s besser.") % (wz["name"], tun(a)), "entdeckung")

    def _dinge_gemeint(self, e):
        """Alle Dinge aus dem Besitz, deren Name in der Entscheidung vorkommt (höchstens zwei)."""
        txt = " ".join(kurz(e.get(k), 200) for k in ("was", "ziel", "text")).lower()
        treffer, rest = [], list(self.w["dinge"])
        for ding in sorted(set(rest), key=lambda x: (ist_teile(x), -len(x))):
            kern = re.sub(r"^(ein|eine|einen|der|die|das|teile von|parts of|a|an|the|some)\s+", "", ding.lower()).strip("«» ")
            worte = [k for k in re.findall(r"\w{5,}", kern)]
            if len(kern) >= 3 and kern in txt:
                treffer.append(ding)
                txt = txt.replace(kern, " ", 1)
            elif worte and worte[-1] in txt:       # «Schneckenhaus» meint «ein versteinertes Schneckenhaus»
                treffer.append(ding)
                txt = txt.replace(worte[-1], " ", 1)
        return treffer[:2]

    def _ding_gemeint(self, e):
        """Welches Ding aus dem Besitz gemeint ist, wenn sein Name in der Entscheidung vorkommt."""
        t = self._dinge_gemeint(e)
        return t[0] if t else None

    def _eigen_name(self, name):
        k = re.sub(r"[^a-z]", "", name.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue"))[:24]
        k = k or "eigenes"
        return k + "x" if (k in AKTIONEN or k in SOZIAL or k == "spielen" or ID(k, sprache.HANDLUNGEN) != k) else k

    def pruefe_wirkung(self, roh):
        """Macht aus der Idee des LLM etwas, das die Welt ausführen kann. Alles wird begrenzt."""
        if not isinstance(roh, dict):
            return None
        name = kurz(roh.get("name"), 40).strip(" .«»\"'")
        if len(name) < 3:
            return None
        nat = roh.get("natur")
        nat = ID(kurz(nat.get("wirkung") if isinstance(nat, dict) else nat, 20).lower(), sprache.WIRKUNG)
        wk = {"name": name, "beschreibung": kurz(roh.get("beschreibung"), 160) or name,
              "dauer": max(3.0, min(30.0, zahl(roh.get("dauer"), 8))), "braucht": {},
              "ding": kurz(roh.get("ding"), 60), "spur": None,
              "natur": nat if nat in ("wachsen", "schrumpfen", "entfernen") else "",
              "gelaende": next((g for g in ("graben", "haeufeln") if g in kurz(roh.get("gelaende"), 30).lower() or
                                re.search(r"\b%s" % sprache.WIRKUNG[g], kurz(roh.get("gelaende"), 30).lower())), ""),
              "laune": max(-15, min(15, zahl(roh.get("laune"), 0))),
              "langeweile": max(-40, min(0, zahl(roh.get("langeweile"), -15))),
              "energie": max(-25, min(-1, zahl(roh.get("energie"), -3))),     # Kraft gibt nur Essen und Schlaf
              "gefahr": max(0.0, min(1.0, zahl(roh.get("gefahr"), 0))),
              "ergebnis": kurz(roh.get("ergebnis"), 200), "lehre": kurz(roh.get("lehre"), 160),
              "satt": max(0, min(100, zahl(roh.get("satt"), 0))),
              "eigenschaften": [x for x in (roh.get("eigenschaften") if isinstance(roh.get("eigenschaften"), list) else [])
                                if isinstance(x, str) and ID(x, sprache.EIGEN) in dict(DING_EIGEN)][:4],
              "mit": kurz(roh.get("mit"), 30), "aus": kurz(roh.get("aus"), 40)}
        wk["eigenschaften"] = [ID(x, sprache.EIGEN) for x in wk["eigenschaften"]]
        if wk["mit"].lower().strip(" .") in ("leer", "niemand", "keiner", "keine", "ich", "-", "none", "allein",
                                             "nobody", "no one", "alone", "me", "myself", "empty", "nothing"):
            wk["mit"] = ""
        if isinstance(roh.get("braucht"), dict):
            for stoff, n in list(roh["braucht"].items())[:3]:
                stoff = ID(kurz(stoff, 40).lower().strip(), sprache.STOFFE)
                if stoff:
                    wk["braucht"][stoff] = int(max(1, min(5, zahl(n, 1))))
        sp = roh.get("spur")
        if isinstance(sp, dict):
            form = ID(kurz(sp.get("form"), 20).lower(), sprache.SPUREN)
            if form in SPURFORMEN:
                wk["spur"] = {"form": form, "farbe": farbe(sp.get("farbe"), "#c9b48a"),
                              "name": kurz(sp.get("name"), 40) or name}
        return wk

    def _eigenes(self, akt, obj):
        """Führt eine eigene Erfindung aus. Die Welt entscheidet, was davon wirklich geschieht."""
        w, r, wk = self.w, self.rnd, akt["wirkung"]
        eig = w.get("eigene", {}).get(akt["art"])
        x = akt["x"]
        verbraucht = False
        klein = {x.lower(): x for x in w["dinge"]}
        fehlt = [s for s, n in wk["braucht"].items() if s.lower() not in klein and w["inventar"].get(s, 0) < n]
        if fehlt:
            self.ereignis(T("Mitten in «%s» fehlte dir %s.") % (wk["name"], W(fehlt[0])))
            self.misslungen(akt["art"], T("Mitten drin fehlte %s.") % W(fehlt[0]))
            return -2
        moeglich_eigen, essen = set(), 0       # was das Verbrauchte hergibt: Eigenschaften und Nahrung
        feuer = self.feuerstelle_nah()
        for stoff, n in wk["braucht"].items():
            if stoff.lower() in klein:
                moeglich_eigen |= set(self.eigenschaften_von(klein[stoff.lower()]))
            else:
                moeglich_eigen |= STOFF_EIGEN.get(stoff, set()) | (MIT_FEUER.get(stoff, set()) if feuer else set())
                essen += ESSBAR.get(stoff, 0) * n
        for stoff, n in wk["braucht"].items():
            if stoff.lower() in klein:
                self.weg(klein[stoff.lower()], T("für «%s» verbraucht") % wk["name"])
            elif not self.nimm(stoff, n):
                self.ereignis(T("Mitten in «%s» fehlte dir %s.") % (wk["name"], W(stoff)))
                self.misslungen(akt["art"], T("Mitten drin fehlte %s.") % W(stoff))
                return -2
            verbraucht = True
        ziel = obj if obj and obj in self.d["natur"] and obj["art"] in ("baum", "busch", "blume", "pilz",
                                                                         "schilf", "stein", "spur") else None
        if wk["natur"] and not ziel:
            nah = [n for n in self.d["natur"] if abs(n["x"] - x) < 120 and
                   n["art"] in ("baum", "busch", "blume", "pilz", "schilf", "stein", "spur")]
            ziel = min(nah, key=lambda n: abs(n["x"] - x)) if nah else None
        folgen = []
        if wk["natur"] and ziel:
            if wk["natur"] == "wachsen":
                if verbraucht and ziel["art"] != "stein" and ziel["art"] != "spur" and not self.trocken():
                    ziel["g"] = min(1.0, ziel["g"] + .1)
                else:
                    folgen.append(T("wachsen tut es nicht davon, dafür braucht eine Pflanze Erde oder Wasser und Zeit"))
                    wk = dict(wk, natur="")
            elif wk["natur"] == "schrumpfen":
                verbraucht = verbraucht or ziel["g"] > .15
                ziel["g"] = max(.05, ziel["g"] - .35)
            else:
                self.d["natur"].remove(ziel)
                if ziel["art"] in ("baum", "busch"):
                    self.gib("holz", 2)
                verbraucht = True
            if wk["natur"]:
                folgen.append(T({"wachsen": "%s ist ein wenig gewachsen", "schrumpfen": "%s ist kleiner geworden",
                                 "entfernen": "%s ist weg"}[wk["natur"]]) % N(ziel["art"]))
        if wk["gelaende"] == "haeufeln":        # aufhäufeln braucht etwas zum Aufhäufeln
            stoff = next((s for s in ("sand", "lehm", "erde", "stein") if w["inventar"].get(s, 0) >= 2), None)
            if stoff:
                self.nimm(stoff, 2)
            else:
                folgen.append(T("der Boden blieb, wie er war, zum Aufhäufeln fehlte Sand, Lehm oder Stein"))
                wk = dict(wk, gelaende="")
        if wk["gelaende"]:
            gel, mitte, vz = self.d["gelaende"], int(x), (-1 if wk["gelaende"] == "graben" else 1)
            for i in range(max(GEH_MIN - 3, mitte - 10), min(GEH_MAX + 3, mitte + 10)):
                gel[i] = int(max(BODEN_MIN, min(BODEN_MAX, round(gel[i] + vz * 4 * (.5 + .5 * math.cos((i - mitte) / 10.0 * math.pi))))))
            self.gel_version += 1
            if wk["gelaende"] == "graben":
                self.gib("sand" if mitte < 420 else "lehm", 2)
                folgen.append(T("du hast etwas %s ausgehoben") % N("sand" if mitte < 420 else "lehm"))
        if essen and not wk["ding"] and not wk["satt"]:
            wk = dict(wk, satt=100)    # Essbares verbraucht und nichts daraus gemacht: es wurde gegessen
        if wk["satt"]:       # zubereiten: satt macht nur, was essbar war, am Feuer gegart etwas mehr
            plus = min(wk["satt"], essen * (1.4 if feuer else 1.0))
            if plus > 0:
                w["satt"] = min(100, w["satt"] + plus)
                w["hunger_std"] = 0
                folgen.append(T("es hat dich satt gemacht") if plus >= 20 else T("es hat dich ein wenig gesättigt"))
            else:
                folgen.append(T("satt wurdest du nicht davon, es war nichts Essbares dabei"))
        if wk["ding"]:
            if verbraucht:      # aus nichts wird nichts
                # Ein gemachtes Ding hat nur Eigenschaften, die sein Material hergibt, egal wie es heisst
                gewollt = set(x.lower() for x in wk["eigenschaften"]) or set(ding_eigenschaften(wk["ding"], wk["beschreibung"]))
                eigen = sorted(gewollt & moeglich_eigen)
                fehlt_eigen = sorted(gewollt - moeglich_eigen)
                de = self.d.setdefault("dingeigen", {})
                de[wk["ding"]] = eigen
                for k in list(de)[:-200]:
                    del de[k]
                if fehlt_eigen:
                    folgen.append(T("%s wurde es nicht, das gab das Material nicht her") % T(" und ").join(W(e, sprache.EIGEN) for e in fehlt_eigen))
                if essen:      # aus Essbarem gemacht: man kann es später essen
                    dn = self.d.setdefault("dingnahrung", {})
                    dn[wk["ding"]] = int(min(100, essen * (1.4 if feuer else 1.0)))
                    for k in list(dn)[:-60]:
                        del dn[k]
                self.trage(wk["ding"])
                bild = w.setdefault("dingbild", {})
                bild[wk["ding"]] = kurz(wk["beschreibung"], 160)
                alle = self.d.setdefault("dingbild", {})      # das Ding behält es, auch wenn es weitergegeben wird
                alle[wk["ding"]] = bild[wk["ding"]]
                for k in list(alle)[:-200]:
                    del alle[k]
                for k in list(bild)[:-40]:      # nur für die letzten Erfindungen
                    del bild[k]
                folgen.append(T("du hast jetzt %s%s") % (wk["ding"], " (%s)" % ", ".join(W(e, sprache.EIGEN) for e in eigen) if eigen else ""))
            else:
                self.ereignis(T("Aus nichts wird nichts: «%s» blieb nur eine Idee.") % wk["ding"],
                              T("Um etwas Neues zu haben, muss man etwas dafür hergeben."))
                self.misslungen(akt["art"], T("«%s» entstand nicht. Aus nichts wird nichts.") % wk["ding"])
        if wk["spur"]:
            spuren = [n for n in self.d["natur"] if n["art"] == "spur"]
            if len(spuren) >= 30:
                self.d["natur"].remove(spuren[0])
            sp = wk["spur"]
            self._natur("spur", x + r.uniform(-6, 6), 1.0, inhalt=sp["name"], form=sp["form"], farbe=sp["farbe"])
        if wk["mit"]:
            folgen.append(self._gemeinsam(wk))
        w["langeweile"] = max(0, w["langeweile"] + wk["langeweile"])
        w["energie"] = max(0, min(100, w["energie"] + wk["energie"]))
        self.version += 1
        if wk["gefahr"] > 0 and r.random() < wk["gefahr"] * .3:
            w["laune"] = max(0, w["laune"] - 15)
            w["energie"] = max(0, w["energie"] - 20)
            self.ereignis(T("«%s» ging schief. Das tat weh.") % wk["name"], T("Gefährliches kann schiefgehen."))
            self.misslungen(akt["art"], T("Es ging schief und tat weh."))
            if wk["gefahr"] >= .6 and r.random() < wk["gefahr"] * .03:
                self.sterben("unglueck", wk["name"])
            return -4
        self.ereignis(T("Du hast «%s» gemacht.%s") % (wk["name"], T(" Was geschah: %s.") % ", ".join(folgen) if folgen else
                                                     T(" Sonst hat sich in der Welt nichts verändert.")))
        erst = eig is not None and eig["n"] == 0
        if eig is not None:
            eig["n"] += 1
        if erst:
            self.schreibe(T("Ich habe etwas Neues erfunden: «%s»%s. %s") % (
                wk["name"], T(" (aus «%s» abgewandelt)") % wk["aus"] if wk.get("aus") else "", wk["beschreibung"]), "entdeckung")
        return 3 + (4 if erst else 0) + wk["laune"] / 3.0

    # ---------- Tod und Nachfolge ----------

    def sterben(self, grund, worte=""):
        """Das Leben endet. Nichts wird gelöscht: Alles kommt ins Archiv, die Insel bleibt, ein Ei kommt."""
        w, d, r = self.w, self.d, self.rnd
        if w["zustand"] == "tot":
            return
        name = w["name"] or T("Ein Wesen ohne Namen")
        grundtext = T({"abschied": "aus eigenem Entschluss", "alter": "im Schlaf, alt und müde",
                       "blitz": "vom Blitz getroffen", "meer": "vom Meer geholt", "hunger": "verhungert",
                       "sturz": "aus grosser Höhe gestürzt"}.get(grund, grund)) if grund != "unglueck" else T("bei «%s»") % worte
        if grund == "abschied" and worte:
            self.schreibe(worte, "abschied")
        self.ereignis(T("%s ist gestorben, %s.") % (name, grundtext))
        self.schreibe(T("%s ist an Tag %d gestorben, %s.") % (name, self.tag, grundtext), "tod")
        w.update(zustand="tot", aktion=None, gestorben={"tag": self.tag, "grund": grund})
        pfad = self._archivieren()
        d.setdefault("vorfahren", []).append({"name": name, "von": w.get("geburtstag", 1), "bis": self.tag,
                                             "grund": grundtext, "archiv": pfad, "allein": not self.andere(w)})
        x = max(GEH_MIN + 40, min(GEH_MAX - 40, w["x"]))
        if self.tiefe(x) > -2:       # das Grab liegt an Land: die nächste trockene Stelle
            stellen = [s for s in range(int(GEH_MIN + 40), int(GEH_MAX - 40), 4) if self.tiefe(s) <= -2]
            x = float(min(stellen, key=lambda s: abs(s - x))) if stellen else float(
                max(range(int(GEH_MIN + 40), int(GEH_MAX - 40), 4), key=self.boden))
        self._natur("grab", x, 1.0, inhalt=T("Hier lebte %s, von Tag %d bis Tag %d.") % (
            w["name"] or T("ein Wesen ohne Namen"), w.get("geburtstag", 1), self.tag))
        self._natur("strandgut", max(GEH_MIN + 5, min(GEH_MAX - 5, x + 16)), 1.0,
                    inhalt=T("das Tagebuch von %s") % name, abgelegt=True, von_wid=w.get("wid"))
        self.schrift(T("das Tagebuch von %s") % name, " / ".join(
            T("Tag %d: %s") % (e["tag"], kurz(e["text"], 160)) for e in d["tagebuch"] if e["art"] != "tod")[-600:])
        self.trauern(w)
        if not self.andere(w):      # niemand mehr da: irgendwann kommt ein Ei
            d["ei_bei"] = d["minuten"] + 1440 * r.uniform(2, 4)
        self.version += 1
        self.speichern()

    def _archivieren(self):
        """Legt das ganze Leben in daten/archiv ab: die Welt als Datei und das Tagebuch zum Lesen."""
        w, d = self.w, self.d
        name = re.sub(r"[^A-Za-z0-9]", "", (w["name"] or "wesen").replace("ä", "ae").replace("ö", "oe")
                      .replace("ü", "ue")) or "wesen"
        rel = os.path.join("archiv", "%s-tag%d-%d" % (name, self.tag, int(jetzt())))
        ziel = os.path.join(self.ordner, rel)
        os.makedirs(ziel, exist_ok=True)
        with open(os.path.join(ziel, "welt.json"), "w", encoding="utf-8") as f:
            json.dump(self._zum_speichern(), f, ensure_ascii=False)
        with open(os.path.join(ziel, "tagebuch.txt"), "w", encoding="utf-8") as f:
            f.write(T("Tagebuch von %s\n\n") % (w["name"] or T("einem Wesen ohne Namen")))
            for e in d["tagebuch"]:
                f.write(T("Tag %d, %s: %s\n") % (e["tag"], e["uhr"], e["text"]))
            for e in w.get("rueckblicke", []):
                f.write(T("\nRückblick an Tag %d: %s\n") % (e["tag"], e["text"]))
        return rel

    def nachfolger(self):
        """Ein neues Ei schlüpft auf derselben Insel. Das neue Wesen hat eigene, zufällige Züge."""
        d, r = self.d, self.rnd
        zuege = {k: int(max(0, min(100, r.gauss(50, 25)))) for k in EIGENSCHAFTEN}
        alt = d["wesen"]
        d["wesen"] = self._neues_wesen("", zuege, "", None)
        # Leise Vererbung: Was sich im Leben des Vorgängers entwickelt hat, kommt manchmal wieder, ohne Wissen
        k = d["wesen"]["koerper"]
        erbe = [m for m in alt.get("entwickelt", []) if m in k and alt.get("koerper", {}).get(m)]
        if erbe and r.random() < .3:
            m = r.choice(erbe)
            k[m] = alt["koerper"][m] if m != "groesse" else "mittel"
        if r.random() < .3:       # und manchmal etwas ganz Neues
            m = r.choice([m for m, v in MERKMALE.items() if v])
            k[m] = r.choice(MERKMALE[m])
        d["wesen"]["geburtstag"] = self.tag
        d["wesen"]["wid"] = self._wid_neu()     # eine neue Kennung, nie die eines Verstorbenen
        self._felder_ergaenzen(d["wesen"])
        self.wesen_laden()
        grab = next((n for n in reversed(d["natur"]) if n["art"] == "grab"), None)
        if grab:
            d["wesen"]["x"] = float(max(GEH_MIN + 40, min(GEH_MAX - 40, grab["x"] + r.choice([-60, 60]))))
        d["geboren"] = jetzt()
        d["tagebuch"], d["post"], d["ereignisse"] = [], [], []
        for k in ("ei_bei", "letzter_traum"):
            d.pop(k, None)
        self.schreibe(T("Ich bin aufgewacht. Hier stehen Dinge, die ich nicht gebaut habe."), "geburt")
        self.version += 1
        self.speichern()

    def _experiment(self, was):
        w = self.w
        a, b = (was.split("+") + ["", ""])[:2]
        inv = w["inventar"]
        if inv.get(a, 0) < 1 or inv.get(b, 0) < (2 if a == b else 1):
            self.ereignis(T("Dir fehlt etwas dafür."))
            return -1
        self.nimm(a)
        self.nimm(b)
        paar = tuple(sorted((a, b)))
        feuer = self.feuerstelle()
        name = T("%s und %s") % (N(a), N(b))
        am_feuer = T(" am Feuer")
        if paar in REZEPTE:
            neu, heiss = REZEPTE[paar]
            if heiss and not feuer:
                self.ereignis(T("%s: Fast wäre etwas passiert. Vielleicht fehlt Hitze?") % name,
                              T("Manche Dinge brauchen Hitze."))
                self._versuch(T("%s: ohne Feuer nichts") % name)
                return 1
            self.gib(neu, 3)
            erst = neu not in w["rezepte"]
            w["rezepte"][neu] = "%s%s" % (name, am_feuer if heiss else "")
            self.ereignis(T("Aus %s ist %s geworden!") % (name, N(neu)),
                          T("%s entsteht aus %s%s.") % (N(neu).capitalize(), name, am_feuer if heiss else ""))
            if erst:
                self.schreibe(T("Entdeckt: Aus %s wird %s.") % (name, N(neu)), "entdeckung")
                self.lerne(T("%s entsteht aus %s%s.") % (N(neu).capitalize(), name, am_feuer if heiss else ""))
            return 9 if erst else 3
        self.ereignis(T("%s ergeben zusammen nichts als Matsch.") % name)
        self._versuch(T("%s: Matsch") % name)
        return 0

    def _fuehle(self, a, glueck):
        """Bauchgefühl: gleitender Mittelwert, wie gut sich eine Handlung anfühlt."""
        w = self.w
        wert = glueck + 3 * max(-.2, min(.2, w["vorlieben"].get(a, 0)))     # angeboren ist nur ein Hauch
        wert += sum((w["eigenschaften"][k] - 50) / 50.0 * f * 4 for k, f in PASSUNG.get(a, {}).items())
        wert -= 2 * (w["letzte"][-5:].count(a) - 1)
        g = w["bauchgefuehl"].setdefault(a, {"wert": 0.0, "n": 0})
        g["n"] += 1
        g["wert"] = round(g["wert"] + (wert - g["wert"]) * max(.12, 1.0 / g["n"]), 2)
        w["laune"] = max(0, min(100, w["laune"] + wert * .6))

    # ---------- Neigungen, Bedürfnisse, Wünsche: alles aus Erfahrung ----------

    def ort_name(self, x):
        orte = dict((k, v) for k, v in ORTE.items() if not k.startswith("meer "))
        orte.update(self.d.get("orte", {}))
        if self.tiefe(x) > 2:
            return "meer"
        return min(orte, key=lambda k: abs(orte[k] - x))

    def tageszeit(self):
        h = self.stunde
        return "nacht" if self.nacht() else "morgen" if h < 10 else "abend" if h >= 18 else "tag"

    def umstaende(self):
        w = self.w
        return ["ort:" + self.ort_name(w["x"]), "wetter:" + self.d["wetter"]["art"], "zeit:" + self.tageszeit()]

    def _praege(self, k, v, gewicht=1.0):
        """Eine Erfahrung färbt die Neigung zu k: gleitender Mittelwert, darum kann sich alles wieder ändern."""
        w = self.w
        n = w["neigungen"].setdefault(k, {"wert": 0.0, "n": 0, "s": 0, "seit": self.tag})
        n["n"] += 1
        n["zuletzt"] = self.tag
        n["wert"] = round(n["wert"] + (max(-6, min(6, v)) - n["wert"]) * max(.03, 1.0 / n["n"]) * gewicht, 3)
        alt = n["s"]
        if self.tag - n.get("gekippt", -99) < WECHSEL_TAGE:
            return self._gestillt(k, v, gewicht)
        if alt <= 0 and n["wert"] >= MAG_AB and n["n"] >= 6:
            n["s"] = 1
        elif alt >= 0 and n["wert"] <= NICHT_AB and n["n"] >= 6:
            n["s"] = -1
        elif (alt == 1 and n["wert"] < MAG_BIS) or (alt == -1 and n["wert"] > NICHT_BIS):
            n["s"] = 0
        if n["s"] != alt:
            n["gekippt"] = self.tag
            text = {(0, 1): "Du merkst, das magst du: %s.", (-1, 1): "Seltsam, inzwischen magst du es: %s.",
                    (0, -1): "Du merkst, das magst du nicht: %s.", (1, -1): "Gefällt dir nicht mehr: %s.",
                    (1, 0): "Nicht mehr so wichtig: %s.", (-1, 0): "Stört dich nicht mehr so: %s."}[(alt, n["s"])]
            text = T(text) % neigung_wort(k)
            self.ereignis(text)
            w["wandel"] = (w["wandel"] + [{"tag": self.tag, "text": text}])[-30:]
        self._gestillt(k, v, gewicht)

    def _gestillt(self, k, v, gewicht):
        w = self.w
        if v > 0 and k in w["beduerfnisse"]:
            b = w["beduerfnisse"][k]
            b["drang"] = max(0, b["drang"] - 45 * gewicht)
            b["zuletzt"] = self.tag

    def _erfahre(self, akt, a, glueck):
        """Nach jeder Handlung: Was war dabei, und wie hat es sich angefühlt?"""
        w = self.w
        if a in ("gehen",):
            return
        gs = w.get("glueck_schnitt", 1.0)     # gemessen an dem, was es sonst so erlebt
        w["glueck_schnitt"] = round(gs + (glueck - gs) * .05, 3)
        v = (glueck - gs) * .7 + (w["laune"] - w.get("laune_schnitt", 60)) / 10.0
        for k in self.umstaende():
            self._praege(k, v, .5)
        if akt.get("gegessen"):
            self._praege("essen:" + akt["gegessen"], v + (2 if glueck > 0 else 0))
        if a == "sammeln" and akt.get("menge"):    # mag es diesen Stoff? Wie ergiebig und wie es ihm dabei ging
            self._praege("stoff:" + akt["was"], (akt["menge"] - 2.5) * .8 + (w["laune"] - w.get("laune_schnitt", 60)) / 8.0)
        for d in {(akt.get("werkzeug") or {}).get("name"), akt.get("ding")} - {None, ""}:
            self._praege("ding:" + dingkern(d), v)
        if glueck > 0 and "tun:" + a in w["beduerfnisse"]:
            b = w["beduerfnisse"]["tun:" + a]
            b["drang"], b["zuletzt"] = max(0, b["drang"] - 50), self.tag

    def _neigung_tick(self, std):
        w = self.w
        if w.get("verblasst_tag", 0) < self.tag:
            w["verblasst_tag"] = self.tag
            self._neigungen_verblassen()
        if w["zustand"] != "wach":
            return
        # Einfach da sein: Die Stimmung färbt, wie es Ort, Wetter und Tageszeit erlebt
        w["_dasein"] = w.get("_dasein", 0) + std
        if w["_dasein"] >= 1:
            w["_dasein"] = 0
            m = w.setdefault("laune_schnitt", w["laune"])   # gemessen an der eigenen üblichen Laune
            w["laune_schnitt"] = round(m + (w["laune"] - m) * .04, 2)
            v = (w["laune"] - m) / 8.0
            for k in self.umstaende():
                self._praege(k, v, .25)
            if any(k in w["beduerfnisse"] for k in self.umstaende()):
                for k in self.umstaende():
                    if k in w["beduerfnisse"]:
                        w["beduerfnisse"][k]["drang"] = max(0, w["beduerfnisse"][k]["drang"] - 25)
                        w["beduerfnisse"][k]["zuletzt"] = self.tag
            self._beduerfnisse_pruefen()
        for b in w["beduerfnisse"].values():   # was es lange nicht hatte, fehlt ihm
            b["drang"] = min(100, b["drang"] + std * 100 / b.get("geduld", 20))

    def _neigungen_verblassen(self):
        """Was es lange nicht erlebt, wird ihm langsam gleichgültig, das Mögen wie das Nichtmögen."""
        w = self.w
        for k in list(w["neigungen"]):
            n = w["neigungen"][k]
            if self.tag - n.get("zuletzt", n.get("seit", self.tag)) < 3:
                continue
            n["wert"] = round(n["wert"] * .9, 3)
            if (n["s"] == 1 and n["wert"] < MAG_BIS) or (n["s"] == -1 and n["wert"] > NICHT_BIS):
                text = T("Nicht mehr so wichtig: %s." if n["s"] == 1 else "Stört dich nicht mehr so: %s.") % neigung_wort(k)
                n["s"], n["gekippt"] = 0, self.tag
                w["wandel"] = (w["wandel"] + [{"tag": self.tag, "text": text}])[-30:]
            if n["s"] == 0 and abs(n["wert"]) < .1 and self.tag - n.get("zuletzt", 0) > 10:
                del w["neigungen"][k]      # ganz vergessen

    def _beduerfnisse_pruefen(self):
        """Aus starkem, oft erlebtem Mögen wird ein Bedürfnis. Lässt das Mögen nach, vergeht es wieder."""
        w = self.w
        kandidaten = [(n["wert"], k) for k, n in w["neigungen"].items()
                      if k.split(":")[0] in BEDARF_ARTEN and n["s"] == 1 and n["wert"] >= BEDARF_AB and n["n"] >= BEDARF_N and self.tag - n["seit"] >= 3]
        kandidaten += [(g["wert"] / 2, "tun:" + a) for a, g in w["bauchgefuehl"].items()
                       if g["wert"] >= 4 and g["n"] >= 25]
        for wert, k in sorted(kandidaten, reverse=True):
            if k in w["beduerfnisse"] or len(w["beduerfnisse"]) >= BEDARF_MAX:
                continue
            if self.rnd.random() < .03:       # nicht sofort: Gewohnheit braucht Zeit
                w["beduerfnisse"][k] = {"seit": self.tag, "drang": 0.0, "zuletzt": self.tag,
                                        "geduld": round(self.rnd.uniform(14, 40))}
                text = T("Dir wird klar, dass du %s brauchst.") % neigung_wort(k)
                self.ereignis(text)
                self.schreibe(T("Ich glaube, ich brauche %s.") % neigung_wort(k), "entdeckung")
                w["wandel"] = (w["wandel"] + [{"tag": self.tag, "text": text}])[-30:]
        for k in list(w["beduerfnisse"]):
            if k.startswith("tun:"):
                g = w["bauchgefuehl"].get(k[4:], {"wert": 0})
                weg = g["wert"] < 1
            else:
                weg = w["neigungen"].get(k, {"s": 0})["s"] != 1 or k.split(":")[0] not in BEDARF_ARTEN
                if k.startswith("ding:") and not any(dingkern(x) == dingkern(k[5:]) or x.startswith(k[5:]) for x in w["dinge"]):
                    weg = True      # das Ding ist nicht mehr da: es vermisst es, aber es kann nicht mehr danach greifen
            if weg:
                del w["beduerfnisse"][k]
                text = T("Du brauchst %s nicht mehr so.") % neigung_wort(k)
                self.ereignis(text)
                w["wandel"] = (w["wandel"] + [{"tag": self.tag, "text": text}])[-30:]

    def wuensche_ordnen(self, neu="", erfuellt=(), aufgegeben=(), aus=None):
        """Wünsche reichen über Tage. Sie entstehen, werden erfüllt, aufgegeben oder verblassen."""
        w = self.w
        offen = lambda: [x for x in w["wuensche"] if x["stand"] == "offen"]
        def passt(x, liste):
            t = x["text"].lower()
            return any(kurz(l, 200).lower()[:40] in t or t[:40] in kurz(l, 200).lower() for l in liste if kurz(l))
        for x in offen():
            if passt(x, erfuellt):
                x.update(stand="erfuellt", ende=self.tag)
                self.schreibe(T("Ein Wunsch ist wahr geworden: ") + x["text"], "entdeckung")
                w["laune"] = min(100, w["laune"] + 15)
            elif passt(x, aufgegeben):
                x.update(stand="aufgegeben", ende=self.tag)
                self.schreibe(T("Ich lasse den Wunsch los: ") + x["text"], "notiz")
        neu = kurz(neu, 200)
        if neu and not any(x["text"].lower() == neu.lower() for x in offen()):
            while len(offen()) >= WUNSCH_MAX:
                offen()[0].update(stand="verblasst", ende=self.tag)
            w["wuensche"].append(dict({"text": neu, "seit": self.tag, "stand": "offen"}, **({"aus": aus} if aus else {})))
            self.schreibe(T("Ich wünsche mir: ") + neu, "entdeckung")
        alt = [x for x in w["wuensche"] if x["stand"] != "offen"]
        if len(alt) > 20:
            w["wuensche"] = [x for x in w["wuensche"] if x["stand"] == "offen" or x in alt[-20:]]

    def verwandle(self, merkmal, wert):
        w, r = self.w, self.rnd
        s = (kurz(merkmal) + " " + kurz(wert)).lower().replace("ö", "oe").replace("ü", "ue").replace("ä", "ae")
        if en():        # englische Wörter zurück auf die deutschen Kennungen
            for de_, en_ in sorted(list(sprache.MERKMALE.items()) + list(sprache.FORMEN.items()),
                                   key=lambda p: -len(p[1])):
                if de_ not in ("keine", "keiner", "keines", "nichts"):
                    s = re.sub(r"\b%s\b" % re.escape(en_), de_, s)
            s = s.replace("color", "farbe").replace("colour", "farbe")
        m = next((k for k in sorted(MERKMALE, key=len, reverse=True) if k in s), None) or r.choice(list(MERKMALE))
        k = w["koerper"]
        if MERKMALE[m] is None:
            neu = farbe(wert) or r.choice(list(FARBNAMEN.values()))
        else:
            rest = s.replace(m, " ", 1)
            neu = next((v for v in MERKMALE[m] if re.search(r"\b%s" % v, rest)), None)
            if neu is None or neu == k[m]:
                neu = r.choice([v for v in MERKMALE[m] if v != k[m]])
            if m == "groesse":   # wächst nur schrittweise
                i, j = MERKMALE[m].index(k[m]), MERKMALE[m].index(neu)
                neu = MERKMALE[m][i + (1 if j > i else -1)]
        # Übung: Zuerst gelingen nur Farbe und Muster, später Ohren, Schwanz, Augen, dann mehr
        noetig = {"farbe": 0, "bauchfarbe": 0, "muster": 0, "ohren": 1, "schwanz": 1, "augen": 1,
                  "kopfschmuck": 2, "beine": 2, "koerper": 3, "groesse": 3}.get(m, 1)
        w["verwandelt_tag"] = self.tag
        moeglich = {m2: s for an, sw, m2, schritte, *_ in ENTWICKLUNG for s in schritte
                    if w.get("anlage", {}).get(an, 0) >= sw * .4 and m2 == m}
        if m not in ("farbe", "bauchfarbe", "muster") and m not in moeglich:
            self.ereignis(T("Du hast versucht, %s zu verändern. Es kribbelte, aber dein Körper wollte nicht. Etwas fehlt ihm noch dafür.")
                          % self._merkmal_akk(m))
            self.misslungen("verwandeln", T("Dein Körper war dafür noch nicht bereit."))
            return False
        if m in moeglich and MERKMALE[m] is not None and m not in ("groesse",):
            neu = moeglich[m] if neu not in [s for _, _, m2, sch, *_ in ENTWICKLUNG if m2 == m for s in sch] else neu
        if self.stufe("verwandeln") < noetig:
            self.ereignis(T("Du hast versucht, %s zu verändern. Es kribbelte, aber es blieb, wie es war.") % self._merkmal_akk(m))
            self.misslungen("verwandeln", T("%s liess sich noch nicht verändern. Vielleicht braucht das Übung.")
                            % self._merkmal_titel(m))
            return False
        alt, k[m] = k[m], neu
        titel = self._merkmal_titel(m)
        wechsel = "" if MERKMALE[m] is None else T(" (vorher %s, jetzt %s)") % tuple(
            W(v, sprache.FORMEN) if en() else
            {"hoerner": "Hörner", "fuehler": "Fühler", "bluete": "Blüte", "gross": "gross"}.get(v, v) for v in (alt, neu))
        self.schreibe(T("Ich habe mich verändert: %s%s.") % (titel, wechsel), "verwandlung")
        self.ereignis(T("Du hast dich verändert: %s%s.") % (titel, wechsel))
        return True

    @staticmethod
    def _merkmal_titel(m):
        if en():
            return sprache.MERKMALE.get(m, m)
        return {"koerper": "Körper", "groesse": "Grösse", "bauchfarbe": "Bauchfarbe"}.get(m, m.capitalize())

    @staticmethod
    def _merkmal_akk(m):
        if en():
            return "your " + sprache.MERKMALE.get(m, m)
        return {"koerper": "deinen Körper", "groesse": "deine Grösse"}.get(m, m.capitalize())

    def vielleicht_entdecken(self, chance):
        """Manche Fähigkeiten kennt es nicht. Es stolpert zufällig darüber."""
        w = self.w
        if "verwandeln" in w.setdefault("faehigkeiten", []) or self.rnd.random() >= chance:
            return
        w["faehigkeiten"].append("verwandeln")
        k = w["koerper"]
        k["farbe"] = farbe(None, self.rnd.choice(list(FARBNAMEN.values())))
        self.ereignis(T("Etwas Seltsames: Deine Farbe hat sich von selbst verändert. Vielleicht kannst du dich verändern?"),
                      T("Mein Körper kann sich verändern."))
        self.schreibe(T("Meine Farbe hat sich plötzlich verändert. Ich glaube, ich kann mich verwandeln."), "entdeckung")
        self.version += 1


def vorlage(r, stoffe, g):
    """Einfache Bauformen für den Instinkt oder falls ein Entwurf unbrauchbar ist."""
    f1 = MATERIALFARBE[stoffe[0]]
    f2 = MATERIALFARBE[stoffe[1 % len(stoffe)]]
    f3 = MATERIALFARBE[stoffe[2 % len(stoffe)]]

    def t(form, x, y, b, h, f):
        return {"form": form, "x": x * g, "y": y * g, "b": b * g, "h": h * g, "farbe": f}
    return r.choice([
        [t("rechteck", .1, 0, .8, .5, f1), t("dreieck", 0, .5, 1, .45, f2), t("rechteck", .4, 0, .2, .32, "#3a2c26")],
        [t("rechteck", .3, i * .16, .4 - i * .03, .15, f1 if i % 2 else f2) for i in range(6)],
        [t("rechteck", 0, 0, .14, .6, f1), t("rechteck", .86, 0, .14, .6, f1), t("rechteck", -.06, .6, 1.12, .13, f2)],
        [t("kreis", 0, 0, .5, .4, f1), t("kreis", .1, .36, .34, .28, f2), t("kreis", .17, .6, .2, .18, f3)],
        [t("rechteck", .45, 0, .1, .7, f1), t("linie", .5, .7, .4, .28, f2), t("linie", .5, .7, -.4, .28, f2),
         t("linie", .5, .7, .3, -.35, f2), t("linie", .5, .7, -.3, -.35, f2), t("kreis", .42, .62, .16, .16, f3)],
        [t("rechteck", 0, .2, 1, .1, f1), t("rechteck", .08, 0, .1, .2, f2), t("rechteck", .82, 0, .1, .2, f2)],
        [t("bogen", 0, 0, 1, .7, f1), t("kreis", .42, .68, .16, .16, f2)],
    ])
