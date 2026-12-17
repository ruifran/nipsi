# Nipsi

*Deutsch: [LIESMICH.md](LIESMICH.md)*

A small creature lives on its own little island, seen from the side. It has no task, no score and no goal.
It builds, digs, swims, climbs, invents its own actions and learns from what works and what does not.
A language model (LLM) is its brain, but the world makes the rules: every decision is checked against fixed
physics, and without an LLM the creature simply lives on by instinct. It can also die. Then its life goes into
the archive and a new egg hatches.

You can't chat with it. You can call from the sky, drop notes and gifts, read its diary and watch.
Up to five creatures can share the island. They talk, help, trade, quarrel, make up, miss and mourn each other.

The first creature that lived here was called Nipsi, hence the name.

## Requirements

- Python 3.9 or newer. Nothing else: only the standard library, plain HTML, CSS and JavaScript, no build step.
- Optional: an LLM. Local with [Ollama](https://ollama.com) or LM Studio, or a cloud service
  (Mistral, Claude, or anything with an OpenAI-compatible API).
- Optional, macOS only: a small menu bar app (needs Apple's command line tools, not Xcode).

## Start

```sh
python3 server.py
```

Then open http://localhost:8787. Stop with Ctrl+C.

On a Mac you can build the menu bar app instead. It starts the server by itself:

```sh
sh mac/bauen.sh
```

This puts `Insel.app` into `~/Applications` and opens it. Click the paw to show or hide the window,
right-click for the menu.

## Language

Nipsi speaks English and German. New islands start in English. Switch under **Settings → Sprache / Language**.
The switch changes the page and how the creatures think and write. What is already written stays as it was.
The menu bar app follows the language of your Mac.

## Connecting a brain

Open **Settings** on the island. Every brain can be checked with **Test now**.

| Brain | Address |
| --- | --- |
| Instinct only | none, the creature lives by built-in rules |
| Ollama on the same computer | http://localhost:11434 |
| Ollama on another computer | http://IP-ADDRESS:11434 (set `OLLAMA_HOST=0.0.0.0` there) |
| LM Studio | http://localhost:1234/v1, as «OpenAI-compatible» |
| Mistral | choose «Mistral», the address fills in by itself |
| Claude | https://api.anthropic.com/v1 |

A second brain is optional. It is asked only a few times a day (you set the limit) for clear dreams with bigger
plans and for elaborate buildings. Under **How it thinks** you choose mixed, local only or cloud only.
If a model does not answer, instinct takes over.

Small local models work too.

## Privacy

- Everything lives in the folder `daten/` next to the code: the world, the diaries, the archive of past lives,
  the settings and your API keys. Copy that folder to back up your island. It is listed in `.gitignore`;
  never commit it.
- With a local brain nothing leaves your computer. With a cloud brain, the creature's situation, what it has
  experienced and your calls and notes are sent to that service.
- The optional real weather asks [Open-Meteo](https://open-meteo.com) every 30 minutes, sending only the
  coordinates of one place.
- By default the island only answers on this computer (127.0.0.1).

## Settings through environment variables

| Variable | Meaning | Default |
| --- | --- | --- |
| `INSEL_PORT` | port of the web server | `8787` |
| `INSEL_DATEN` | folder for the island's data | `daten` next to the code |
| `INSEL_HOST` | address to listen on, e.g. `0.0.0.0` for your home network | `127.0.0.1` |
| `INSEL_CODE` | access code, needed when the island is reachable from other devices | none |
| `INSEL_WETTER` | place for the real weather: `"Name,latitude,longitude"`, e.g. `"Hamburg,53.55,9.99"` | Winterthur, Switzerland |
| `OLLAMA_URL` | default address for Ollama | `http://localhost:11434` |

## The code is in German

All names in the code and in the save files are German: files, functions, variables, JSON keys and the
internal ids of actions and materials. Only what you see and what the creatures read and write is translated.
That keeps old islands compatible and the code in one piece.

A small glossary:

| German | English |
| --- | --- |
| insel | island |
| welt | world (rules, physics, events) |
| geist | mind (prompts, instinct, memory, dreams) |
| gehirn | brain (connectors for the LLMs) |
| gesellschaft | society (several creatures together) |
| pruefung | review (daily check of the simulation) |
| sprache | language |
| wesen | creature |
| daten | data |
| bauen, sammeln, graben … | build, gather, dig … |

How the language switch works:

- `sprache.py` holds the word tables (actions, materials, places …) and `T()`, which turns a German sentence
  into the chosen language.
- `sprache_en.py` maps every German sentence to its English version. Placeholders like `%s` and `%d` must stay
  in the same order.
- `web/sprache.js` does the same for the page.
- Answers from the LLM in English are mapped back to the German ids with `ID()`.

## Files

| File | What it does |
| --- | --- |
| `server.py` | web server, settings, the loop that lets the creatures think |
| `welt.py` | the world: terrain, sea, weather, building, all actions and their rules |
| `geist.py` | prompts for the brain, instinct, memories, dreams, diary |
| `gesellschaft.py` | talking, helping, giving, feelings between creatures |
| `gehirn.py` | connectors for Ollama, OpenAI-compatible services, Mistral and Claude |
| `pruefung.py` | daily review: looks for loops and errors in the simulation |
| `sprache.py`, `sprache_en.py` | language switch |
| `web/` | the page: drawing (`welt.js`), controls (`bedienung.js`), language (`sprache.js`) |
| `mac/` | the menu bar app for macOS |

## License

MIT, see [LICENSE](LICENSE).
