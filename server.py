#!/usr/bin/env python3
"""Insel: ein kleines Wesen lebt in seiner eigenen Welt.

Start:  python3 server.py
Dann im Browser http://localhost:8787 öffnen.
Braucht nur Python ab 3.9, keine weiteren Pakete.
"""
import copy
import difflib
import hashlib
import hmac
import json
import os
import re
import signal
import sys
import threading
import time
import traceback
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import gehirn
import geist
import sprache
from sprache import T, W, N
import welt as welt_mod
import pruefung
from welt import AKTIONEN, EIGENSCHAFTEN, Welt, kurz, zahl
from gesellschaft import SOZIAL

HIER = os.path.dirname(os.path.abspath(__file__))
ORDNER = os.environ.get("INSEL_DATEN", os.path.join(HIER, "daten"))
PORT = int(os.environ.get("INSEL_PORT", "8787"))
# Nur dieser Computer hat Zugriff, ausser INSEL_HOST wird bewusst geändert.
HOST = os.environ.get("INSEL_HOST", "127.0.0.1")
# Optionaler Zugangscode, damit nicht alle im WLAN mitreden können.
# Entweder über INSEL_CODE oder als Text in der Datei daten/zugangscode.txt.
CODE = os.environ.get("INSEL_CODE", "")
if not CODE and os.path.exists(os.path.join(ORDNER, "zugangscode.txt")):
    with open(os.path.join(ORDNER, "zugangscode.txt"), encoding="utf-8") as _f:
        CODE = _f.read().strip()
EINSTELLUNGEN = os.path.join(ORDNER, "einstellungen.json")
# Echtes Wetter: Open-Meteo, kostenlos, ohne Schlüssel. Es gehen nur diese Koordinaten hinaus.
# Ein anderer Ort: INSEL_WETTER="Name,Breite,Länge", z.B. INSEL_WETTER="Hamburg,53.55,9.99"
WETTER_ORT = {"name": "Winterthur", "breite": 47.50, "laenge": 8.72}
try:
    _n, _b, _l = os.environ["INSEL_WETTER"].split(",")
    WETTER_ORT = {"name": _n.strip(), "breite": float(_b), "laenge": float(_l)}
except (KeyError, ValueError):
    pass
WETTER_URL = ("https://api.open-meteo.com/v1/forecast?latitude=%.2f&longitude=%.2f"
              "&current=weather_code,cloud_cover,wind_speed_10m,wind_gusts_10m&timezone=auto")
STANDARD_URL = {"ollama": os.environ.get("OLLAMA_URL", "http://localhost:11434"),
                "openai": "http://localhost:1234/v1", "anthropic": "https://api.anthropic.com/v1",
                "mistral": "https://api.mistral.ai/v1",
                "instinkt": ""}


class Insel:
    def __init__(self):
        os.makedirs(ORDNER, exist_ok=True)
        self.sperre = threading.RLock()
        self.welt = Welt(ORDNER)
        self.welt.mitschrift = lambda tag, uhr, wer, text: pruefung.schreibe_mit(ORDNER, tag, uhr, wer, text)
        self.pruef_status = {"laeuft": False, "text": ""}
        self.conf = {"anbieter": "instinkt", "url": "", "modell": "", "schluessel": "",
                     "taglaenge": 7200, "denkpause": 60,
                     # Zweites, grösseres Gehirn, das nur ein paar Mal pro echtem Tag gefragt wird
                     "gross": {"anbieter": "instinkt", "url": "", "modell": "", "schluessel": ""},
                     "gross_pro_tag": 4,
                     # gemischt: lokal im Alltag, Cloud ein paar Mal am Tag; lokal: nie Cloud; cloud: alles Cloud
                     "modus": "gemischt",
                     # zufall: die Welt würfelt das Wetter; winterthur: so wie draussen in Winterthur
                     "wetter": "zufall",
                     # an: jeden Inseltag liest ein Modell den vergangenen Tag nach (nur für dich sichtbar)
                     "pruefung": "an",
                     # an: am Akku denken die Wesen sparsamer, bei fast leerem Akku nur nach Instinkt
                     "akkumodus": "an",
                     # Sprache der Insel: en oder de. Eine neue Insel beginnt englisch,
                     # eine bestehende ohne diese Einstellung bleibt deutsch.
                     "sprache": "en"}
        if os.path.exists(EINSTELLUNGEN):
            self.conf["sprache"] = "de"
            try:
                with open(EINSTELLUNGEN, encoding="utf-8") as f:
                    geladen = json.load(f)
                if not isinstance(geladen, dict):
                    raise ValueError("kein Objekt")
                g = geladen.get("gross")
                gross = dict(self.conf["gross"], **(g if isinstance(g, dict) else {}))   # fehlende Felder bleiben ergänzt
                self.conf.update(geladen)
                self.conf["gross"] = gross
            except (ValueError, OSError) as x:
                # Die Datei bleibt, wie sie ist (darin stehen die Schlüssel). Die Insel läuft mit den Grundeinstellungen.
                print("einstellungen.json ist nicht lesbar (%s). Es gelten die Grundeinstellungen." % x)
        sprache.setze(self.conf.get("sprache"))
        self.gehirn_status = {"ok": None, "text": "", "denkt": False}
        self.gross_status = {"ok": None, "text": ""}
        self.wetter_status = {"ok": None, "text": "", "zeit": 0}
        self.naechster_gedanke = time.time() + 6
        self.naechster = {}        # wann die Gefährten wieder denken
        self.pause_bis = 0      # nach LLM-Fehlern kurz Ruhe geben
        self.laeuft = True
        self.strom = {"quelle": "unbekannt", "prozent": None, "sparmodus": False, "zeit": 0}
        self.angeschaut = 0       # wann die Ansicht zuletzt nachgefragt hat
        self.zuletzt = {}         # wann jedes Wesen zuletzt nachgedacht hat (wid -> Zeit)
        self.wecker = threading.Event()     # weckt die Denkschleife, wenn etwas passiert
        if self.welt.d and self.conf["taglaenge"] == 86400:
            self.echtzeit()

    def echtzeit(self):
        """Weltuhr auf die Uhr dieses Computers vorstellen (nie zurück)."""
        t = time.localtime()
        soll = t.tm_hour * 60 + t.tm_min
        ist = self.welt.d["minuten"] % 1440
        vor = (soll - ist) % 1440
        if vor < 1380:      # eine kleine Rückstellung der Uhr (Zeitumstellung) springt nicht einen Tag vor
            self.welt.d["minuten"] += vor

    def speichere_conf(self):
        tmp = EINSTELLUNGEN + ".neu"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(self.conf, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, EINSTELLUNGEN)

    def alltag(self):
        """Das Gehirn für die laufenden Entscheidungen, je nach Modus."""
        g = self.conf["gross"]
        if self.conf.get("modus") == "cloud" and g["anbieter"] != "instinkt" and g["modell"]:
            return dict(g)
        # Am Akku das lokale Modell nicht 15 Minuten im Speicher halten: es lädt dann beim nächsten Gedanken neu
        return dict(self.conf, keep_alive="15m" if self.sparstufe() == 0 else "3m")

    def grosses_gehirn(self, wofuer, d):
        """Gibt die Zugangsdaten des grossen Gehirns zurück, wenn es wieder an der Reihe ist.

        Träume und Bauwerke wechseln sich ab, damit nicht eines alle Besuche verbraucht.
        Gezählt wird der Versuch, nicht der Erfolg: So bleiben die Kosten begrenzt.
        """
        g = self.conf["gross"]
        if g["anbieter"] == "instinkt" or not g["modell"] or self.conf.get("modus") == "lokal":
            return None
        abstand = 86400.0 / self.conf["gross_pro_tag"]
        seit = time.time() - d.get("gross_zeit", 0)
        if seit < abstand or (d.get("gross_art") == wofuer and seit < abstand * 1.5):
            return None
        d["gross_zeit"], d["gross_art"] = time.time(), wofuer
        self.welt.speichern()
        return dict(g)

    # ---------- Hintergrund ----------

    def hole_wetter(self):
        """Fragt das aktuelle Wetter in Winterthur ab und übersetzt es in Inselwetter."""
        url = WETTER_URL % (WETTER_ORT["breite"], WETTER_ORT["laenge"])
        with urllib.request.urlopen(url, timeout=20) as a:
            jetzt = json.load(a)["current"]
        code, boeen = int(jetzt.get("weather_code", 0)), float(jetzt.get("wind_gusts_10m") or 0)
        wind = float(jetzt.get("wind_speed_10m") or 0)
        if code >= 95 or boeen >= 65:
            art = "sturm"
        elif code in (45, 48):
            art = "nebel"
        elif 51 <= code <= 86:
            art = "regen"       # auch Schnee, den kennt die Insel noch nicht
        elif wind >= 28 or boeen >= 45:
            art = "wind"
        elif code >= 2 or float(jetzt.get("cloud_cover") or 0) > 60:
            art = "wolkig"
        else:
            art = "klar"
        return art

    def strom_schleife(self):
        """Schaut alle 2 Minuten, ob der Mac am Netz oder am Akku hängt (pmset, nur lesen)."""
        while self.laeuft:
            try:
                import subprocess
                t = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=5).stdout
                # den Energiesparmodus nur am Akku nachschauen, am Netz spielt er keine Rolle
                p = subprocess.run(["pmset", "-g"], capture_output=True, text=True, timeout=5).stdout \
                    if "Battery Power" in t else ""
                prozent = re.search(r"(\d+)%", t)
                self.strom = {"quelle": "akku" if "Battery Power" in t else "netz" if "AC Power" in t else "unbekannt",
                              "prozent": int(prozent.group(1)) if prozent else None,
                              "sparmodus": bool(re.search(r"lowpowermode\s+1", p)), "zeit": time.time()}
            except Exception:
                self.strom = dict(self.strom, quelle="unbekannt", zeit=time.time())
            time.sleep(120)

    def sparstufe(self):
        """0: am Netz (wie eingestellt), 1: am Akku (sparsamer), 2: Akku fast leer oder Energiesparmodus (nur Instinkt)."""
        s = self.strom
        if self.conf.get("akkumodus", "an") != "an" or s["quelle"] != "akku":
            return 0
        if s["sparmodus"] or (s["prozent"] is not None and s["prozent"] < 10):
            return 2
        return 1

    def wetter_schleife(self):
        """Holt im Winterthur-Modus alle 30 Minuten das echte Wetter. Ohne Internet würfelt die Insel selbst."""
        while self.laeuft:
            time.sleep(30)
            if self.conf.get("wetter") != "winterthur":
                self.welt.vorgabe = None
                self.wetter_status["zeit"] = 0
                continue
            st = self.wetter_status
            if time.time() - st["zeit"] < (1800 if st["ok"] else 300):
                continue
            try:
                art = self.hole_wetter()
                self.welt.vorgabe = art
                self.wetter_status = {"ok": True, "text": art, "zeit": time.time()}
            except Exception as x:
                self.welt.vorgabe = None
                self.wetter_status = {"ok": False, "text": str(x)[:200], "zeit": time.time()}

    def aufholen(self, sekunden):
        """Nach dem Zuklappen im 24-Stunden-Modus: die verpasste Zeit grob nachholen, dann die Uhr stellen."""
        welt = self.welt
        if not welt.d:
            return
        t = time.localtime()
        fehlt = (t.tm_hour * 60 + t.tm_min - welt.d["minuten"] % 1440) % 1440   # bis zur Uhr dieses Computers
        fehlt += 1440 * int(min(sekunden, 3 * 86400) // 86400)
        schritte = int(fehlt / 5)
        for _ in range(schritte):      # in Schritten von 5 Minuten
            welt.tick(300, 86400)
            for g in welt.lebende():
                with welt.als(g):
                    w = welt.w
                    if w["satt"] < 25 and (w["inventar"].get("beere") or w["inventar"].get("pilz")):
                        stoff = "beere" if w["inventar"].get("beere") else "pilz"
                        welt.nimm(stoff)
                        w["satt"] = min(100, w["satt"] + 28)
                        welt.ereignis(T("Du hast %s gegessen.") % N(stoff))
                    if welt.nacht() and w["zustand"] == "wach" and not w["aktion"]:
                        w["zustand"] = "schlaf"
                        welt.ereignis(T("Du bist eingeschlafen."))
                    if w["zustand"] == "schlaf" and welt.d["minuten"] - welt.d.get("letzter_traum", -99999) >= 720:
                        welt.d["letzter_traum"] = welt.d["minuten"]
                        self.verarbeite_traum(geist.instinkt_traum(welt), False, geist.rueckblick_faellig(welt))
        self.echtzeit()
        welt.version += 1
        welt.speichern()

    def zeit_schleife(self):
        alt, gespeichert = time.time(), time.time()
        gesp_v = None
        while self.laeuft:
            # Schaut niemand zu, reicht ein Schritt pro Sekunde (die Welt rechnet mit der echten Zeit)
            time.sleep(.2 if time.time() - self.angeschaut < 15 else 1.0)
            jetzt = time.time()
            # War der Computer im Ruhezustand, stand auch die Insel still.
            luecke = jetzt - alt
            dt, alt = max(0, min(2.0, luecke)), jetzt
            if luecke > 120 and self.conf["taglaenge"] == 86400:
                try:
                    with self.sperre:
                        self.aufholen(luecke)
                except Exception:
                    traceback.print_exc()
            try:
                with self.sperre:
                    self.welt.tick(dt, self.conf["taglaenge"])
                    # Speichern, wenn sich in der Welt etwas getan hat, sonst nur alle 10 Minuten (schont Platte und Strom)
                    v = (self.welt.version, self.welt.gel_version)
                    if (jetzt - gespeichert > 45 and v != gesp_v) or jetzt - gespeichert > 600:
                        self.welt.speichern()
                        gespeichert, gesp_v = jetzt, v
            except Exception:
                traceback.print_exc()

    def denk_schleife(self):
        while self.laeuft:
            self.wecker.wait(1.0)
            self.wecker.clear()
            try:
                self.denke()
                self.dinge_kennenlernen()
            except Exception:
                traceback.print_exc()
                g = getattr(self, "denker", None)
                with self.sperre:
                    if g is not None and self.welt.d and any(x is g for x in self.welt.alle_wesen()):
                        self.setze_zeit(g, time.time() + 20)
                    else:
                        self.naechster_gedanke = time.time() + 20

    def setze_zeit(self, g, t):
        if g is self.welt.alle_wesen()[0]:
            self.naechster_gedanke = t
        else:
            self.naechster[g["wid"]] = t

    def wer_denkt(self):
        """Welches Wesen jetzt an der Reihe ist: wer träumen muss, wer angesprochen wurde, wer am längsten wartet."""
        welt, d, jetzt = self.welt, self.welt.d, time.time()
        beste, beste_t = None, None
        for g in welt.lebende():
            if g["zustand"] == "schlaf":
                with welt.als(g):
                    faellig = d["minuten"] - d.get("letzter_traum", -720 + 7 * 60) >= 720
                if faellig:
                    return g
                continue
            if g["aktion"] or g["zustand"] != "wach":
                continue
            t = self.naechster_gedanke if g is d["wesen"] else self.naechster.get(g["wid"], 0)
            if g.get("angesprochen") is not None and d["minuten"] - g["angesprochen"] < 90:
                t = min(t, jetzt)       # wer angesprochen wird, antwortet bald
            zuletzt = self.zuletzt.get(g["wid"], 0)
            if g.get("reiz", 0) > zuletzt:      # etwas ist passiert: bald neu nachdenken, aber nicht dauernd
                t = min(t, zuletzt + 12)
            if jetzt >= t and (beste is None or t < beste_t):
                beste, beste_t = g, t
        return beste

    def denke(self):
        with self.sperre:
            welt, d = self.welt, self.welt.d
            if not d or time.time() - d["geboren"] < 12:
                return
            g = self.wer_denkt()
            if g is None:
                return
            wid = g["wid"]
            self.denker = g
            if g.get("kurzplan") and g["zustand"] == "wach" and self.plan_schritt(g):
                return
            self.zuletzt[wid] = time.time()
            g.pop("angesprochen", None)
            with welt.als(g):
                w = welt.w
                traum = w["zustand"] == "schlaf"
                if traum:       # ein Traum pro Nacht, frühestens nach 12 Weltstunden wieder
                    d["letzter_traum"] = d["minuten"]
                conf = self.alltag()
                welt.dialog_max = 4 if self.sparstufe() == 0 else 3      # Gespräche hin und her, am Akku kürzer
                mit_llm = conf["anbieter"] != "instinkt" and time.time() > self.pause_bis and self.sparstufe() < 2
                gross = self.grosses_gehirn("traum", d) if traum else None
                braucht = mit_llm or gross       # ohne Modell braucht es keinen langen Text
                sys_text, text = (geist.system(welt), geist.lage(welt)) if braucht else ("", "")
                moeglich = welt.moeglich()
                feste = geist.handlungen_text(welt)
                bekannt = set(moeglich) | set(AKTIONEN) | set(SOZIAL) | set(w.get("eigene", {}))
                grenzen, inventar, dinge = welt.grenzen(), dict(w["inventar"]), list(w["dinge"])
                bekannte_erf = [{"name": v["name"], "beschreibung": v["beschreibung"]} for v in w.get("eigene", {}).values()]
                nah_namen = ", ".join(welt.rufname(o) for o in welt.andere() if abs(o["x"] - w["x"]) < 90)
                teile = {o["id"]: copy.deepcopy(o["teile"]) for o in d["werke"]}
                seit = d["minuten"] - 1440
                um = lambda e: (e["tag"] - 1) * 1440 + int(e["uhr"][:2]) * 60 + int(e["uhr"][3:5])
                tagesverlauf = "\n".join("- %s %s" % (e["uhr"], e["text"]) for e in d["ereignisse"]
                                         if um(e) > seit)[-5000:]
                wissen = [e["text"] for e in w["erkenntnisse"]]
                gehoert = list(w["gehoert"])
                geburt = d["geboren"]
                rueckblick = geist.rueckblick_stoff(welt) if traum and geist.rueckblick_faellig(welt) else None
                verdichte = [dict(e) for e in geist.verdichtbar(welt)] if traum else []
                innen = geist.innen_text(welt) if traum else ""
                andere = welt.andere_kurz() if traum else ""

        e, fehler = None, None
        if gross:       # ein klarer Traum: gründlicher nachdenken, grosser Plan
            self.gehirn_status["denkt"] = True
            try:
                e = geist.traeume(text, sys_text, tagesverlauf, wissen, gross, True, rueckblick,
                                  [v["text"] for v in verdichte], innen, andere)
                self.gross_status = {"ok": True, "text": "", "zeit": time.time(), "wofuer": "Traum"}
            except Exception as x:
                self.gross_status = {"ok": False, "text": str(x)[:300], "zeit": time.time(), "wofuer": "Traum"}
            self.gehirn_status["denkt"] = False
        if mit_llm and e is None:
            self.gehirn_status["denkt"] = True
            try:
                if traum:
                    e = geist.traeume(text, sys_text, tagesverlauf, wissen, conf, rueckblick=rueckblick,
                                      verdichte=[v["text"] for v in verdichte], innen=innen, andere=andere)
                else:
                    e = geist.entscheide(text, sys_text, moeglich, conf, feste)
                    e.pop("grosswerk", None)
                    if e["aktion"] not in bekannt:      # Tippfehler wie «abreiissen» gelten als gemeint
                        nah = difflib.get_close_matches(e["aktion"], sorted(bekannt), 1, .85)
                        if nah:
                            e["aktion"] = nah[0]
                    if e["aktion"] not in bekannt:
                        raise gehirn.GehirnFehler(T("Unbekannte Handlung: «%s»") % e["aktion"][:30])
                    # Eine bekannte Handlung, die gerade nicht geht: Die Welt sagt ihm warum (warum_nicht)
                    geht = e["aktion"] in moeglich       # sonst sagt ihm die Welt gleich, warum nicht
                    if e["aktion"] == "erfinden" and geht:     # eine bekannte Erfindung abwandeln, auch eine gehörte
                        wort = (str(e.get("was") or "") + " " + str(e.get("text") or "")).lower()
                        vorlage = next((v for v in bekannte_erf if v["name"].lower() in wort), None)
                        e["wirkung"] = geist.erfinde(e, sys_text, inventar, dinge, conf, vorlage, nah_namen)
                    nr = "".join(c for c in str(e.get("ziel")) if c.isdigit())
                    if e["aktion"] == "umbauen" and not (nr and int(nr) in teile):
                        geht = False
                    if e["aktion"] in ("bauen", "umbauen") and geht:     # aufstellen: das Ding steht, wie es ist
                        nr = "".join(c for c in str(e.get("ziel")) if c.isdigit())
                        alt = json.dumps(teile.get(int(nr or 0)), ensure_ascii=False) if (
                            e["aktion"] == "umbauen" and nr and int(nr) in teile) else ""
                        with self.sperre:
                            g2 = self.welt.wesen_von(wid) if self.welt.d is d else None
                            noch = bool(g2 and g2["zustand"] == "wach" and not g2["aktion"])
                            gross = self.grosses_gehirn("bau", d) if e["aktion"] == "bauen" and noch else None
                        try:
                            if gross:
                                try:
                                    e["entwurf"] = geist.entwerfe(e, sys_text, {"teile": 36, "mass": 120},
                                                                  inventar, alt, gross)
                                    e["grosswerk"] = True
                                    self.gross_status = {"ok": True, "text": "", "zeit": time.time(), "wofuer": "Bauwerk"}
                                except Exception as x:
                                    self.gross_status = {"ok": False, "text": str(x)[:300], "zeit": time.time(),
                                                         "wofuer": "Bauwerk"}
                            if not e.get("grosswerk"):
                                e["entwurf"] = geist.entwerfe(e, sys_text, grenzen, inventar, alt, conf)
                        except gehirn.GehirnFehler:
                            e["entwurf"] = None   # dann baut es nach einer einfachen Vorlage
                self.gehirn_status.update(ok=True, text="", zeit=time.time())
            except Exception as x:      # Das Modell darf das Leben auf der Insel nie anhalten
                fehler = str(x)[:300]
                self.gehirn_status.update(ok=False, text=fehler)
                if not re.search(r"Handlung|action|JSON", fehler):
                    self.pause_bis = time.time() + 90
                e = None
            self.gehirn_status["denkt"] = False

        with self.sperre:
            if self.welt.d is not d or d["geboren"] != geburt:
                return      # inzwischen wurde eine neue Welt erschaffen
            g = welt.wesen_von(wid)
            if not g or g["zustand"] == "tot":
                return      # es ist inzwischen gestorben
            with welt.als(g):
                w = welt.w
                if traum:
                    self.verarbeite_traum(e or geist.instinkt_traum(welt), bool(e), bool(rueckblick), verdichte)
                    return
                if w["zustand"] == "schlaf" or w["aktion"]:
                    return
                vom_llm = e is not None
                ok = False
                if e:
                    w["gedanke"] = kurz(e.get("gedanke"), 300)
                    w["gefuehl"] = kurz(e.get("gefuehl"), 20)
                    w["vorhaben"] = kurz(e.get("vorhaben"), 200)
                    ok = welt.beginne(e)
                    if not ok:
                        welt.ereignis(T("Das ging so nicht (%s)%s") % (W(e["aktion"]), ": " + welt.grund if welt.grund else "."))
                    w.pop("kurzplan", None)
                    if ok and vom_llm and e.get("danach"):
                        w["kurzplan"] = e["danach"]
                        w["kurzplan_seit"] = time.time()
                        w["kurzplan_min"] = d["minuten"]
                if vom_llm:
                    self.mitschreiben(welt, T("Gehirn: %s %s | denkt: %s") % (W(e["aktion"]), e.get("ziel") or "", w["gedanke"]))
                elif fehler:
                    self.mitschreiben(welt, T("Gehirnfehler: ") + fehler)
                if not ok and vom_llm:
                    # Sein eigener Gedanke ging nicht: Es merkt sich warum und denkt bald selbst neu nach.
                    # Kein heimlicher Instinkt an seiner Stelle. Am Akku etwas später.
                    self.setze_zeit(g, time.time() + (15 if self.sparstufe() == 0 else 30))
                    return
                if not ok:      # ohne Gehirn (oder wenn es gerade ausfällt) lebt es nach Instinkt
                    for _ in range(8):
                        e = geist.instinkt(welt)
                        if welt.beginne(e):
                            w["gedanke"], w["gefuehl"], ok = e["gedanke"], e["gefuehl"], True
                            self.mitschreiben(welt, T("Instinkt: %s %s") % (W(e["aktion"]), e.get("ziel") or ""))
                            break
                if ok and (vom_llm or e["aktion"] == "zettel"):
                    # Gehörtes gilt als wahrgenommen, ob es darauf reagiert oder nicht.
                    w["gehoert"] = [g for g in w["gehoert"] if g not in gehoert]
                # Mehrere Wesen teilen sich ein Gehirn: jedes denkt etwas seltener, zusammen aber nicht n-mal so oft
                # (2 Wesen: je 1,4-mal die Pause, 5 Wesen: je 2,2-mal). Das spart Strom.
                teilen = len(welt.lebende()) ** .5
                grund = self.denkpause(1)
                ruhig = e and e["aktion"] in ("ruhen", "betrachten", "gehen", "sammeln") and not any(
                    abs(o["x"] - w["x"]) < 350 for o in welt.andere())
                denkpause = grund * teilen * (1.6 if ruhig else 1) if vom_llm else min(25, self.conf["denkpause"])
                if w.get("kurzplan"):
                    denkpause = 2       # der nächste Schritt seines Plans kommt gleich nach dieser Handlung
                self.setze_zeit(g, time.time() + (denkpause if ok else 12))

    def dinge_kennenlernen(self):
        """Neue Dinge in der Welt: erst nach Regeln geschätzt, hier genauer bestimmt (höchstens alle 20 s, eines)."""
        if time.time() < getattr(self, "_ding_zeit", 0):
            return
        self._ding_zeit = time.time() + 20
        with self.sperre:
            wl = self.welt
            if not wl.d:
                return
            for g in wl.lebende():      # ältere Dinge, die schon jemand trägt, lernt die Welt nach und nach kennen
                for x in g["dinge"]:
                    wl._neu_ding(x)
            offen = [k for k, v in wl.d.get("dingwesen", {}).items() if v.get("geschaetzt")] + wl.d.get("ding_offen", [])
            conf = self.alltag()
        if not offen or conf.get("anbieter") == "instinkt" or self.sparstufe() >= 2:
            return
        ding = offen[0]
        try:
            info = geist.einschaetzen(ding, conf)
        except Exception as e:
            print("Ding nicht bestimmt:", ding, e)
            info = None
        with self.sperre:
            wl = self.welt
            if ding in wl.d.get("ding_offen", []):
                wl.d["ding_offen"].remove(ding)
            if info is None:
                v = wl.dingwesen(ding)
                if v:
                    v["geschaetzt"] = False      # bleibt bei der Schätzung nach Regeln
            elif not info["echt"]:
                wl.ding_fremd(ding)
            else:
                wl.kenne_ding(ding, welt_mod.ding_vereinen(welt_mod.ding_schaetzen(ding), info))

    def denkpause(self, teilen=None):
        """Die eingestellte Pause zwischen zwei Gedanken, am Akku mindestens eine Minute."""
        p = self.conf["denkpause"] if self.sparstufe() == 0 else max(60, self.conf["denkpause"])
        return p * (len(self.welt.lebende()) ** .5 if teilen is None else teilen)

    def plan_schritt(self, g):
        """Führt den nächsten Schritt aus, den das Wesen selbst geplant hat. Ohne Gehirn, unter der Sperre.

        Kommt etwas dazwischen (angesprochen, ein Reiz, Hunger, Müdigkeit, Zeit verstrichen), verwirft es den Plan
        und denkt neu nach. Gibt True zurück, wenn ein Schritt begonnen wurde."""
        welt, d = self.welt, self.welt.d
        dazwischen = (g.get("angesprochen") is not None or g.get("gehoert") or g.get("reiz", 0) > g.get("kurzplan_seit", 0)
                      or d["minuten"] - g.get("kurzplan_min", 0) > 240
                      or (g["satt"] < 25 and g["kurzplan"][0].get("aktion") not in ("essen", "sammeln", "gehen"))
                      or (g["energie"] < 15 and g["kurzplan"][0].get("aktion") not in ("schlafen", "ruhen", "gehen")))
        if dazwischen:
            g.pop("kurzplan", None)
            return False
        with welt.als(g):
            schritt = g["kurzplan"].pop(0)
            if not g["kurzplan"]:
                g.pop("kurzplan", None)
            ok = welt.beginne(dict(schritt))
            if ok:
                self.mitschreiben(welt, "Plan: %s %s" % (W(schritt["aktion"]), schritt.get("ziel") or schritt.get("was") or ""))
            else:
                welt.ereignis(T("Das ging so nicht (%s)%s") % (W(schritt["aktion"]), ": " + welt.grund if welt.grund else "."))
                g.pop("kurzplan", None)
        self.setze_zeit(g, time.time() + (2 if ok and g.get("kurzplan") else 12 if not ok else self.denkpause()))
        return True

    def mitschreiben(self, welt, text):
        pruefung.schreibe_mit(ORDNER, welt.tag, welt.uhr(), welt.rufname(welt.w), text)

    # ---------- Tagesprüfung ----------

    def pruef_gehirn(self):
        """Wer prüft: das grosse Gehirn, wenn Cloud erlaubt ist, sonst das lokale, sonst niemand."""
        g = self.conf["gross"]
        if self.conf.get("modus") != "lokal" and g["anbieter"] != "instinkt" and g["modell"]:
            return dict(g)
        if self.conf["anbieter"] != "instinkt" and self.conf["modell"]:
            return dict(self.conf)
        return None

    def pruef_schleife(self):
        """Prüft jeden abgeschlossenen Inseltag einmal. Läuft im Hintergrund, die Wesen merken nichts."""
        geschaut = None
        while self.laeuft:
            time.sleep(60)
            try:
                with self.sperre:
                    welt = self.welt
                    if not welt.d or self.conf.get("pruefung", "an") != "an" or self.pruef_status["laeuft"]:
                        continue
                    tag = welt.tag - 1
                    if geschaut == (ORDNER, tag):      # dieser Tag ist schon geprüft: die Datei nicht jedes Mal lesen
                        continue
                    st = pruefung.stand(ORDNER)
                    if tag < 1 or st.get("bis", 0) >= tag:
                        geschaut = (ORDNER, tag)
                        continue
                    if not pruefung.mitschrift(ORDNER, tag):
                        st["bis"] = tag
                        pruefung.stand_setzen(ORDNER, st)
                        continue        # an diesem Tag lief die Insel nicht (oder noch ohne Mitschrift)
                    pruefung.aufraeumen(ORDNER, tag)
                    self.pruef_status = {"laeuft": True, "text": T("Tag %d wird geprüft") % tag}
                self.pruefe_tag(tag)
                with self.sperre:       # erst wenn die Prüfung durch ist, gilt der Tag als geprüft
                    st = pruefung.stand(ORDNER)
                    st["bis"] = max(st.get("bis", 0), tag)
                    pruefung.stand_setzen(ORDNER, st)
            except Exception:
                traceback.print_exc()

    def pruefe_tag(self, tag, bis_jetzt=False):
        self.pruef_status = {"laeuft": True, "text": T("Tag %d wird geprüft") % tag}
        try:
            hirn = self.pruef_gehirn()
            if hirn and hirn is not None and self.sparstufe() >= 1 and hirn.get("anbieter") == "ollama" and not bis_jetzt:
                hirn = None     # am Akku rechnet die lokale Prüfung nicht, die harten Befunde gibt es trotzdem
            b = pruefung.pruefe(ORDNER, self.welt, tag, hirn, self.sperre, bis_jetzt, sparen=not bis_jetzt)
            if bis_jetzt:
                self.pruef_status = {"laeuft": False, "text": "", "bericht": b}
            else:
                self.pruef_status = {"laeuft": False, "text": ""}
            return b
        except Exception as x:
            self.pruef_status = {"laeuft": False, "text": T("Prüfung fehlgeschlagen: %s") % str(x)[:200]}
            raise

    def verarbeite_traum(self, t, vom_llm, rueckblick=False, verdichte=()):
        welt, w = self.welt, self.welt.w
        # Gedächtnis: merken, was wichtig war (vom LLM benotet, sonst nach den Noten der Welt) ...
        merk = []
        if vom_llm and isinstance(t.get("merken"), list):
            for m in t["merken"][:5]:
                if isinstance(m, dict) and kurz(m.get("text")):
                    merk.append((m["text"], zahl(m.get("note"), 4)))
        geist.merken(welt, merk or geist.merken_instinkt(welt))
        # ... Ähnliches verdichten und Verblasstes vergessen
        if vom_llm and verdichte and kurz(t.get("verdichtet")):
            texte = {v["text"] for v in verdichte}
            geist.verdichten(welt, [e for e in w.get("erinnerungen", []) if e["text"] in texte], t["verdichtet"])
        geist.vergessen(welt)
        heute = [e for e in welt.d["ereignisse"] if e["tag"] >= welt.tag - 1]
        werke = [o["id"] for o in welt.d["werke"] if o["tag"] >= welt.tag - 1 and o["fertig"] >= 1]
        traum = kurz(t.get("traum"), 200) if vom_llm else ""
        # Was über dem schlafenden Wesen zu sehen ist, bis es aufwacht
        w["traum"] = {"bilder": geist.traumbilder(t.get("traumbilder") if vom_llm else None,
                                                  [e["text"] for e in heute], werke),
                      "text": traum, "minuten": welt.d["minuten"]}
        if kurz(t.get("tagebuch")):
            welt.schreibe(t["tagebuch"], "tag")
        if traum:
            welt.schreibe(traum, "traum")
        if rueckblick:
            text = kurz(t.get("rueckblick"), 700) if vom_llm else ""
            text = text or geist.instinkt_rueckblick(welt)
            w["rueckblicke"] = (w.get("rueckblicke", []) + [{"tag": welt.tag, "text": text,
                                                             "stand": geist.stand(welt)}])[-24:]
            welt.schreibe(text, "rueckblick")
            w["wichtig_summe"] = 0
        liste = lambda k: [x for x in t[k] if isinstance(x, str)] if isinstance(t.get(k), list) else []
        welt.wuensche_ordnen(kurz(t.get("wunsch"), 200), liste("wunsch_erfuellt"), liste("wunsch_aufgegeben"),
                             t.get("wunsch_aus"))
        if vom_llm and isinstance(t.get("ueber_andere"), dict):     # was es nachts über die anderen denkt
            for name, eindruck in list(t["ueber_andere"].items())[:6]:
                r = next((r for r in w.get("beziehungen", {}).values()
                          if r["name"].lower() == kurz(name, 30).lower()), None)
                if r and kurz(eindruck):
                    r["eindruck"] = kurz(eindruck, 240)
        if vom_llm:
            listen = {k: t.get(k) if isinstance(t.get(k), list) else [] for k in ("falsch", "erkenntnisse")}
            falsch = {kurz(f, 200).lower() for f in listen["falsch"]}
            welt.w["erkenntnisse"] = [e for e in welt.w["erkenntnisse"] if e["text"].lower() not in falsch]
            for e in listen["erkenntnisse"][:3]:
                if isinstance(e, str):
                    welt.lerne(e)
            welt.w["vorhaben"] = kurz(t.get("vorhaben"), 200)
            if kurz(t.get("plan")):
                welt.w["plan"] = kurz(t["plan"], 600)
                welt.schreibe(T("Im Traum war alles klar: ") + welt.w["plan"], "entdeckung")
        welt.speichern()

    # ---------- Anfragen aus dem Browser ----------

    def zustand(self, v, gv):
        welt, d = self.welt, self.welt.d
        a = self.alltag()
        g = dict(self.gehirn_status, anbieter=a["anbieter"], modell=a["modell"], modus=self.conf.get("modus", "gemischt"),
                 spar=self.sparstufe(), vor=round(time.time() - self.gehirn_status["zeit"]) if self.gehirn_status.get("zeit") else None)
        if not d:
            return {"geboren": False, "gehirn": g, "eigenschaften": EIGENSCHAFTEN}
        w = d["wesen"]
        out = {"geboren": True, "alter": time.time() - d["geboren"], "tag": welt.tag, "stunde": welt.stunde,
               "taglaenge": self.conf["taglaenge"], "flut": welt.flut(), "flut_text": welt.flut_text(),
               "wetter": d["wetter"], "gehirn": g, "v": welt.version, "gv": welt.gel_version,
               "ungelesen": sum(1 for p in d["post"] if p["von"] == "wesen" and not p["gelesen"]),
               "wesen": {k: w[k] for k in ("name", "x", "blick", "zustand", "energie", "satt", "laune",
                                             "langeweile", "gedanke", "gefuehl", "vorhaben", "koerper", "aktion")}}
        out["wesen"].update(self.wesen_bild(w))
        out["andere"] = [dict({k: g[k] for k in ("name", "x", "blick", "zustand", "energie", "satt", "laune",
                                                 "langeweile", "gedanke", "gefuehl", "vorhaben", "koerper", "aktion")},
                              **self.wesen_bild(g)) for g in welt.lebende() if g is not w]
        b, m = d.get("besonders", {}), d["minuten"]
        sf = b.get("springflut")
        out["besonders"] = {"regenbogen": welt.aktiv("regenbogen"), "nordlicht": welt.aktiv("nordlicht"),
                            "sternschnuppen": welt.aktiv("sternschnuppen"), "trocken": welt.trocken(),
                            "springflut": bool(sf and sf["von"] <= m <= sf["bis"]),
                            "blitz": b["blitz"] if b.get("blitz") and m - b["blitz"]["minuten"] < 30 else None}
        if v != welt.version:
            out["natur"] = [dict({k: n[k] for k in ("id", "art", "x", "g", "v", "vorrat")}, verkohlt=n.get("verkohlt", False),
                                 **({k: n.get(k) for k in ("form", "farbe", "inhalt")} if n["art"] in ("spur", "grab") else {}))
                            for n in d["natur"]]
            out["werke"] = [dict(o, basis=welt.werk_basis(o)) for o in d["werke"]]
        if gv != welt.gel_version:
            out["gelaende"] = d["gelaende"]
        out["stau"] = welt.stau_flaechen()
        return out

    def wesen_bild(self, g):
        """Was die Ansicht von einem Wesen braucht, über die Grundwerte hinaus."""
        d = self.welt.d
        out = {"wid": g.get("wid"), "hoehe": g.get("hoehe", 0), "leuchtet": g["leuchtet_bis"] > d["minuten"],
               "gerufen": any(x["art"] == "ruf" for x in g.get("gehoert", []))}
        sagt = g.get("sagt")
        if sagt and sagt["bis"] > d["minuten"]:
            out["sagt"] = sagt["text"]
        tr = g.get("traum")
        if g["zustand"] == "schlaf" and tr and d["minuten"] - tr["minuten"] < 720:
            out["traum"] = {"bilder": tr["bilder"], "text": tr["text"]}
        return out

    def buch(self, wid=None):
        welt = self.welt
        if not welt.d:
            return {}
        g = welt.wesen_von(wid) if wid else None
        g = g or welt.alle_wesen()[0]
        with welt.als(g):
            out = self._buch()
            w = welt.w
            out["name"] = welt.rufname(w)
            out["wid"] = w.get("wid")
            out["einsamkeit"] = round(w.get("einsamkeit", 0))
            out["trauer"] = w.get("trauer")
            out["beziehungen"] = [{"name": r["name"], "zuneigung": round(r["zuneigung"]), "vertrauen": round(r["vertrauen"]),
                                   "aerger": round(r["aerger"]), "vermissen": round(r.get("vermissen", 0)),
                                   "gefuehl": welt.gefuehl_wort(r), "eindruck": r.get("eindruck", ""),
                                   "erlebt": r.get("erlebt", [])[::-1][:6], "gespraech": r.get("gespraech", [])[-6:],
                                   "tot": r.get("tot")} for r in w.get("beziehungen", {}).values()]
        out["wesen_liste"] = [{"wid": x.get("wid"), "name": welt.rufname(x)} for x in welt.lebende()]
        out["pruefberichte"] = pruefung.berichte(ORDNER)
        st = dict(self.pruef_status)
        out["pruef_status"] = st
        out["pruefung"] = self.conf.get("pruefung", "an")
        return out

    def _buch(self):
        d = self.welt.d
        w = d["wesen"]
        return {"tagebuch": d["tagebuch"][-150:], "post": d["post"][-80:], "erkenntnisse": w["erkenntnisse"],
                "koennen": {k: self.welt.stufe(k) for k in w["koennen"]}, "rezepte": w["rezepte"],
                "bauchgefuehl": w["bauchgefuehl"], "eigenschaften": w["eigenschaften"],
                "inventar": w["inventar"], "dinge": w["dinge"], "plan": w.get("plan", ""), "orte": d["orte"],
                "rueckblicke": [{"tag": r["tag"], "text": r["text"]} for r in w.get("rueckblicke", [])],
                "erinnerungen": [{"tag": e["tag"], "text": e["text"], "wichtig": round(e["wichtig"]), "mal": e.get("mal", 1),
                                  "kraft": round(geist.kraft(e, self.welt.tag), 1)} for e in w.get("erinnerungen", [])],
                "vergessen": w.get("vergessen", 0), "vorfahren": d.get("vorfahren", []),
                "fehlschlaege": w.get("fehlschlaege", [])[::-1],
                "neigungen": [{"text": geist.neigung_wort(k), "art": k.split(":")[0], "wert": v["wert"], "s": v["s"]}
                              for k, v in w.get("neigungen", {}).items() if v["s"]],
                "beduerfnisse": [{"text": geist.neigung_wort(k), "drang": round(v["drang"]), "seit": v["seit"]}
                                 for k, v in w.get("beduerfnisse", {}).items()],
                "wuensche": w.get("wuensche", [])[::-1], "wandel": w.get("wandel", [])[::-1][:12],
                "werkzeuge": [{"ding": dg, "aktion": a, "half": v["half"], "tag": v["tag"]}
                              for dg, ak in w.get("werkzeuge", {}).items() for a, v in ak.items()],
                "eigene": [{"name": v["name"], "beschreibung": v["beschreibung"], "n": v["n"]}
                           for v in w.get("eigene", {}).values()]}

    def oeffentliche_conf(self):
        c = {k: v for k, v in self.conf.items() if k not in ("schluessel", "gross")}
        g = self.conf["gross"]
        c["gross"] = dict({k: v for k, v in g.items() if k != "schluessel"},
                          hat_schluessel=bool(g["schluessel"]), status=self.gross_status)
        return dict(c, hat_schluessel=bool(self.conf["schluessel"]), standard_url=STANDARD_URL, strom=self.strom,
                    sparstufe=self.sparstufe(),
                    wetter_status=self.wetter_status, wetter_ort=WETTER_ORT["name"],
                    woerter=sprache.alle_woerter() if sprache.en() else {})

    def neues_gehirn(self, alt, b):
        """Prüft Zugangsdaten. Der Schlüssel gehört zur Adresse: neue Adresse, Schlüssel weg."""
        c = dict(alt)
        if b.get("anbieter") in STANDARD_URL:
            c["anbieter"] = b["anbieter"]
        if "url" in b:
            c["url"] = kurz(b["url"], 300).rstrip("/") or STANDARD_URL[c["anbieter"]]
        if (c["url"], c["anbieter"]) != (alt["url"], alt["anbieter"]):
            c["schluessel"] = ""
        if b.get("schluessel"):
            c["schluessel"] = str(b["schluessel"]).strip()[:400]
        if "modell" in b:
            c["modell"] = kurz(b["modell"], 120)
        return c

    def neue_conf(self, b):
        c = self.neues_gehirn(self.conf, b)
        if isinstance(b.get("gross"), dict):
            c["gross"] = self.neues_gehirn(self.conf["gross"], b["gross"])
        if b.get("gross_pro_tag"):
            c["gross_pro_tag"] = int(max(1, min(48, zahl(b["gross_pro_tag"], 4))))
        if b.get("taglaenge"):
            c["taglaenge"] = int(max(600, min(86400, zahl(b["taglaenge"], 7200))))
        if b.get("modus") in ("gemischt", "lokal", "cloud"):
            c["modus"] = b["modus"]
        if b.get("wetter") in ("zufall", "winterthur"):
            c["wetter"] = b["wetter"]
        if b.get("pruefung") in ("an", "aus"):
            c["pruefung"] = b["pruefung"]
        if b.get("akkumodus") in ("an", "aus"):
            c["akkumodus"] = b["akkumodus"]
        if b.get("denkpause"):
            c["denkpause"] = int(max(10, min(3600, zahl(b["denkpause"], 60))))
        if b.get("sprache") in ("de", "en"):
            c["sprache"] = b["sprache"]
        return c

    def post(self, pfad, b):
        welt = self.welt
        if pfad == "/api/pruefen":       # den bisherigen Tag jetzt prüfen (nur zum Anschauen, wird nicht gespeichert)
            with self.sperre:        # wie die tägliche Prüfung: nie zwei auf einmal
                if self.pruef_status["laeuft"]:
                    return {"fehler": T("Es läuft schon eine Prüfung")}
                if not welt.d:
                    return {"fehler": T("Noch keine Insel")}
                self.pruef_status = {"laeuft": True, "text": T("Tag %d wird geprüft") % welt.tag}
            threading.Thread(target=self.pruefe_tag, args=(welt.tag, True), daemon=True).start()
            return {"hinweis": T("Die Prüfung läuft. Das kann eine Minute dauern.")}
        if pfad == "/api/modelle":
            c = self.neue_conf(b)
            return {"modelle": gehirn.modelle(c["gross"] if b.get("rolle") == "gross" else c)}
        if pfad == "/api/test":
            # Ein kurzer Testaufruf, zählt nicht zu den Besuchen. Schlüssel aus dem Feld oder der gespeicherte.
            c = self.neue_conf(b)
            g = c["gross"] if b.get("rolle") == "gross" else c
            t = time.time()
            with self.sperre:
                sys_text = geist.system(self.welt) if self.welt.d else T("Antworte nur mit JSON.")
            r = gehirn.frage(g, sys_text,
                             T('Ein Test: Wie klingt das Meer gerade? Ein kurzer Satz. JSON: {"satz": "..."}'), 500)
            satz = kurz(r.get("satz"), 200) or kurz(json.dumps(r, ensure_ascii=False), 200)
            return {"ok": True, "satz": satz, "sekunden": round(time.time() - t, 1)}
        if pfad == "/api/einstellungen":
            c = self.neue_conf(b)
            with self.sperre:
                echt = c["taglaenge"] == 86400 and self.conf["taglaenge"] != 86400
                self.conf = c
                sprache.setze(c.get("sprache"))
                if echt and welt.d:
                    self.echtzeit()
                self.pause_bis = 0
                self.gehirn_status.update(ok=None, text="")
                self.speichere_conf()
            return self.oeffentliche_conf()
        with self.sperre:
            if pfad == "/api/geburt":
                if welt.d and b.get("bestaetigung") != "neu anfangen":
                    return {"fehler": T("Es lebt schon jemand hier.")}
                if welt.d:      # die alte Welt wird aufgehoben, nicht gelöscht
                    welt.speichern()
                    os.replace(welt.datei, os.path.join(ORDNER, "welt-alt-%d.json" % time.time()))
                welt.geburt(b.get("name"), b.get("eigenschaften"), b.get("beschreibung"), b.get("farbe"))
                if self.conf["taglaenge"] == 86400:
                    self.echtzeit()
                self.naechster_gedanke = time.time() + 14
                return {"ok": True}
            if not welt.d:
                return {"fehler": T("Hier lebt noch niemand.")}
            text, w = kurz(b.get("text"), 400), welt.w
            if pfad == "/api/gefaehrte":        # ein weiteres Wesen kommt auf die Insel
                if len(welt.lebende()) >= 5:
                    return {"fehler": T("Auf der Insel leben schon fünf Wesen. Mehr hat sie nicht Platz.")}
                zuege = {k: int(max(0, min(100, zahl((b.get("eigenschaften") or {}).get(k), 50)))) for k in EIGENSCHAFTEN}
                g = welt.gefaehrte_dazu(b.get("name"), zuege, b.get("beschreibung"), b.get("farbe"))
                self.naechster[g["wid"]] = time.time() + 14
                return {"ok": True, "wid": g["wid"]}
            if pfad == "/api/gelesen":
                for p in welt.d["post"]:
                    p["gelesen"] = True
                return {"ok": True}
            if not text:
                return {"fehler": T("Da steht nichts.")}
            if pfad == "/api/zettel" or pfad == "/api/geschenk":
                art = "zettel" if pfad.endswith("zettel") else "kiste"
                if sum(1 for n in welt.d["natur"] if n["art"] == art) >= 6:
                    return {"fehler": T("Es liegen schon genug ungeöffnete Dinge herum.")}
                x = max(290, min(1060, zahl(b.get("x"), w["x"] + 60)))
                n = welt._natur(art, x, inhalt=text)
                if art == "kiste":
                    welt._neu_ding(text, geschenk=True)     # die Welt weiss, was es ist, das Wesen noch nicht
                welt._alle = True       # alle sehen es fallen
                try:
                    welt.ereignis(T("Etwas ist vom Himmel gefallen."))
                finally:
                    welt._alle = False
                if art == "zettel":
                    welt.d["post"].append({"von": "mensch", "text": text, "tag": welt.tag,
                                           "uhr": welt.uhr(), "gelesen": True, "zettel": n["id"]})
                return {"ok": True}
            if pfad == "/api/ruf":       # alle, die wach sind, hören die Stimme
                wach = [g for g in welt.lebende() if g["zustand"] == "wach"]
                if not welt.lebende():
                    return {"ok": True, "hinweis": T("Niemand ist da, der dich hört.")}
                if not wach:
                    return {"ok": True, "hinweis": T("Alle schlafen und hören dich nicht.")}
                for g in wach:
                    g["gehoert"] = (g["gehoert"] + [{"art": "ruf", "text": text[:160]}])[-4:]
                    welt.erzaehle(g, T("Eine Stimme aus dem Himmel ruft: «%s»") % text[:160])
                    self.setze_zeit(g, min(time.time() + 2, self.naechster_gedanke if g is welt.alle_wesen()[0]
                                           else self.naechster.get(g["wid"], 0) or time.time() + 2))
                return {"ok": True}
        return None


INSEL = None
TYPEN = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".png": "image/png",
         ".webmanifest": "application/manifest+json"}
DATEIEN = {"/": "index.html", "/welt.js": "welt.js", "/bedienung.js": "bedienung.js", "/stil.css": "stil.css",
           "/icon.png": "icon.png", "/app.webmanifest": "app.webmanifest", "/sprache.js": "sprache.js"}
ANMELDUNG = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Insel</title><body style="font:17px system-ui;background:#14262d;color:#e8eee9;display:grid;place-items:center;height:90vh">
<form method=post action=/anmelden><label>Zugangscode<br><input name=code type=password autofocus
style="font-size:17px;padding:10px;margin:8px 0"></label> <button style="font-size:17px;padding:10px">Öffnen</button></form>"""


def marke():
    return hashlib.sha256(("insel:" + CODE).encode()).hexdigest()


class Anfrage(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def log_message(self, *a):
        pass

    def sende(self, code, typ, daten, kopf=()):
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(daten)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        for k, v in kopf:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(daten)

    def js(self, obj, code=200):
        self.sende(code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode())

    def fremder_host(self):
        """Schutz vor DNS-Rebinding: Läuft die Insel nur lokal, antwortet sie nur auf lokale Namen."""
        if HOST not in ("127.0.0.1", "localhost", "::1"):
            return False
        h = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        return h not in ("127.0.0.1", "localhost", "::1", "")

    def erlaubt(self):
        if not CODE:
            return True
        return any(hmac.compare_digest(t.strip(), "insel=" + marke())
                   for t in (self.headers.get("Cookie") or "").split(";") if t.strip().isascii())

    def do_GET(self):
        u = urlparse(self.path)
        if self.fremder_host():
            return self.js({"fehler": T("Gibt es nicht")}, 404)
        if u.path in ("/icon.png", "/app.webmanifest"):
            pass
        elif not self.erlaubt():
            if u.path.startswith("/api/"):
                return self.js({"fehler": T("Zugangscode nötig")}, 401)
            return self.sende(200, TYPEN[".html"], ANMELDUNG.replace(">Zugangscode<", ">%s<" % T("Zugangscode")).replace(">Öffnen<", ">%s<" % T("Öffnen")).encode())
        if u.path == "/api/ungelesen":      # für die Zahl in der Menüleiste: klein und billig
            with INSEL.sperre:
                d = INSEL.welt.d
                n = sum(1 for p in d["post"] if p["von"] == "wesen" and not p["gelesen"]) if d else 0
            return self.js({"ungelesen": n})
        if u.path == "/api/zustand":
            INSEL.angeschaut = time.time()
            q = parse_qs(u.query)
            zv = [int(zahl(q.get(k, ["0"])[0])) for k in ("v", "gv")]
            with INSEL.sperre:      # der JSON-Text ist schon die Kopie, ein deepcopy davor wäre doppelt
                text = json.dumps(INSEL.zustand(*zv), ensure_ascii=False).encode()
            return self.sende(200, "application/json; charset=utf-8", text)
        if u.path == "/api/buch":
            wid = parse_qs(u.query).get("wer", [""])[0][:8]
            with INSEL.sperre:
                d = copy.deepcopy(INSEL.buch(wid))
            return self.js(d)
        if u.path == "/api/einstellungen":
            return self.js(INSEL.oeffentliche_conf())
        if u.path == "/api/werk":
            nr = int(zahl(parse_qs(u.query).get("id", ["0"])[0]))
            with INSEL.sperre:
                o = INSEL.welt.finde(nr) if INSEL.welt.d else None
                info = copy.deepcopy(INSEL.welt.werk_steckbrief(o)) if o and o.get("art") == "werk" else None
            return self.js(info) if info else self.js({"fehler": T("Gibt es nicht")}, 404)
        if u.path == "/woerter.js":      # Sprache der Ansicht und die Wörter für die inneren Namen
            text = "window.SPRACHE = %s;\nwindow.WOERTER = %s;\n" % (
                json.dumps(sprache.SPRACHE), json.dumps(sprache.alle_woerter() if sprache.en() else {}, ensure_ascii=False))
            return self.sende(200, TYPEN[".js"], text.encode())
        if u.path in DATEIEN:
            name = DATEIEN[u.path]
            with open(os.path.join(HIER, "web", name), "rb") as f:
                daten = f.read()
            if name == "index.html" and sprache.en():
                daten = daten.replace(b'<html lang="de-CH">', b'<html lang="en">')
            return self.sende(200, TYPEN[os.path.splitext(name)[1]], daten)
        self.js({"fehler": T("Gibt es nicht")}, 404)

    def do_POST(self):
        if self.fremder_host():
            return self.js({"fehler": T("Gibt es nicht")}, 404)
        n = int(zahl(self.headers.get("Content-Length")))
        if n < 0 or n > 20000:
            self.close_connection = True
            return self.js({"fehler": T("Zu gross")}, 413)
        roh = self.rfile.read(n)
        pfad = urlparse(self.path).path
        if pfad == "/anmelden":
            code = parse_qs(roh.decode("utf-8", "replace")).get("code", [""])[0]
            if CODE and hmac.compare_digest(code.encode(), CODE.encode()):
                return self.sende(303, "text/plain", b"", [("Location", "/"), (
                    "Set-Cookie", "insel=%s; Max-Age=31536000; HttpOnly; SameSite=Strict; Path=/" % marke())])
            time.sleep(1)
            return self.sende(303, "text/plain", b"", [("Location", "/")])
        if not self.erlaubt():
            return self.js({"fehler": T("Zugangscode nötig")}, 401)
        # Fremde Webseiten können diesen Typ nicht ohne Erlaubnis senden.
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            return self.js({"fehler": T("JSON erwartet")}, 415)
        try:
            b = json.loads(roh or b"{}")
            if not isinstance(b, dict):
                raise ValueError("kein Objekt")
            a = INSEL.post(pfad, b)
        except gehirn.GehirnFehler as x:
            return self.js({"fehler": str(x)})
        except ValueError:
            return self.js({"fehler": "Ungültige Eingabe"}, 400)
        self.js(a if a is not None else {"fehler": T("Gibt es nicht")}, 200 if a is not None else 404)


def main():
    global INSEL
    INSEL = Insel()
    server = ThreadingHTTPServer((HOST, PORT), Anfrage)
    server.daemon_threads = True

    def ende(*_):
        INSEL.laeuft = False
        threading.Thread(target=server.shutdown, daemon=True).start()
    signal.signal(signal.SIGTERM, ende)
    signal.signal(signal.SIGINT, ende)
    threading.Thread(target=INSEL.zeit_schleife, daemon=True).start()
    threading.Thread(target=INSEL.denk_schleife, daemon=True).start()
    threading.Thread(target=INSEL.wetter_schleife, daemon=True).start()
    threading.Thread(target=INSEL.pruef_schleife, daemon=True).start()
    threading.Thread(target=INSEL.strom_schleife, daemon=True).start()
    print("Die Insel ist da: http://localhost:%d" % PORT)
    if HOST != "127.0.0.1" and not CODE:
        print("  Hinweis: ohne INSEL_CODE kann jede Person im gleichen WLAN mitmachen.")
    sys.stdout.flush()
    server.serve_forever()
    with INSEL.sperre:
        INSEL.welt.speichern()
    print("Gespeichert. Bis bald.")


if __name__ == "__main__":
    main()
