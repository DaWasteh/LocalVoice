# Changelog

## v0.4.0 — 2026-12-11

### Neue Modelle & automatische Modellerkennung
- **Erweiterter Whisper-Katalog:** `Large v3 Turbo Q8` (~874 MB), `Medium Q8` (~823 MB) und `Small Q8` (~265 MB) direkt in den Einstellungen mit SHA-256-Prüfung herunterladbar.
- **Automatische Erkennung lokaler Modelle:** Eigene `.bin`- und `.gguf`-Whisper-Dateien im Ordner `models/` werden automatisch erkannt, in den Einstellungen gelistet (mit Aktualisieren-Button `↻`) und beim Neustart erhalten. VAD-Dateien (`ggml-silero-*`) und unvollständige `.part`-Dateien werden ausgefiltert; Pfad-Traversal bleibt blockiert.
- **Klarausgabe von GPU- und Modellname:** Das Hauptfenster zeigt jetzt den tatsächlichen Vulkan-GPU-Namen (z. B. `AMD Radeon AI PRO R9700 · Vulkan 1`) sowie den lesbaren Modellnamen an.

### Fehlerbehebungen & Oberfläche
- **Linux / Headless-CI-Startfehler behoben:** `sounddevice` (PortAudio) wird in `localvoice/audio.py` erst bei tatsächlicher Mikrofonabfrage bzw. Aufnahme geladen, statt bereits beim Modulimport. Damit scheitern Start und Tests nicht mehr, wenn kein PulseAudio-/PipeWire-Server erreichbar ist.
- **Kontrast- und Theme-Feinschliff:** Verbesserte Darstellung von `QTabBar`, `QComboBox`-Dropdowns und `QSpinBox`-Schaltflächen im dunklen und hellen Design.
- **Download-Dateinamen:** Temporäre `.part`- und `.integrity.json`-Dateien hängen an den vollständigen Dateinamen an, statt Endungen zu ersetzen.

## v0.3.3 — 2026-10-03

### Fehlerbehebungen
- **Strg+Alt+Leertaste unter Ubuntu/Wayland:** Globale Tastenkürzel werden jetzt über das native GlobalShortcuts-Portal registriert, statt unter Wayland grundsätzlich abgelehnt. Unterstützt Start/Stopp und Push-to-talk; Gedrückthalten löst nicht mehrfach aus.
- Einrichtung/Freigabe erfolgt im Hintergrund, ohne die Oberfläche zu blockieren. Abgelehnte oder fehlende Desktop-Unterstützung wird angezeigt; der Aufnahme-Button bleibt nutzbar. Beim Beenden wird die Portal-Sitzung geschlossen.
- Nur Ereignisse der eigenen Portal-Sitzung und des echten Desktop-Dienstes werden verarbeitet. Späte Ereignisse einer bereits geschlossenen Registrierung werden ignoriert.
- Linux benötigt zusätzlich `dbus-next` (in den Installationsabhängigkeiten enthalten). Windows bleibt bei nativen APIs, X11/macOS bei `pynput`; dort wird nun auch der Registrierungsstatus gesetzt.
- Wayland-Texteinfügen bleibt unverändert nicht unterstützt; Transkript kopieren verwenden.

### Prüfungen
- Automatisierte Portal-Protokolltests für Antworten vor Methodenrückkehr, Ablehnung, leere Bindung, Abbruch, Aufräumen, fremde Ereignisse und Tastaturwiederholung.
- Nativer Ubuntu/GNOME-50-Wayland-Test: virtuelle Tastatur → Desktop-Portal → GUI, Start/Stopp und Push-to-talk einschließlich Gedrückthalten; ohne Fensteraktivierung. Mikrofon/Whisper waren dabei ersetzt, es wurde kein Audio aufgenommen.

## v0.3.2 — 2026-10-03

### Fehlerbehebungen
- **Autostart auf allen drei Desktop-Plattformen:** Linux nutzt einen XDG-Autostart-Eintrag (X11 und Wayland), macOS einen LaunchAgent. Der bestehende Windows-Registry-Autostart bleibt unverändert.
- Die Einstellung heißt jetzt **„Mit Anmeldung starten (im Infobereich)“** und ist auch auf Linux/macOS verfügbar. Ohne Infobereich wird das Fenster angezeigt.
- Unter Wayland verhindert ein nicht verfügbarer globaler Hotkey nicht mehr das Speichern anderer Einstellungen, solange die Tastenkombination unverändert bleibt.
- Autostart berücksichtigt virtuelle Python-Umgebungen, Leerzeichen/Sonderzeichen und verschobene Programmordner. Einträge werden atomar aktualisiert und beim Ausschalten entfernt.

### Prüfungen und Release
- Regressionstests für An-/Ausschalten, Pfadwechsel, Schreibfehler und die Windows-Befehlszeile; Linux-Einträge werden zusätzlich mit dem echten Desktop-Parser gestartet, macOS-Plists mit `plutil` geprüft.
- Manueller Windows-Paket-Workflow mit eigenem PyInstaller-Bootloader, Versionsressource und Starttest des entpackten Release-ZIPs. Die unveränderte Whisper-Runtime aus v0.3.1 wird SHA-256-geprüft übernommen.

## v0.3.1 — 2026-10-03

Schwerpunkt: weniger Fehlalarme von Virenscannern. Microsoft Defender hatte `LocalVoice.exe` aus v0.3.0 als `Trojan:Win32/Sabsik.EN.A!ml` eingestuft und samt Autostart-Eintrag und Verknüpfung entfernt.

### Release
- `LocalVoice.exe` trägt jetzt Versions- und Herausgeberangaben (Produktname, Version, Copyright) in den Dateieigenschaften.
- `Setup.ps1` kompiliert den PyInstaller-Bootloader selbst, statt den vorkompilierten zu verwenden, der auch in Schadsoftware steckt und deshalb häufig erkannt wird.
- Die EXE ist weiterhin nicht codesigniert. Ein Fehlalarm ist damit unwahrscheinlicher, aber nicht ausgeschlossen; das README beschreibt, was dann zu tun ist.

## v0.3.0 — 2026-09-23

Erste öffentliche Version. Schwerpunkt: Kein diktierter Text und kein aufgenommenes Audio geht mehr still verloren.

### Fehlerbehebungen
- **10-Minuten-Limit:** Die Aufnahme stoppt jetzt automatisch und wird transkribiert. Bisher wurde im Modus „Am Ende schreiben“ die gesamte Aufnahme verworfen.
- **Audio-Aussetzer:** Ein einzelner Puffer-Überlauf bricht die Aufnahme nicht mehr ab und verwirft nichts mehr. Es erscheint nur ein Hinweis, die Stelle zu prüfen.
- **Direktes Diktieren:** Scheitert das Einfügen (z. B. weil das Fenster gewechselt wurde), läuft Aufnahme und Erkennung weiter. Der Text landet vollständig im Transkript. Bisher endete die Aufnahme und das restliche Audio ging verloren.
- **Zwischenablage:** Zwei Einfügungen kurz hintereinander überschreiben die ursprüngliche Zwischenablage nicht mehr mit dem ersten Diktatabschnitt. Die Wiederherstellung wartet 2 statt 0,75 Sekunden, damit langsame Zielprogramme (z. B. Remote Desktop) nicht den alten Inhalt einfügen.
- **Whisper-Prozess:** Stürzt LocalVoice ab oder wird es im Task-Manager beendet, endet `whisper-server.exe` jetzt mit (Windows-Job-Objekt) und belegt keinen RAM/VRAM mehr.
- **Modell-Download:** Ein Fehler ohne Meldungstext (z. B. Datei nicht mehr auf Hugging Face) wurde als „Download vollständig“ angezeigt.
- Fehler in der Audioverarbeitung werden gemeldet, statt die Aufnahme stumm hängen zu lassen.

### Verbesserungen
- Erster Start wählt automatisch eine dedizierte GPU, sonst eine integrierte, sonst die CPU (bisher fest „Vulkan 0“).
- CPU-Threads richten sich nach dem Prozessor (2–8) statt fest 8.
- Hotkeys aus Shift + Buchstabe/Leertaste werden abgelehnt, weil sie normales Tippen blockieren würden.
- Taskleiste und Desktop werden nie als Diktierziel gemerkt.
- Autostart-Eintrag wird nach einem Umzug des Ordners beim nächsten Start automatisch aktualisiert.
- Einstellungsdialoge werden nach dem Schließen freigegeben.

### Release
- `Build.ps1` erzeugt zusätzlich `dist/LocalVoice-v<version>-windows-x64.zip` mit SHA-256-Datei. Die Visual-C++-Laufzeit für `whisper-server.exe` liegt bei, eine separate VC++-Installation ist nicht mehr nötig.
- `scripts/check_portable.py --package` prüft das fertige ZIP in einem frischen Ordner mit echter Erkennung.
- README, Tests und Drittanbieter-Hinweise für die Veröffentlichung überarbeitet.

## v0.2.0 — 2026-09-22

### Bedienung
- Stabile Listen-Popups statt Qt-Menü-Popups: keine Positionierung relativ zum ausgewählten Eintrag, kein automatisches Randscrollen beim Darüberfahren.
- Explizite Zeilenhöhen/Viewport-Mindesthöhe verhindern abgeschnittene oder verschobene Maus-Trefferbereiche; alle Dropdowns verwenden denselben Fix.
- Mausrad über einer geschlossenen Auswahl ändert nicht mehr versehentlich Diktiermodus, Mikrofon oder Modell. Tastatursteuerung und Scrollen der offenen Liste bleiben möglich.
- Versionsnummer im Fenstertitel, Footer und EXE-Diagnosebericht.

### Schnellere erste Vorschau
- Standard-Ziel **4 statt 8 Sekunden**. Erster Abschnitt an einer Pause ab 2 Sekunden oder spätestens nach 4 Sekunden; spätere Abschnitte an einer Pause ab Zielzeit oder spätestens Ziel + 2 Sekunden.
- Modell/Audio-Resampler werden parallel zur Aufnahme geladen, nicht erst beim ersten fertigen Abschnitt.
- Bis zu 400 Zeichen Erkennungskontext ausschließlich aus der aktuellen Aufnahme helfen beim Satzanschluss. VAD und Digitalstille-Sperre bleiben aktiv.
- Bereits wartende Audioblöcke werden auf langsamer Hardware verlustfrei zusammengefasst (maximal 30 Sekunden pro zusammengefasstem Vorschauauftrag). Keine doppelten Audiosamples/Text-Einfügungen durch Audioüberlappung.
- Einstellbarer Bereich 2–20 Sekunden; 4–6 Sekunden empfohlen, 2 Sekunden experimentell. Rechenzeit kommt zur Pufferdauer hinzu; vollständige Sätze sind bei kurzen Ausschnitten nicht garantiert.
- Ein alter gespeicherter Standardwert von 8 Sekunden wird auf 4 migriert. Andere Zeitwerte und alle übrigen Einstellungen bleiben erhalten. Bewusst in v0.2 gespeicherte 8 Sekunden bleiben erhalten.

### Prüfungen
- Zusätzliche Regressionstests für Maus-Hitboxen, Popup-Position, Tastatur/Mausrad, Einstellungs-Migration, Audioerhaltung, Kontextbegrenzung und Zusammenfassung wartender Abschnitte.
- Native Dropdown-Prüfung bei normaler und 150%-Skalierung.
- Turbo-Vergleich mit englischen/deutschen Sprachproben sowie eine zeitgetreu eingespeiste deutsche Aufnahme durch GUI → Recorder → Whisper → Editor. Details und Grenzen in `TESTING.md`.

## v0.1.0 — 2026-09-22

Erste Windows-Version auf Python 3.14: Whisper/Silero, Aufnahme, globaler Hotkey/PTT, finales und segmentiertes Diktat, editierbares Transkript, direktes Einfügen, Tray/Autostart, Themes, Modell-/CPU-/GPU-/Mikrofonauswahl, geprüftes Herunterladen, Logo und portable EXE.
