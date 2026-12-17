"""Das Gehirn: Anbindung an beliebige LLMs. Nur Python-Standardbibliothek.

Anbieter:
  instinkt   kein LLM, das Wesen lebt nach eingebauten Regeln
  ollama     lokales Ollama (Mac, Beelink, NAS ...)
  openai     alles mit OpenAI-kompatibler Schnittstelle: LM Studio, Open WebUI,
             llama.cpp, Mistral, Infomaniak, OpenRouter, OpenAI ...
  anthropic  Claude-API
  mistral    Mistral-Cloud (api.mistral.ai), spricht die OpenAI-Schnittstelle
"""
import json
import re

from sprache import T
import urllib.error
import urllib.request


class GehirnFehler(Exception):
    pass


class _KeineUmleitung(urllib.request.HTTPRedirectHandler):
    # Umleitungen nicht folgen, sonst könnte der API-Schlüssel woanders landen.
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_KeineUmleitung)


def _http(url, daten=None, kopf=None, timeout=180):
    if not re.match(r"^https?://", url or ""):
        raise GehirnFehler(T("Die Adresse muss mit http:// oder https:// beginnen"))
    h = {"Content-Type": "application/json", "User-Agent": "insel/1.0"}
    h.update(kopf or {})
    body = json.dumps(daten).encode() if daten is not None else None
    req = urllib.request.Request(url, data=body, headers=h)
    try:
        with _opener.open(req, timeout=timeout) as r:
            return json.loads(r.read(4000000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        text = e.read(400).decode("utf-8", "replace")
        if e.code == 401:
            raise GehirnFehler(T("HTTP 401: Der Dienst nimmt den API-Schlüssel nicht an. Fehlt er, ist er falsch kopiert, "
                                 "oder ist er ganz neu? Neue Schlüssel brauchen manchmal ein paar Minuten. (%s)") % text[:120])
        raise GehirnFehler("HTTP %s: %s" % (e.code, text))
    except (urllib.error.URLError, OSError) as e:
        raise GehirnFehler(T("Nicht erreichbar: %s") % getattr(e, "reason", e))
    except ValueError:
        raise GehirnFehler(T("Antwort war kein JSON"))


def _basis(conf):
    return (conf.get("url") or "").strip().rstrip("/")


def _kopf(conf):
    key = conf.get("schluessel") or ""
    if conf.get("anbieter") == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    return {"Authorization": "Bearer " + key} if key else {}


def modelle(conf):
    """Liste der verfügbaren Modelle, für die Auswahl in den Einstellungen."""
    art, url = conf.get("anbieter"), _basis(conf)
    if art == "ollama":
        d = _http(url + "/api/tags", kopf=_kopf(conf), timeout=8)
        return sorted(m.get("name", "") for m in (d.get("models", []) if isinstance(d, dict) else []) if isinstance(m, dict))
    if art in ("openai", "mistral", "anthropic"):
        d = _http(url + "/models", kopf=_kopf(conf), timeout=12)
        liste = d.get("data", []) if isinstance(d, dict) else d if isinstance(d, list) else []
        return sorted(str(m.get("id", "")) for m in liste if isinstance(m, dict))
    return []


def frage(conf, system, text, max_tokens=700, ctx=8192, temperatur=0.9):
    """Stellt eine Frage und gibt das geparste JSON-Objekt zurück."""
    art, url, modell = conf.get("anbieter"), _basis(conf), conf.get("modell")
    if not modell:
        raise GehirnFehler(T("Kein Modell ausgewählt"))
    if art != "ollama":
        max_tokens *= 4     # Platz für Modelle, die vor der Antwort nachdenken
    nachrichten = [{"role": "system", "content": system}, {"role": "user", "content": text}]

    if art == "ollama":
        daten = {"model": modell, "messages": nachrichten, "stream": False,
                 "format": "json", "think": False, "keep_alive": conf.get("keep_alive", "15m"),
                 "options": {"temperature": temperatur, "num_ctx": ctx, "num_predict": max_tokens}}
        try:
            d = _http(url + "/api/chat", daten, _kopf(conf))
        except GehirnFehler as e:
            if "HTTP 400" not in str(e):
                raise
            daten.pop("think")
            d = _http(url + "/api/chat", daten, _kopf(conf))
        antwort = (d.get("message") or {}).get("content", "")

    elif art in ("openai", "mistral"):
        daten = {"model": modell, "messages": nachrichten, "max_tokens": max_tokens,
                 "temperature": temperatur, "response_format": {"type": "json_object"}}
        # Nicht jeder Dienst kennt jeden Parameter. Schrittweise vereinfachen.
        for weglassen in (None, "response_format", "temperature", "max_tokens"):
            if weglassen:
                daten.pop(weglassen)
            try:
                d = _http(url + "/chat/completions", daten, _kopf(conf))
                break
            except GehirnFehler as e:
                if not re.match(r"HTTP (400|422)", str(e)) or weglassen == "max_tokens":
                    raise
        wahl = (d.get("choices") or [{}])[0]
        antwort = (wahl.get("message") or {}).get("content") or ""
        nur_gedacht = isinstance(antwort, list) and not any(
            isinstance(t, dict) and t.get("type", "text") == "text" and str(t.get("text", "")).strip() for t in antwort)
        if nur_gedacht and wahl.get("finish_reason") == "length" and "max_tokens" in daten and daten["max_tokens"] < 12000:
            # Vor lauter Nachdenken kein Platz für die Antwort: einmal mit viel mehr Platz fragen
            daten["max_tokens"] = 12000
            d = _http(url + "/chat/completions", daten, _kopf(conf))
            wahl = (d.get("choices") or [{}])[0]
            antwort = (wahl.get("message") or {}).get("content") or ""
        if not antwort and wahl.get("finish_reason") == "length":
            raise GehirnFehler(T("Das Modell hat vor lauter Nachdenken keinen Platz mehr für die Antwort gehabt"))
        if isinstance(antwort, list):    # manche Modelle (z.B. Mistral mit Nachdenken) liefern Teile statt Text
            teile = [t for t in antwort if isinstance(t, dict)]
            antwort = "".join(t.get("text", "") for t in teile if t.get("type", "text") == "text")
            if not antwort.strip():      # die Antwort steckt manchmal nur im Nachdenken
                def flach(x):
                    if isinstance(x, str):
                        return x
                    if isinstance(x, list):
                        return "".join(flach(y) for y in x)
                    if isinstance(x, dict):
                        return flach(x.get("text") or x.get("thinking") or "")
                    return ""
                return lies_json(flach(teile), letzte=True)   # dort steht das Ergebnis am Schluss

    elif art == "anthropic":
        d = _http(url + "/messages", {"model": modell, "max_tokens": max_tokens,
                                      "system": system,
                                      "messages": nachrichten[1:]}, _kopf(conf))
        antwort = "".join(b.get("text", "") for b in d.get("content", []))
    else:
        raise GehirnFehler("Unbekannter Anbieter")
    return lies_json(antwort)


def lies_json(antwort, letzte=False):
    """Holt das erste brauchbare JSON-Objekt aus einer (oft unsauberen) Antwort."""
    if not isinstance(antwort, str):
        antwort = json.dumps(antwort)
    antwort = re.sub(r"<think>.*?</think>", "", antwort, flags=re.S)
    dec = json.JSONDecoder(strict=False)
    for m in (reversed(list(re.finditer(r"\{", antwort))) if letzte else re.finditer(r"\{", antwort)):
        stueck = antwort[m.start():]
        for versuch in (stueck, re.sub(r",\s*([}\]])", r"\1", stueck)):
            try:
                obj, _ = dec.raw_decode(versuch)
                if isinstance(obj, dict) and obj and not (letzte and "..." in json.dumps(obj)):
                    return obj
            except ValueError:
                pass
    raise GehirnFehler(T("Das Modell hat kein gültiges JSON geliefert: «%s»") % (antwort.strip()[:120] or "-"))
