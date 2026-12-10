import AppKit
import WebKit

private let consoleBundleIdentifier = "com.tourbox.ui.launch"

private final class Launcher: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    private let client = LibraryClient()
    private let resources: URL
    private let dataDirectory: String?
    private let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1080, height: 730),
                                  styleMask: [.titled, .closable, .miniaturizable, .resizable],
                                  backing: .buffered, defer: false)
    private var statusItem: NSStatusItem?
    private var browser: WKWebView?
    private var ending = false
    private let menuTitles = [
        "de": ["Profile öffnen", "Beenden", "Bearbeiten", "Ausschneiden", "Kopieren", "Einfügen", "Alles auswählen", "Preset-Bibliothek wird geöffnet …", "Erneut starten"],
        "en": ["Open presets", "Quit", "Edit", "Cut", "Copy", "Paste", "Select All", "Opening preset library…", "Try again"],
        "fr": ["Ouvrir les profils", "Quitter", "Édition", "Couper", "Copier", "Coller", "Tout sélectionner", "Ouverture de la bibliothèque de profils…", "Réessayer"],
        "es": ["Abrir preajustes", "Salir", "Edición", "Cortar", "Copiar", "Pegar", "Seleccionar todo", "Abriendo la biblioteca de preajustes…", "Reintentar"],
        "it": ["Apri preset", "Esci", "Modifica", "Taglia", "Copia", "Incolla", "Seleziona tutto", "Apertura della libreria dei preset…", "Riprova"],
        "pt": ["Abrir predefinições", "Sair", "Editar", "Recortar", "Copiar", "Colar", "Selecionar tudo", "Abrindo a biblioteca de predefinições…", "Tentar novamente"],
    ]
    private lazy var language = Locale.preferredLanguages
        .compactMap { $0.split(separator: "-").first.map(String.init) }
        .first { menuTitles[$0] != nil } ?? "en"

    init(resources: URL, dataDirectory: String?) {
        self.resources = resources
        self.dataDirectory = dataDirectory
        super.init()
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        window.title = "TourBox Helper"
        window.minSize = NSSize(width: 720, height: 470)
        window.isReleasedWhenClosed = false
        window.setFrameAutosaveName("TourBoxProfileWindow")
        setupMenus()
        show()
        client.onReady = { [weak self] in self?.showLibrary() }
        client.onFailure = { [weak self] message in self?.showFailure(message) }
        start()
    }

    private func setupMenus() {
        let titles = menuTitles[language] ?? menuTitles["en"]!
        let main = NSMenu()
        let application = NSMenuItem()
        main.addItem(application)
        let actions = NSMenu()
        actions.addItem(withTitle: titles[0], action: #selector(show), keyEquivalent: "")
        actions.items.last?.target = self
        actions.addItem(.separator())
        actions.addItem(withTitle: titles[1], action: #selector(NSApplication.terminate(_:)),
                        keyEquivalent: "q")
        application.submenu = actions
        let edit = NSMenuItem()
        main.addItem(edit)
        let editing = NSMenu(title: titles[2])
        editing.addItem(withTitle: titles[3], action: #selector(NSText.cut(_:)), keyEquivalent: "x")
        editing.addItem(withTitle: titles[4], action: #selector(NSText.copy(_:)), keyEquivalent: "c")
        editing.addItem(withTitle: titles[5], action: #selector(NSText.paste(_:)), keyEquivalent: "v")
        editing.addItem(withTitle: titles[6], action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
        edit.submenu = editing
        NSApplication.shared.mainMenu = main

        let item = statusItem ?? NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        item.button?.image = NSImage(systemSymbolName: "slider.horizontal.3", accessibilityDescription: "TourBox Helper")
        item.button?.toolTip = "TourBox Helper"
        let menu = NSMenu()
        menu.addItem(withTitle: titles[0], action: #selector(show), keyEquivalent: "").target = self
        menu.addItem(withTitle: titles[1], action: #selector(NSApplication.terminate(_:)), keyEquivalent: "")
        item.menu = menu
        statusItem = item
    }

    @objc private func show() {
        NSApplication.shared.activate(ignoringOtherApps: true)
        window.makeKeyAndOrderFront(nil)
    }

    @objc private func start() {
        showMessage(menuTitles[language]![7], retry: false)
        client.start(resourceDirectory: resources, dataDirectory: dataDirectory)
    }

    private func showFailure(_ message: String) {
        if !ending { showMessage(message, retry: true) }
    }

    private func showMessage(_ text: String, retry: Bool) {
        let label = NSTextField(wrappingLabelWithString: text)
        label.alignment = .center
        let stack = NSStackView()
        stack.orientation = .vertical
        stack.alignment = .centerX
        stack.spacing = 15
        stack.addArrangedSubview(label)
        if retry { stack.addArrangedSubview(NSButton(title: menuTitles[language]![8], target: self, action: #selector(start))) }
        let container = NSView()
        stack.translatesAutoresizingMaskIntoConstraints = false
        container.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: container.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: container.centerYAnchor),
            stack.widthAnchor.constraint(lessThanOrEqualToConstant: 470),
        ])
        window.contentView = container
    }

    private func showLibrary() {
        guard let address = client.baseURL else { return }
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .nonPersistent()
        configuration.userContentController.add(self, name: "appearance")
        configuration.userContentController.add(self, name: "language")
        let view = WKWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = self
        view.uiDelegate = self
        window.contentView = view
        browser = view
        view.load(URLRequest(url: address))
    }

    func userContentController(_ contentController: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, let preference = message.body as? String else { return }
        if message.name == "language" {
            if menuTitles[preference] != nil, language != preference {
                language = preference
                setupMenus()
            }
            return
        }
        switch preference {
        case "dark": window.appearance = NSAppearance(named: .darkAqua)
        case "light": window.appearance = NSAppearance(named: .aqua)
        case "system": window.appearance = nil
        default: break
        }
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        show()
        return true
    }

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        if ending || client.process?.isRunning != true { return .terminateNow }
        ending = true
        client.stop { sender.reply(toApplicationShouldTerminate: true) }
        return .terminateLater
    }

    func webView(_ view: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let address = action.request.url, let local = client.baseURL else {
            decisionHandler(.cancel)
            return
        }
        guard address.scheme == local.scheme, address.host == local.host, address.port == local.port else {
            if action.navigationType == .linkActivated, address.scheme == "https" {
                NSWorkspace.shared.open(address)
            }
            decisionHandler(.cancel)
            return
        }
        if #available(macOS 11.3, *), action.shouldPerformDownload {
            decisionHandler(.download)
        } else {
            decisionHandler(.allow)
        }
    }

    func webView(_ view: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        showFailure(error.localizedDescription)
    }

    @available(macOS 11.3, *)
    func webView(_ view: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }
}

@available(macOS 11.3, *)
extension Launcher: WKDownloadDelegate {
    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String,
                  completionHandler: @escaping (URL?) -> Void) {
        let picker = NSSavePanel()
        picker.nameFieldStringValue = suggestedFilename
        picker.beginSheetModal(for: window) { answer in
            completionHandler(answer == .OK ? picker.url : nil)
        }
    }
}

@main
struct TourBoxLauncher {
    static func main() {
        let inputs = CommandLine.arguments
        if let index = inputs.firstIndex(of: "--application-icon"), inputs.indices.contains(index + 1) {
            let path = inputs[index + 1]
            guard path.lowercased().hasSuffix(".app"), FileManager.default.fileExists(atPath: path) else { exit(1) }
            let icon = NSWorkspace.shared.icon(forFile: path)
            let size = NSSize(width: 64, height: 64)
            let scaled = NSImage(size: size, flipped: false) { rect in
                icon.draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1)
                return true
            }
            guard let tiff = scaled.tiffRepresentation, let bitmap = NSBitmapImageRep(data: tiff),
                  let png = bitmap.representation(using: .png, properties: [:]) else { exit(1) }
            FileHandle.standardOutput.write(png)
            exit(0)
        }
        let running = { NSRunningApplication.runningApplications(withBundleIdentifier: consoleBundleIdentifier) }
        if inputs.contains("--console-running") { exit(running().isEmpty ? 1 : 0) }
        if inputs.contains("--console-stop") { exit(running().allSatisfy { $0.terminate() } ? 0 : 1) }
        if let index = inputs.firstIndex(of: "--console-start"), inputs.indices.contains(index + 1) {
            let url = URL(fileURLWithPath: inputs[index + 1])
            guard Bundle(url: url)?.bundleIdentifier == consoleBundleIdentifier else { exit(1) }
            let configuration = NSWorkspace.OpenConfiguration()
            configuration.activates = false
            NSWorkspace.shared.openApplication(at: url, configuration: configuration) { app, _ in
                exit(app == nil ? 1 : 0)
            }
            RunLoop.main.run()
            exit(1)
        }
        let app = NSApplication.shared
        app.setActivationPolicy(.accessory)
        let data = inputs.firstIndex(of: "--data-dir").flatMap { index in
            inputs.indices.contains(index + 1) ? inputs[index + 1] : nil
        }
        guard let resources = Bundle.main.resourceURL else { return }
        let launcher = Launcher(resources: resources, dataDirectory: data)
        app.delegate = launcher
        app.run()
        withExtendedLifetime(launcher) {}
    }
}
