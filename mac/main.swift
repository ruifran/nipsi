// Insel für den Mac: Symbol in der Menüleiste, kleines schwebendes Fenster.
// Startet den Insel-Server selbst und beendet ihn beim Schliessen der App.
import Cocoa
import ServiceManagement
import WebKit

let adresse = "http://127.0.0.1:8787/"

/// Menütexte folgen der Sprache des Macs: Deutsch, sonst Englisch.
/// Menu texts follow the language of the Mac: German, otherwise English.
let deutsch = (Locale.preferredLanguages.first ?? "de").hasPrefix("de")
func T(_ de: String, _ en: String) -> String { return deutsch ? de : en }

/// Unsichtbarer Streifen am oberen Rand, an dem man das Fenster verschiebt.
final class Griff: NSView {
    override func mouseDown(with event: NSEvent) { window?.performDrag(with: event) }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { return true }
}

final class InselApp: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate {
    private var symbol: NSStatusItem!
    private var fenster: NSPanel!
    private var ansicht: WKWebView!
    private var server: Process?
    private var startet = false
    private var geladen = false
    private var uhr: Timer?
    private let merker = UserDefaults.standard

    private func angabe(_ schluessel: String) -> String {
        return Bundle.main.object(forInfoDictionaryKey: schluessel) as? String ?? ""
    }
    private var ordner: URL { return URL(fileURLWithPath: angabe("InselOrdner")) }
    private var vorne: Bool { return merker.object(forKey: "vorne") == nil ? true : merker.bool(forKey: "vorne") }

    // MARK: Start und Ende

    func applicationDidFinishLaunching(_ notification: Notification) {
        bauMenue()
        bauSymbol()
        bauFenster()
        zeige()
        uhr = Timer.scheduledTimer(timeInterval: 90, target: self, selector: #selector(schauNachPost),
                                   userInfo: nil, repeats: true)
        uhr?.tolerance = 15      // macOS darf das Nachschauen mit anderem Aufwachen bündeln (spart Strom)
    }

    func applicationWillTerminate(_ notification: Notification) {
        // Der Server speichert die Insel beim Beenden, darum warten.
        if let s = server, s.isRunning {
            s.terminate()
            s.waitUntilExit()
        }
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        zeige()
        return false
    }

    // MARK: Server

    private func frage(_ pfad: String, _ fertig: @escaping (Data?) -> Void) {
        guard let url = URL(string: adresse + pfad) else { return fertig(nil) }
        let anfrage = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 2)
        URLSession.shared.dataTask(with: anfrage) { daten, antwort, _ in
            let gut = (antwort as? HTTPURLResponse)?.statusCode == 200
            DispatchQueue.main.async { fertig(gut ? daten : nil) }
        }.resume()
    }

    /// Läuft der Server schon (zum Beispiel im Terminal), wird er mitbenutzt.
    private func stelleSicher() {
        if startet { return }
        startet = true
        frage("app.webmanifest") { daten in
            if daten != nil { return self.bereit() }
            self.starteServer()
        }
    }

    private func starteServer() {
        let daten = ordner.appendingPathComponent("daten")
        let protokoll = daten.appendingPathComponent("protokoll.txt")
        try? FileManager.default.createDirectory(at: daten, withIntermediateDirectories: true)
        _ = FileManager.default.createFile(atPath: protokoll.path, contents: nil)

        let p = Process()
        p.executableURL = URL(fileURLWithPath: angabe("InselPython"))
        p.arguments = ["server.py"]
        p.currentDirectoryURL = ordner
        var umgebung = ProcessInfo.processInfo.environment
        umgebung["PYTHONUNBUFFERED"] = "1"
        p.environment = umgebung
        if let datei = try? FileHandle(forWritingTo: protokoll) {
            p.standardOutput = datei
            p.standardError = datei
        }
        do {
            try p.run()
            server = p
            warte(40)
        } catch {
            fehler(T("Python liess sich nicht starten: ", "Python could not be started: ") + error.localizedDescription)
        }
    }

    private func warte(_ versuche: Int) {
        frage("app.webmanifest") { daten in
            if daten != nil { return self.bereit() }
            if versuche <= 0 || self.server?.isRunning != true {
                return self.fehler(T("Der Server antwortet nicht. Mehr dazu steht in daten/protokoll.txt.", "The server does not answer. More about it is in daten/protokoll.txt."))
            }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { self.warte(versuche - 1) }
        }
    }

    private func bereit() {
        startet = false
        if !geladen, let url = URL(string: adresse) {
            geladen = true
            ansicht.load(URLRequest(url: url))
        }
    }

    private func fehler(_ text: String) {
        startet = false
        let a = NSAlert()
        a.messageText = T("Die Insel konnte nicht starten", "The island could not start")
        a.informativeText = text + "\n\n" + T("Ordner: ", "Folder: ") + ordner.path
        a.runModal()
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        geladen = false
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        webView.reload()
    }

    // MARK: Fenster

    private func bauFenster() {
        fenster = NSPanel(contentRect: NSRect(x: 0, y: 0, width: 760, height: 290),
                          styleMask: [.titled, .closable, .resizable, .fullSizeContentView],
                          backing: .buffered, defer: false)
        fenster.title = "Insel"
        fenster.titleVisibility = .hidden
        fenster.titlebarAppearsTransparent = true
        fenster.isReleasedWhenClosed = false
        fenster.hidesOnDeactivate = false
        fenster.backgroundColor = NSColor(srgbRed: 0.08, green: 0.15, blue: 0.18, alpha: 1)
        fenster.minSize = NSSize(width: 480, height: 200)
        fenster.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        fenster.delegate = self
        fenster.standardWindowButton(.miniaturizeButton)?.isHidden = true
        fenster.standardWindowButton(.zoomButton)?.isHidden = true
        setzeEbene()

        let einstellung = WKWebViewConfiguration()
        einstellung.applicationNameForUserAgent = "InselFenster"   // die Seite zeigt sich dann kompakt
        let flaeche = NSView(frame: NSRect(x: 0, y: 0, width: 760, height: 290))
        ansicht = WKWebView(frame: flaeche.bounds, configuration: einstellung)
        ansicht.autoresizingMask = [.width, .height]
        ansicht.navigationDelegate = self
        flaeche.addSubview(ansicht)
        let griff = Griff(frame: NSRect(x: 0, y: flaeche.bounds.height - 26, width: flaeche.bounds.width, height: 26))
        griff.autoresizingMask = [.width, .minYMargin]
        flaeche.addSubview(griff)
        fenster.contentView = flaeche

        if !fenster.setFrameUsingName("Insel"), let b = NSScreen.main?.visibleFrame {
            fenster.setFrameOrigin(NSPoint(x: b.maxX - 780, y: b.maxY - 310))
        }
        _ = fenster.setFrameAutosaveName("Insel")
    }

    private func setzeEbene() { fenster.level = vorne ? .floating : .normal }

    func windowShouldClose(_ sender: NSWindow) -> Bool {
        sender.orderOut(nil)     // nur verstecken, die Insel lebt weiter
        sichtbar(false)
        return false
    }

    @objc private func zeige() {
        stelleSicher()
        NSApp.activate(ignoringOtherApps: true)
        fenster.makeKeyAndOrderFront(nil)
        sichtbar(true)
    }

    /// Versteckt zeichnet die Ansicht nichts und fragt nichts ab (spart Strom). Die Insel lebt im Server weiter.
    private func sichtbar(_ ja: Bool) {
        ansicht?.evaluateJavaScript("window.inselSichtbar && inselSichtbar(\(ja))", completionHandler: nil)
    }

    // MARK: Menüleiste

    private func bauSymbol() {
        symbol = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        guard let knopf = symbol.button else { return }
        let bild = NSImage(systemSymbolName: "pawprint.fill", accessibilityDescription: "Insel")
        bild?.isTemplate = true
        knopf.image = bild
        knopf.imagePosition = .imageLeft
        knopf.toolTip = "Insel"
        knopf.target = self
        knopf.action = #selector(klick)
        _ = knopf.sendAction(on: [.leftMouseUp, .rightMouseUp])
    }

    @objc private func klick() {
        let e = NSApp.currentEvent
        if e?.type == .rightMouseUp || e?.modifierFlags.contains(.control) == true {
            symbol.menu = auswahl()
            symbol.button?.performClick(nil)
            symbol.menu = nil
        } else if fenster.isVisible {
            fenster.orderOut(nil)
            sichtbar(false)
        } else {
            zeige()
        }
    }

    private func punkt(_ titel: String, _ aktion: Selector, an: Bool = false, nummer: Int = 0) -> NSMenuItem {
        let p = NSMenuItem(title: titel, action: aktion, keyEquivalent: "")
        p.target = self
        p.state = an ? .on : .off
        p.tag = nummer
        return p
    }

    private func auswahl() -> NSMenu {
        let m = NSMenu()
        m.addItem(punkt(T("Insel zeigen", "Show island"), #selector(zeige)))
        m.addItem(.separator())
        m.addItem(punkt(T("Kleines Fenster", "Small window"), #selector(groesse(_:)), nummer: 620))
        m.addItem(punkt(T("Mittleres Fenster", "Medium window"), #selector(groesse(_:)), nummer: 860))
        m.addItem(punkt(T("Grosses Fenster", "Large window"), #selector(groesse(_:)), nummer: 1200))
        m.addItem(punkt(T("Immer im Vordergrund", "Always on top"), #selector(wechsleVorne), an: vorne))
        m.addItem(.separator())
        if #available(macOS 13.0, *) {
            m.addItem(punkt(T("Beim Anmelden starten", "Open at login"), #selector(wechsleAnmeldung), an: SMAppService.mainApp.status == .enabled))
        }
        m.addItem(punkt(T("Im Browser öffnen", "Open in browser"), #selector(browser)))
        m.addItem(.separator())
        m.addItem(punkt(T("Insel beenden", "Quit island"), #selector(beenden)))
        return m
    }

    @objc private func groesse(_ p: NSMenuItem) {
        zeige()
        let b = CGFloat(p.tag), h = (b * 0.38).rounded()
        var r = fenster.frame
        r = NSRect(x: r.maxX - b, y: r.maxY - h, width: b, height: h)
        if let s = (fenster.screen ?? NSScreen.main)?.visibleFrame {
            r.origin.x = max(s.minX, min(r.origin.x, s.maxX - b))
            r.origin.y = max(s.minY, min(r.origin.y, s.maxY - h))
        }
        fenster.setFrame(r, display: true, animate: true)
    }

    @objc private func wechsleVorne() {
        merker.set(!vorne, forKey: "vorne")
        setzeEbene()
    }

    @objc private func wechsleAnmeldung() {
        if #available(macOS 13.0, *) {
            do {
                if SMAppService.mainApp.status == .enabled {
                    try SMAppService.mainApp.unregister()
                } else {
                    try SMAppService.mainApp.register()
                }
            } catch {
                let a = NSAlert()
                a.messageText = T("Das liess sich nicht ändern", "That could not be changed")
                a.informativeText = error.localizedDescription
                a.runModal()
            }
        }
    }

    @objc private func browser() {
        if let url = URL(string: adresse) { NSWorkspace.shared.open(url) }
    }

    @objc private func beenden() { NSApp.terminate(nil) }

    /// Zeigt neben dem Symbol, wie viele ungelesene Zettel es geschrieben hat.
    @objc private func schauNachPost() {
        if fenster.isVisible { return }      // das offene Fenster zeigt die Zettel selbst an
        frage("api/ungelesen") { daten in
            var zahl = 0
            if let d = daten, let o = try? JSONSerialization.jsonObject(with: d) as? [String: Any] {
                zahl = o["ungelesen"] as? Int ?? 0
            }
            self.symbol.button?.title = zahl > 0 ? " \(zahl)" : ""
        }
    }

    /// Ohne dieses Menü gingen Cmd+C und Cmd+V in den Textfeldern nicht.
    private func bauMenue() {
        let haupt = NSMenu()
        let app = NSMenuItem(), appMenue = NSMenu()
        appMenue.addItem(NSMenuItem(title: T("Insel beenden", "Quit island"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q"))
        app.submenu = appMenue
        haupt.addItem(app)
        let bearbeiten = NSMenuItem(), menue = NSMenu(title: T("Bearbeiten", "Edit"))
        menue.addItem(NSMenuItem(title: T("Ausschneiden", "Cut"), action: #selector(NSText.cut(_:)), keyEquivalent: "x"))
        menue.addItem(NSMenuItem(title: T("Kopieren", "Copy"), action: #selector(NSText.copy(_:)), keyEquivalent: "c"))
        menue.addItem(NSMenuItem(title: T("Einsetzen", "Paste"), action: #selector(NSText.paste(_:)), keyEquivalent: "v"))
        menue.addItem(NSMenuItem(title: T("Alles auswählen", "Select all"), action: #selector(NSText.selectAll(_:)), keyEquivalent: "a"))
        menue.addItem(NSMenuItem(title: T("Fenster schliessen", "Close window"), action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w"))
        bearbeiten.submenu = menue
        haupt.addItem(bearbeiten)
        NSApp.mainMenu = haupt
    }
}

let app = NSApplication.shared
let insel = InselApp()
app.delegate = insel
app.setActivationPolicy(.accessory)
app.run()
