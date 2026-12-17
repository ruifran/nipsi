"use strict";
/* Sprache der Ansicht. Die Texte im Code sind deutsch, _t() holt die englische Fassung, wenn Englisch eingestellt ist.
   Language of the page. Texts in the code are German; _t() returns the English version when English is set.
   window.SPRACHE und window.WOERTER kommen vom Server (/woerter.js). */
const _EN = window.SPRACHE === "en";
const _t = (s) => (_EN && UI_EN[s]) || s;
const _w = (id) => (window.WOERTER && WOERTER[id]) || id;          // innere Namen (holz, wald ...) -> Wort
const _tun = (a) => (_EN ? _w("tun:" + a) : a.charAt(0).toUpperCase() + a.slice(1));   // Handlung als Tätigkeit

const UI_EN = {
  // Seite
  "Die Insel von der Seite gesehen": "The island seen from the side", "Zum Wesen": "To the creature", "Folgen": "Follow",
  "Näher heranschauen (+)": "Look closer (+)", "Näher heranschauen": "Look closer", "Weiter weg (-), ganze Insel mit 0": "Further away (-), whole island with 0",
  "Weiter weg": "Further away", "Kontakt und Einblick": "Contact and insight", "Rufen": "Call", "Zettel": "Note",
  "Etwas schenken": "Give a gift", "Tagebuch": "Diary", "Innenleben": "Inner life", "Post": "Mail", "Einstellungen": "Settings",
  "Los": "Go", "Abbrechen": "Cancel", "Schliessen": "Close", "Eine leere Insel": "An empty island",
  "Bestimme, wer hier lebt. Aussehen, Vorlieben und alles Weitere ergeben sich von selbst.": "Decide who lives here. Looks, likes and everything else come about by themselves.",
  "Würfeln": "Roll the dice", "Name": "Name", "(leer lassen, dann gibt es sich selbst einen)": "(leave empty and it will give itself one)",
  "Noch etwas zu seinem Charakter": "Something more about its character", "(freiwillig)": "(optional)",
  "Fürchtet Möwen. Sammelt alles Runde.": "Afraid of seagulls. Collects everything round.", "Farbe": "Colour", "Ei hinlegen": "Lay the egg",
  // Zustand
  "nimmt Abschied": "is saying goodbye", "bleibt doch": "is staying after all", "schwimmt": "is swimming", "taucht": "is diving",
  "klettert": "is climbing", "legt etwas hin": "is putting something down", "ist unterwegs": "is on the way", "sammelt": "is gathering",
  "isst": "is eating", "legt sich hin": "is lying down", "tut nichts": "is doing nothing", "schaut sich etwas an": "is looking at something",
  "spielt": "is playing", "baut": "is building", "baut um": "is rebuilding", "macht etwas kaputt": "is breaking something",
  "stellt etwas auf": "is setting something up", "gräbt": "is digging", "schüttet Erde auf": "is heaping up earth", "pflanzt": "is planting",
  "macht Feuer": "is making a fire", "probiert etwas aus": "is trying something out", "untersucht einen Fund": "is examining a find",
  "denkt sich einen Namen aus": "is thinking up a name", "schreibt einen Zettel": "is writing a note", "verändert sich": "is changing",
  "redet": "is talking", "hilft": "is helping", "schenkt etwas": "is giving something", "nimmt etwas weg": "is taking something away",
  "bittet um etwas": "is asking for something", "zeigt etwas": "is showing something", "ist jemandem nahe": "is close to someone",
  "ärgert jemanden": "is teasing someone", "ist gestorben": "has died", "träumt": "is dreaming", "schläft": "is asleep",
  "tut etwas Eigenes": "is doing something of its own", "schaut umher": "is looking around", "überlegt": "is thinking",
  "ist gestorben. Auf der Insel ist es still.": "has died. The island is quiet.", "Im Ei bewegt sich etwas": "Something is moving in the egg",
  "Wieder verbunden": "Connected again", "Keine Verbindung zur Insel": "No connection to the island", "Noch ohne Namen": "No name yet",
  "Tag": "Day", ", Trockenzeit": ", dry season", "klar": "clear", "bewölkt": "cloudy", "Regen": "rain", "Sturm": "storm", "Nebel": "fog", "windig": "windy",
  // Karten
  ", wirkt ": ", seems ", "Denkt: «": "Thinks: «", "Sagt: «": "Says: «", "Laune": "Mood", "Satt": "Full", "Energie": "Energy",
  "Gedacht dabei: «": "Thought while doing it: «", "Noch im Bau (": "Still being built (", "Aufgestellt": "Placed", "Gebaut": "Built",
  " von ": " by ", " an Tag ": " on day ", ", umgebaut an Tag ": ", rebuilt on day ", "Steht ": "Stands ", "auf «": "on «",
  "auf dem Boden": "on the ground", " breit, ": " wide, ", " hoch": " high", ", oben ": ", top ", " über dem Boden": " above the ground",
  "Darauf: ": "On top: ", "Material: ": "Material: ", "Eingebaut: ": "Built in: ", "Es leuchtet in der Nacht.": "It glows at night.",
  "Es wirkt wackelig.": "It looks wobbly.", "Im Tagebuch:": "In the diary:",
  // Senden
  "Ein kurzer Ruf vom Himmel": "A short call from the sky", "He, schau mal hoch!": "Hey, look up!",
  "Ein Zettel, den es irgendwann findet": "A note it will find some time", "Was baust du da eigentlich?": "What are you building there?",
  "Was soll vom Himmel fallen?": "What should fall from the sky?", "eine rote Laterne": "a red lantern",
  "Gerufen": "Called", "Der Zettel liegt auf der Insel": "The note is lying on the island", "Es ist gelandet": "It has landed",
  // Tagebuch und Innenleben
  "Ordnungssinn": "Tidiness", "Zerstörungslust": "Destructiveness", "Aufschütten": "Heaping up",
  "Tagebuch von ": "Diary of ", "Rückblick auf frühere Tage": "Looking back on earlier days", "Im Traum: ": "In the dream: ",
  "Innenleben von ": "Inner life of ", "Jetzt": "Now", "Gelernt": "Learned", "Gemüt": "Mind", "Die anderen": "The others",
  "Leben": "Life", "Prüfung": "Review", "Sein letzter Gedanke": "Its last thought", "Vor dem Einschlafen dachte es": "Before falling asleep it thought",
  "Vorhaben: ": "Plan: ", "Langeweile": "Boredom", "Einsamkeit": "Loneliness", "Was ihm gerade fehlt": "What it is missing right now",
  "Was es sich wünscht": "What it wishes for", "seit Tag": "since day", "Plan aus einem klaren Traum": "Plan from a clear dream",
  "Was es bei sich hat": "What it carries", "Nichts.": "Nothing.", "Was es gelernt hat": "What it has learned",
  "Noch nichts. Schlüsse zieht es nachts.": "Nothing yet. It draws conclusions at night.", "Worin es besser wird": "What it is getting better at",
  "Stufe": "level", "Neue Stoffe, die es entdeckt hat": "New materials it has discovered", "aus": "from",
  "Was es selbst erfunden hat": "What it has invented itself", "-mal": " times", "hilft beim": "helps with", "hilft nicht beim": "doesn't help with",
  " und ": " and ", "Was es mit seinen Dingen herausgefunden hat": "What it found out about its things", "Was nicht ging": "What didn't work",
  " Später hat es geklappt.": " Later it worked.", "Was es mag": "What it likes", "Das findet es gerade heraus.": "It is finding that out right now.",
  "Was es nicht mag": "What it doesn't like", "Wie sich seine Vorlieben verändert haben": "How its likes have changed", "Charakter": "Character",
  "Es trauert um ": "It is grieving for ", " (gestorben an Tag ": " (died on day ", "Eindruck: ": "Impression: ", "Zuneigung": "Affection",
  "Vertrauen": "Trust", "Ärger": "Anger", "Vermissen": "Missing", "Was sie erlebt und gesagt haben": "What they experienced and said",
  "Woran es sich erinnert": "What it remembers", "Wie es sich verändert hat": "How it has changed", "Frühere Wünsche": "Earlier wishes",
  "erfüllt": "fulfilled", "losgelassen": "let go", "verblasst": "faded", "Körper": "Body", "Ohren": "Ears", "Schwanz": "Tail", "Kopf": "Head",
  "Beine": "Legs", "Augen": "Eyes", "Muster": "Pattern", "Grösse": "Size", "Sein Körper": "Its body", "Hörner": "horns", "Fühler": "antennae",
  "Blüte": "blossom", "Wer vorher hier lebte": "Who lived here before", " bis ": " to ", "Noch ist nicht viel geschehen.": "Not much has happened yet.",
  "Noch keine Zettel. Ob es zurückschreibt, entscheidet es selbst.": "No notes yet. Whether it writes back is up to it.",
  "Du": "You", "Das Wesen": "The creature", ". Gefunden und gelesen: ": ". Found and read: ", ". Liegt noch ungelesen auf der Insel": ". Still lying unread on the island",
  // Prüfung
  "alles gut": "all good", "auffällig": "noticeable", "Fehler": "error", " bis jetzt": " so far", "nur teilweise geprüft": "only partly checked",
  "Vorschläge": "Suggestions", "liegt an den Regeln der Welt": "due to the rules of the world", "liegt am Modell": "due to the model",
  "Ohne Modell festgestellt": "Found without a model", "Geprüft von ": "Checked by ", "Hinweis: ": "Note: ", "Prüfbericht": "Review report",
  "Nach jedem Inseltag liest ein Modell den Tag nach und sucht Schlaufen, Fehler und Widersprüche. Nur du siehst das, die Wesen nie. Ein Gutachter kann sich auch irren.":
    "After every island day a model reads through the day and looks for loops, errors and contradictions. Only you see this, never the creatures. A reviewer can be wrong too.",
  "Die Tagesprüfung ist in den Einstellungen ausgeschaltet.": "The daily review is switched off in the settings.",
  "Noch kein Bericht. Der erste kommt, wenn ein Inseltag fertig ist.": "No report yet. The first one comes when an island day is over.",
  "Frühere Tage": "Earlier days", "Den heutigen Tag bis jetzt prüfen": "Check today so far",
  // Einstellungen
  "Sprache / Language": "Sprache / Language", "Gehirn": "Brain", " Zuletzt vor einem Moment.": " Last time a moment ago.",
  "Zuletzt vor %s Minuten.": "Last time %s minutes ago.",
  "Das Gehirn antwortet gerade nicht, der Instinkt übernimmt. ": "The brain is not answering right now, instinct takes over. ",
  "Akku fast leer oder Energiesparmodus: Gerade denkt nur der Instinkt.": "Battery almost empty or low power mode: only instinct is thinking right now.",
  "Das Gehirn antwortet.": "The brain is answering.", "Seit dem Start der App hat es noch nicht nachgedacht. Das kommt gleich.": "It hasn't thought since the app started. That will come soon.",
  " Am Akku denkt es seltener (höchstens einmal pro Minute).": " On battery it thinks less often (at most once a minute).",
  "Wie es denkt": "How it thinks", "Gemischt: lokal, ab und zu Cloud": "Mixed: local, cloud now and then", "Nur lokal": "Local only", "Nur Cloud": "Cloud only",
  "Gemischt: Das Alltagsgehirn denkt laufend, das zweite Gehirn kommt nur ein paar Mal am Tag. Nur lokal: Es geht nie etwas in die Cloud. Nur Cloud: Jeder Gedanke geht an das zweite Gehirn, das kostet bei jedem Gedanken.":
    "Mixed: the everyday brain thinks all the time, the second brain only comes a few times a day. Local only: nothing ever goes to the cloud. Cloud only: every thought goes to the second brain, which costs money for every thought.",
  "Alltagsgehirn, meist lokal": "Everyday brain, usually local", "Gehirn für den Alltag": "Brain for everyday life", "Nur Instinkt, kein LLM": "Instinct only, no LLM",
  "Zweites Gehirn, meist Cloud": "Second brain, usually cloud",
  "Schaut ein paar Mal pro Tag vorbei: für klare Träume mit grösseren Plänen und für aufwendige Bauwerke. Im Modus «Nur Cloud» denkt es auch im Alltag.":
    "Drops by a few times a day: for clear dreams with bigger plans and for elaborate buildings. In «Cloud only» mode it also thinks in everyday life.",
  "Letzter Besuch (%s, %s) ist misslungen: ": "Last visit (%s, %s) failed: ", "Letzter Besuch: %s, für %s. Hat geklappt.": "Last visit: %s, for %s. It worked.",
  "einen klaren Traum": "a clear dream", "Traum": "dream", "Bauwerk": "building", "ein Bauwerk": "a building",
  "Seit dem letzten Start der App war es noch nicht an der Reihe.": "It hasn't had its turn since the app last started.", "Keines": "None",
  "Besuche pro Tag, höchstens": "Visits per day, at most", "Mehr Anfragen werden nie gestellt, auch nicht bei Fehlern.": "No more requests are ever made, not even after errors.",
  "Zeit, Wetter und Strom": "Time, weather and power", "Ein Tag auf der Insel dauert": "A day on the island lasts", "30 Minuten": "30 minutes",
  "2 Stunden": "2 hours", "6 Stunden": "6 hours", "24 Stunden, wie draussen": "24 hours, like outside", "Pause zwischen zwei Gedanken": "Pause between two thoughts",
  "15 Sekunden": "15 seconds", "1 Minute": "1 minute", "3 Minuten": "3 minutes", "10 Minuten": "10 minutes",
  "Längere Pausen sparen Strom und bei Cloud-Diensten Geld.": "Longer pauses save power, and money with cloud services.", "Wetter": "Weather",
  "Zufällig, die Insel würfelt": "Random, the island rolls the dice", "Wie draussen in ": "Like outside in ", "Zuletzt geholt: ": "Last fetched: ",
  "Gerade kein Internet, die Insel würfelt selbst. ": "No internet right now, the island rolls the dice itself. ",
  "Holt alle 30 Minuten das Wetter bei Open-Meteo, nur mit den Koordinaten des Orts. Passt am besten zu «24 Stunden, wie draussen».":
    "Fetches the weather from Open-Meteo every 30 minutes, using only the place's coordinates. Fits best with «24 hours, like outside».",
  "Tagesprüfung": "Daily review", "An: jeder Inseltag wird nachgelesen": "On: every island day is read through", "Aus": "Off",
  "Nach jedem Inseltag sucht die Insel nach Schlaufen und Fehlern. Ein Modell liest nur mit, wenn etwas auffällt, sonst höchstens einmal am Tag. Mit Cloud-Gehirn prüft das zweite Gehirn, bei «Nur lokal» das lokale. Den Bericht siehst du im Innenleben.":
    "After every island day the island looks for loops and errors. A model only reads along when something stands out, otherwise at most once a day. With a cloud brain the second brain checks, with «Local only» the local one. You find the report in the inner life.",
  "wie eingestellt": "as set", "sparsamer (mindestens 1 Minute Pause)": "more sparingly (at least 1 minute pause)",
  "nur nach Instinkt, bis wieder Strom da ist": "by instinct only, until power is back", "Akku-Modus": "Battery mode",
  "An: am Akku sparsamer": "On: more sparing on battery", "Aus: immer wie eingestellt": "Off: always as set",
  "Gerade %s: Die Wesen denken %s.": "Right now %s: the creatures think %s.", "am Akku": "on battery", "am Strom": "plugged in", "unbekannt": "unknown",
  ", Energiesparmodus": ", low power mode", " Sekunden": " seconds", "Speichern": "Save", "Es fehlt noch ein Modell": "A model is still missing",
  "Für «Nur Cloud» braucht es ein zweites Gehirn": "«Cloud only» needs a second brain", "Gespeichert": "Saved",
  "Insel und Wesen": "Island and creatures", "Ein weiteres Wesen": "Another creature",
  "Ein weiteres Wesen wird an den Strand gespült. Es kennt hier niemanden. Was zwischen ihnen entsteht, ergibt sich von selbst. Jedes Wesen denkt mit demselben Gehirn, mehr Wesen heisst also mehr Fragen an das Modell.":
    "Another creature is washed up on the beach. It knows nobody here. What grows between them happens by itself. Every creature thinks with the same brain, so more creatures means more questions to the model.",
  "Ein weiteres Wesen auf die Insel bringen": "Bring another creature to the island", "Neu anfangen": "Start over",
  "Die jetzige Insel wird als Datei aufbewahrt, ein neues Ei liegt bereit.": "The current island is kept as a file, a new egg is waiting.",
  "Neue Insel": "New island", "OpenAI-kompatibel, lokal oder Cloud": "OpenAI-compatible, local or cloud", "Adresse": "Address",
  "Ein anderer Computer im Heimnetz geht auch, zum Beispiel http://192.168.1.20:11434": "Another computer on your home network works too, for example http://192.168.1.20:11434",
  "API-Schlüssel": "API key", "Ein Schlüssel ist gespeichert. Leer lassen, um ihn zu behalten.": "A key is saved. Leave empty to keep it.",
  "Nur für Cloud-Dienste. Bleibt auf dem Computer, auf dem die Insel läuft.": "Only for cloud services. Stays on the computer the island runs on.",
  "Modell": "Model", "Verfügbare Modelle anzeigen": "Show available models", "Jetzt testen": "Test now", "Frage läuft …": "Asking …",
  "Suche läuft …": "Searching …", "Keine Modelle gefunden.": "No models found.",
  "Antwort nach %s Sekunden: «%s» Es funktioniert.": "Answer after %s seconds: «%s» It works.",
  "Sprache": "Language", "Die Sprache der Ansicht und wie die Wesen denken und schreiben. Was schon geschrieben ist, bleibt, wie es ist.":
    "The language of the page and of how the creatures think and write. What is already written stays as it is.",
  // Geburt
  "gleichgültig": "indifferent", "neugierig": "curious", "ängstlich": "fearful", "furchtlos": "fearless", "ernst": "serious", "verspielt": "playful",
  "chaotisch": "chaotic", "ordentlich": "tidy", "gern allein": "likes being alone", "gesellig": "sociable", "wankelmütig": "fickle", "stur": "stubborn",
  "behutsam": "careful", "macht gern kaputt": "likes breaking things", "unbeschwert": "carefree", "schwermütig": "melancholy",
  "Doch nicht": "Never mind", "Bestimme, wer an den Strand gespült wird. Wie es mit den anderen auskommt, entscheidet es selbst.":
    "Decide who gets washed up on the beach. How it gets along with the others is up to it.",
  "An den Strand bringen": "Bring to the beach", "Gib ihm einen Namen, damit die anderen es ansprechen können": "Give it a name so the others can talk to it",
  "Es ist am Strand angekommen": "It has arrived on the beach",
};
const _tf = (s, ...a) => { let i = 0; return _t(s).replace(/%s/g, () => a[i++]); };

// Feste Texte der Seite übersetzen (Text, title, aria-label, placeholder)
if (_EN) {
  document.documentElement.lang = "en";
  const geh = (e) => {
    for (const n of e.childNodes) {
      if (n.nodeType === 3) { const s = n.textContent.trim(); if (s && UI_EN[s]) n.textContent = n.textContent.replace(s, UI_EN[s]); }
      else if (n.nodeType === 1) geh(n);
    }
    for (const a of ["title", "aria-label", "placeholder"]) if (e.getAttribute && UI_EN[e.getAttribute(a)]) e.setAttribute(a, UI_EN[e.getAttribute(a)]);
  };
  geh(document.body);
}
