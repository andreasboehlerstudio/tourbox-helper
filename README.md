# TourBox Helper

TourBox Helper ist ein Desktop-Prototyp für Presets in TourBox Console. Er erkennt lokal installierte Programme, zeigt passende Vorlagen und hilft bei der Installation, Verknüpfung und Belegungsprüfung.

[Projektseite und Screenshots](https://andreasboehlerstudio.github.io/tourbox-helper/) · [English website](https://andreasboehlerstudio.github.io/tourbox-helper/en/) · [Aktuelles Paket](https://github.com/andreasboehlerstudio/tourbox-helper/releases/latest) · [Projekt unterstützen](https://github.com/sponsors/andreasboehlerstudio?frequency=one-time)

![TourBox Helper mit einer Blender-Belegung und der Geräteansicht](docs/assets/blender-dark.webp)

## Funktionen

- Starter-Kit und TourBox-Galerie für erkannte Programme. Eigene Preset-Dateien und weitere Quellen lassen sich ergänzen.
- Direktimport und App-Verknüpfung für unterstützte Console-Versionen und Desktop-Presets. Andere Dateien können für den Import in TourBox Console vorbereitet werden.
- Offizielle Photoshop-Profile aus der installierten Console. Der Pinsel-Fix passt bekannte englische Kürzel für Pinselgröße und Pinselhärte auf QWERTZ, AZERTY und JIS an.
- Prüfung erkannter Pinselbelegungen in Photoshop und Tastenkürzelabgleich für Blender.
- Sechs Oberflächensprachen, System-Tastaturerkennung, lokale Programmsymbole sowie helle und dunkle Darstellung.
- Automatische Download-Prüfung abonnierter Quellen. Die Aktivierung einer neuen Preset-Version erfolgt in der App.

## Start

Das Release enthält den macOS-Launcher für Apple Silicon und Intel sowie den Start für Windows x64. Entpacke das gesamte ZIP.

| Plattform | Start | Voraussetzungen |
| --- | --- | --- |
| macOS | **TourBox Helper.app** | Python 3 und eine separat installierte TourBox Console |
| Windows x64 | **Start Windows.cmd** | Microsoft Edge WebView2 Runtime und eine separat installierte TourBox Console |

Der Direktimport wurde auf macOS mit TourBox Console **5.12.1** geprüft. Die Windows-Integration ist auf die reguläre Console **5.13.0** abgestimmt. Das offizielle Windows-Photoshop-Preset mit Farbpaletten importierst du über **Import vorbereiten** in der Console. Der Test mit physischer TourBox-Hardware unter Windows steht aus.

Weitere Details stehen in [START.md](START.md).

## Entwicklung

Für die gemeinsame Oberfläche kannst du den lokalen Python-Dienst mit einem separaten Profilordner starten:

```bash
python3 app.py --data-dir ./dist/development
```

Der Dienst bindet sich an `127.0.0.1`. Ein nativer Import braucht den jeweiligen Desktop-Launcher und eine unterstützte, eingerichtete TourBox Console.

Auf macOS mit Swift-Command-Line-Tools lässt sich das vollständige Release-Paket erstellen:

```bash
python3 scripts/build_package.py
```

Das Skript baut die Universal-App, lädt den Windows-x64-Runtime und erstellt `dist/TourBox-Helper.zip`. Über `--windows-runtime` kannst du einen vorhandenen Paket-Runtime wiederverwenden. Die statische GitHub-Pages-Seite liegt unter [docs/](docs/).

Der mitgelieferte Parser `tourbox_preset` steht unter seiner [MIT-Lizenz](vendor/LICENSE). Die Programm-Icons kommen aus den lokalen Installationen.
