import Foundation

final class LibraryClient {
    var onReady: (() -> Void)?
    var onFailure: ((String) -> Void)?
    private(set) var baseURL: URL?
    private(set) var process: Process?
    private var startupData = Data()
    private var stopping = false
    private let session = URLSession(configuration: .ephemeral)

    func start(resourceDirectory: URL, dataDirectory: String?) {
        if process?.isRunning == true {
            if baseURL != nil { onReady?() }
            return
        }
        stopping = false
        baseURL = nil
        startupData.removeAll()

        let python = URL(fileURLWithPath: "/usr/bin/python3")
        let script = resourceDirectory.appendingPathComponent("app.py")
        guard let launcher = Bundle.main.executableURL,
              FileManager.default.isExecutableFile(atPath: python.path),
              FileManager.default.fileExists(atPath: script.path) else {
            onFailure?("Der lokale Preset-Dienst fehlt. Öffne die App aus dem vollständig entpackten Paket.")
            return
        }

        let child = Process()
        child.executableURL = python
        child.arguments = [script.path, "--no-browser"] + (dataDirectory.map { ["--data-dir", $0] } ?? [])
        child.environment = ProcessInfo.processInfo.environment.merging([
            "PYTHONDONTWRITEBYTECODE": "1", "PROFILE_TOURBOX_EXECUTABLE": launcher.path,
        ]) { _, supplied in supplied }
        let output = Pipe()
        child.standardOutput = output
        child.standardError = FileHandle.nullDevice
        let pipe = output.fileHandleForReading
        pipe.readabilityHandler = { [weak self, weak child] handle in
            let bytes = handle.availableData
            if bytes.isEmpty {
                handle.readabilityHandler = nil
                return
            }
            DispatchQueue.main.async {
                guard let self, self.process === child, self.baseURL == nil else { return }
                self.accept(bytes)
            }
        }
        child.terminationHandler = { [weak self] terminated in
            DispatchQueue.main.async {
                guard let self, self.process === terminated, !self.stopping else { return }
                if terminated.terminationStatus != 0 {
                    self.baseURL = nil
                    self.onFailure?("Der lokale Preset-Dienst wurde beendet. Du kannst ihn erneut starten.")
                } else if self.baseURL != nil {
                    self.onFailure?("Der lokale Preset-Dienst wurde beendet.")
                }
            }
        }
        do {
            try child.run()
            process = child
        } catch {
            pipe.readabilityHandler = nil
            onFailure?("Der Preset-Dienst konnte nicht starten. Prüfe, ob Python 3 auf dem Mac verfügbar ist.")
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 10) { [weak self, weak child] in
            guard let self, self.process === child, self.baseURL == nil, !self.stopping else { return }
            if self.process?.isRunning == true { self.process?.terminate() }
            self.onFailure?("Der Preset-Dienst antwortet nicht. Du kannst den Start wiederholen.")
        }
    }

    private func accept(_ bytes: Data) {
        startupData.append(bytes)
        guard let end = startupData.firstIndex(of: 10),
              let line = String(data: startupData[..<end], encoding: .utf8),
              let address = URL(string: line.trimmingCharacters(in: .whitespacesAndNewlines)),
              address.scheme == "http", address.host == "127.0.0.1",
              address.port != nil, address.path == "/" else { return }
        baseURL = address
        onReady?()
    }

    func stop(_ completion: @escaping () -> Void) {
        stopping = true
        guard let process, process.isRunning, let baseURL else { completion(); return }
        let endpoint = baseURL.appendingPathComponent("api")
        process.terminationHandler = { _ in DispatchQueue.main.async(execute: completion) }
        session.dataTask(with: endpoint.appendingPathComponent("state")) { [session] bytes, _, _ in
            guard let bytes, let state = try? JSONSerialization.jsonObject(with: bytes) as? [String: Any],
                  let token = state["token"] as? String else {
                if process.isRunning { process.terminate() }
                return
            }
            var request = URLRequest(url: endpoint.appendingPathComponent("quit"), timeoutInterval: 5)
            request.httpMethod = "POST"
            request.setValue(token, forHTTPHeaderField: "X-Profile-Token")
            request.httpBody = Data("{}".utf8)
            session.dataTask(with: request) { _, response, _ in
                if (response as? HTTPURLResponse)?.statusCode != 200, process.isRunning { process.terminate() }
            }.resume()
        }.resume()
    }
}
