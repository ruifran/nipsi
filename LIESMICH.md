# Nipsi

*English: [README.md](README.md)*

Ein kleines Wesen lebt auf seiner eigenen kleinen Insel, von der Seite gesehen. Es hat keinen Auftrag, keine Punkte
und kein Ziel. Es baut, gräbt, schwimmt, klettert, erfindet eigene Handlungen und lernt aus dem, was gelingt und was
nicht. Ein Sprachmodell (LLM) ist sein Gehirn, aber die Welt macht die Regeln: Jede Entscheidung wird nach festen
Regeln geprüft, und ohne LLM lebt das Wesen einfach nach Instinkt weiter. Es kann auch sterben. Dann kommt sein Leben
ins Archiv, und ein neues Ei schlüpft.

Chatten kann man mit ihm nicht. Man kann vom Himmel rufen, Zettel und Geschenke fallen lassen, sein Tagebuch lesen und
zuschauen. Bis zu fünf Wesen können auf der Insel leben. Sie reden, helfen sich, tauschen, streiten, versöhnen sich,
vermissen und betrauern einander.

Das erste Wesen, das hier lebte, hiess Nipsi. Daher der Name.

## Was es braucht

- Python ab 3.9. Sonst nichts: nur die Standardbibliothek, einfaches HTML, CSS und JavaScript, kein Build-Schritt.
- Freiwillig: ein LLM. Lokal mit [Ollama](https://ollama.com) oder LM Studio, oder ein Cloud-Dienst
  (Mistral, Claude oder alles mit OpenAI-kompatibler Schnittstelle).
- Freiwillig, nur auf dem Mac: eine kleine App in der Menüleiste (braucht die Entwicklerwerkzeuge von Apple,
  nicht Xcode).

## Starten

```sh
python3 server.py
```

Dann http://localhost:8787 öffnen. Beenden mit Ctrl+C.

Auf dem Mac geht auch die App in der Menüleiste. Sie startet den Server selbst:

```sh
sh mac/bauen.sh
```

Das legt `Insel.app` in `~/Applications` und öffnet sie. Klick auf die Pfote zeigt und versteckt das Fenster,
Rechtsklick öffnet das Menü. Wird der Ordner verschoben oder Python neu installiert, das Skript nochmals ausführen.

Nach einer Änderung am Code die App neu starten:

```sh
osascript -e 'tell application id "lokal.insel" to quit'; sleep 3; open ~/Applications/Insel.app
```

## Sprache

Nipsi spricht Deutsch und Englisch. Eine neue Insel beginnt auf Englisch. Umstellen unter
**Einstellungen → Sprache / Language**. Das ändert die Ansicht und wie die Wesen denken und schreiben. Was schon
geschrieben ist, bleibt, wie es ist. Die App in der Menüleiste folgt der Sprache des Macs.

## Was du tun kannst

- **Rufen, Zettel, Etwas schenken:** Zettel und Geschenke fallen irgendwo auf die Insel. Das Wesen findet sie selbst,
  oder auch nicht. Ob es antwortet, entscheidet es. In der Post siehst du, ob es deinen Zettel gefunden hat.
- **Tagebuch und Innenleben:** was es denkt, träumt, erinnert, erfunden und gelernt hat, was nicht ging und wer vorher
  hier lebte. Dazu, was es mag und nicht mag, was es braucht und was es sich wünscht.
- **Weitere Wesen:** In den Einstellungen mit «Ein weiteres Wesen auf die Insel bringen», bis zu fünf.
- **Prüfbericht:** Nach jedem Inseltag liest ein Modell den Tag nach und sucht Schlaufen und Fehler. Den Bericht findest
  du im Innenleben unter «Prüfung». Die Wesen sehen ihn nie.
- **Werke anklicken:** zeigt Name, wer es gebaut hat, woraus und was es sich dabei gedacht hat.
- **Zoomen:** zwei Finger auseinander, ctrl + Mausrad, Doppelklick oder die Knöpfe + und − oben rechts.

## Gehirn anschliessen

Unter «Einstellungen». Jedes Gehirn lässt sich dort mit «Jetzt testen» prüfen.

| Gehirn | Adresse |
| --- | --- |
| Nur Instinkt | keine, das Wesen lebt nach eingebauten Regeln |
| Ollama auf dem gleichen Computer | http://localhost:11434 |
| Ollama auf einem anderen Computer | http://IP-ADRESSE:11434 (dort `OLLAMA_HOST=0.0.0.0` setzen) |
| LM Studio | http://localhost:1234/v1, als «OpenAI-kompatibel» |
| Mistral | als «Mistral», die Adresse füllt sich selbst |
| Claude | https://api.anthropic.com/v1 |

Das zweite Gehirn ist freiwillig. Es wird nur ein paar Mal am Tag gefragt (die Grenze stellst du ein), für klare Träume
mit grösseren Plänen und für aufwendige Bauwerke. Unter «Wie es denkt» wählst du gemischt, nur lokal oder nur Cloud.
Antwortet das Modell nicht, übernimmt der Instinkt.

## Daten und Privatsphäre

- Alles liegt im Ordner `daten/` neben dem Code: die Welt, die Tagebücher, das Archiv früherer Leben, die Einstellungen
  und die API-Schlüssel. Diesen Ordner kopieren heisst, die Insel zu sichern. Er steht in `.gitignore` und gehört nie
  in ein Repository.
- Mit lokalem Gehirn verlässt nichts den Computer. Mit Cloud-Gehirn gehen der Zustand des Wesens, das Erlebte und
  deine Rufe und Zettel an diesen Dienst.
- Das echte Wetter (freiwillig) fragt alle 30 Minuten [Open-Meteo](https://open-meteo.com), nur mit den Koordinaten
  eines Orts.
- Die Insel ist nur auf diesem Computer erreichbar (127.0.0.1), ausser du stellst es um.
- Jede Stunde legt die Insel eine Kopie `daten/welt-sicherung.json` an. Ist `welt.json` kaputt, wird die Kopie geladen.

## Einstellungen über Umgebungsvariablen

| Variable | Bedeutung | Standard |
| --- | --- | --- |
| `INSEL_PORT` | Port des Webservers | `8787` |
| `INSEL_DATEN` | Ordner für die Daten der Insel | `daten` neben dem Code |
| `INSEL_HOST` | Adresse, z.B. `0.0.0.0` für das Heimnetz | `127.0.0.1` |
| `INSEL_CODE` | Zugangscode, nötig wenn andere Geräte zugreifen | keiner |
| `INSEL_WETTER` | Ort für das echte Wetter: `"Name,Breite,Länge"`, z.B. `"Hamburg,53.55,9.99"` | Winterthur |
| `OLLAMA_URL` | Standardadresse für Ollama | `http://localhost:11434` |

## Der Code ist auf Deutsch

Alle Namen im Code und in den gespeicherten Dateien sind deutsch: Dateien, Funktionen, Variablen, JSON-Felder und die
inneren Kennungen von Handlungen und Stoffen. Übersetzt wird nur, was man sieht und was die Wesen lesen und schreiben.
So bleiben alte Inseln lesbar, und der Code bleibt aus einem Guss.

- `sprache.py`: die Wörtertabellen (Handlungen, Stoffe, Orte …) und `T()`, das einen deutschen Satz in die gewählte
  Sprache bringt.
- `sprache_en.py`: zu jedem deutschen Satz die englische Fassung. Platzhalter wie `%s` und `%d` bleiben in derselben
  Reihenfolge.
- `web/sprache.js`: dasselbe für die Ansicht.

## Dateien

| Datei | Wofür |
| --- | --- |
| `server.py` | Webserver, Einstellungen, die Schlaufe, in der die Wesen denken |
| `welt.py` | die Welt: Gelände, Meer, Wetter, Bauen, alle Handlungen und ihre Regeln |
| `geist.py` | Anweisungen an das Gehirn, Instinkt, Erinnerungen, Träume, Tagebuch |
| `gesellschaft.py` | Reden, Helfen, Schenken, Gefühle zwischen den Wesen |
| `gehirn.py` | Anschlüsse für Ollama, OpenAI-kompatible Dienste, Mistral und Claude |
| `pruefung.py` | Tagesprüfung: sucht Schlaufen und Fehler in der Simulation |
| `sprache.py`, `sprache_en.py` | Sprachschalter |
| `web/` | die Ansicht: Zeichnen (`welt.js`), Bedienung (`bedienung.js`), Sprache (`sprache.js`) |
| `mac/` | die App für die Menüleiste |

## Lizenz

MIT, siehe [LICENSE](LICENSE).
