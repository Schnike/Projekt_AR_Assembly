# AR Assembly

Prototyp eines AR-Montageassistenten für eine Montagewerkbank mit **Kamera** und **Beamer**.

Ablauf:

1. **QR-Code scannen**: Die Kamera erkennt den QR-Code des Werkstücks und wählt damit die passende Produktvariante.
2. **Arbeitsschritte anzeigen**: Das Beamer-Fenster zeigt die Montageschritte nacheinander an, danach einen Fertig-Bildschirm.
3. **Per Geste weiterschalten**: Die Hand- und Gestenerkennung (MediaPipe) läuft im Hintergrund. 👍 heißt nächster Schritt, 👎 heißt vorheriger Schritt. Alternativ geht das auch mit der Tastatur.
4. **BeamerMapper** (Spezialmodus): Hier misst man von Hand ein, wie das Beamerbild auf der Werkbank liegt.

## Voraussetzungen

- Windows, macOS oder Linux (entwickelt und getestet unter Windows 11)
- Python 3.14 (aktuell verwendet). Bei Installationsproblemen mit `mediapipe` Python 3.11 oder 3.12 nutzen.
- Eine angeschlossene Webcam
- Optional ein Beamer als zweiter Bildschirm

## Installation

### 1. Virtuelle Umgebung erstellen und aktivieren

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Bibliotheken installieren

```bash
pip install mediapipe opencv-python qreader qrcode numpy
```

`qreader` installiert automatisch `ultralytics` und `torch` mit. Beim **ersten QR-Scan** lädt QReader außerdem sein Erkennungsmodell herunter, etwa 7 MB. Dafür braucht man einmalig Internet.

`tkinter` für das Beamer-Fenster ist bei Python normalerweise schon dabei.

### 3. Modelldatei für die Gestenerkennung herunterladen

Die Datei `gesture_recognizer.task` gehört nicht zum Paket und ist auch nicht im Repository (siehe `.gitignore`). Sie muss im selben Ordner wie `hand_tracking.py` liegen.

PowerShell:

```powershell
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task" -OutFile "gesture_recognizer.task"
```

macOS / Linux:

```bash
curl -L -o gesture_recognizer.task https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task
```

## Projektstruktur

```text
Projekt_AR_Assembly/
├── main.py                  # Einstieg: QR-Scan -> Variante wählen -> Beamer starten
├── qr_reader.py             # QR-Code-Erkennung (Kamera) + QR-Codes erzeugen
├── beamer.py                # Beamer-Fenster mit den Arbeitsschritten
├── hand_tracking.py         # Hand-/Gestenerkennung im Hintergrund-Thread
├── beamer_mapper.py         # BeamerMapper: Pfeil verschieben/drehen/skalieren
├── camera.py                # Gemeinsame Kamera-Einstellungen
├── mapping.json             # Gespeichertes Mapping (wird vom BeamerMapper erzeugt)
├── gesture_recognizer.task  # MediaPipe-Modell (muss heruntergeladen werden)
├── image/
│   ├── QR01.png             # Test-QR-Codes für die drei Varianten
│   ├── QR02.png
│   └── QR03.png
└── README.md
```

## Starten

```bash
python main.py
```

1. Das Fenster **QR_Reader** öffnet sich. Halte einen der Test-QR-Codes aus `image/` in die Kamera.
2. Nach dem Erkennen öffnet sich das **Beamer**-Fenster mit Schritt 1, und das Fenster **Hand Tracking** zeigt die Kamera mit dem Handskelett.
3. Mit 👍 oder den Pfeiltasten schaltest du durch die Schritte bis zum Fertig-Bildschirm.

### Steuerung

| Fenster | Eingabe | Aktion |
|---|---|---|
| QR_Reader | **ESC** | Abbrechen |
| QR_Reader | **Strg + D** | BeamerMapper öffnen |
| Beamer | 👍 `Thumb_Up` oder **Pfeil rechts** | Nächster Schritt |
| Beamer | 👎 `Thumb_Down` oder **Pfeil links** | Vorheriger Schritt |
| Beamer | **ESC** | Beenden |
| Hand Tracking | **ESC** | Gestenerkennung beenden |

Eine Geste zählt erst, wenn sie etwa 0,4 s stabil gehalten wird. Ein gehaltener Daumen schaltet nur **einen** Schritt weiter. Für den nächsten Schritt nimmst du die Hand kurz weg und zeigst die Geste erneut. Die Werte stehen als `MIN_SCORE` und `HOLD_SECONDS` in `hand_tracking.py`.

Die Pfeiltasten funktionieren nur, wenn das Beamer-Fenster den Fokus hat. Klicke dafür einmal hinein.

## Testdaten / Varianten

Die Varianten und ihre Arbeitsschritte stehen in `main.py` im Dictionary `VARIANTEN`. Der Schlüssel ist der Text im QR-Code:

| QR-Code | Inhalt |
|---|---|
| `image/QR01.png` | `Produkt_Spielzeugauto_Variation_01` |
| `image/QR02.png` | `Produkt_Spielzeugauto_Variation_02` |
| `image/QR03.png` | `Produkt_Spielzeugauto_Variation_03` |

So legst du eine neue Variante an:

1. Einen Eintrag in `VARIANTEN` hinzufügen.
2. Den passenden QR-Code erzeugen:

```python
import qr_reader
qr_reader.create_qr_code("Produkt_Spielzeugauto_Variation_04", "image/QR04")
```

## BeamerMapper

Mit dem BeamerMapper misst man von Hand ein, wo Dinge im Beamerbild auf der Werkbank liegen. Dafür projiziert er einen Pfeil, den man passend platziert.

**Starten:**
- im QR_Reader **Strg + D** drücken, oder
- einen QR-Code mit dem Text `BeamerMapper` scannen, oder
- direkt starten mit `python beamer_mapper.py`.

**Bedienung:**

| Aktion | Maus | Tastatur |
|---|---|---|
| Verschieben | Pfeil ziehen | Pfeiltasten (Shift = 10 px) |
| Drehen | Gelben Kreis ziehen / Shift + Mausrad | Q / E (Shift = 15°) |
| Skalieren | Blaues Quadrat ziehen / Mausrad | + / − |
| Zurücksetzen | – | R |
| Speichern | – | S |
| Hilfe ein/aus | – | H |
| Vollbild | – | F11 |
| Speichern & beenden | – | ESC |

Am Beamer ziehst du das Fenster auf den Beamer-Bildschirm und drückst dann **F11**.

Das Ergebnis landet in `mapping.json` und wird beim nächsten Start wieder geladen:

```json
{
  "pfeil": { "x": 622.0, "y": 350.0, "rotation": 105.0, "scale": 2.1 },
  "fenster": { "breite": 1024, "hoehe": 600 }
}
```

Die Pixelwerte gelten für die gespeicherte Fenstergröße. Deshalb immer in derselben Auflösung messen, am besten im Vollbild.

## Technische Hinweise

- **Multi-Threading:** Gestenerkennung (`HandTracker`) und QR-Erkennung (`_QRWorker`) laufen in eigenen Threads, damit Kamerabild und Beamer-Fenster flüssig bleiben. tkinter ist nicht thread-sicher. Erkannte Gesten gehen deshalb über eine `queue.Queue` an das Beamer-Fenster, das sie alle 50 ms abholt.
- **QR-Erkennung:** QReader mit dem kleinen Modell `"n"` braucht etwa 200 ms pro Bild. Beim ersten Aufruf lädt QReader sein Modell, das dauert ein paar Sekunden.
- **Kamera:** `camera.py` öffnet die Kamera unter Windows über DirectShow mit 640×480 bei 30 FPS, MJPG und einem Puffer von 1 Bild. Das geht schneller und hat weniger Verzögerung.
- Das Hand-Tracking-Fenster zeigt unten links die aktuelle **FPS**-Zahl.

## Erkannte Gesten (Standardmodell)

`Closed_Fist`✊, `Open_Palm`👋, `Pointing_Up`☝️, `Thumb_Down`👎, `Thumb_Up`👍, `Victory`✌️, `ILoveYou`🤟

Aktuell verwendet werden nur `Thumb_Up` und `Thumb_Down`. Das lässt sich in `beamer.py` über `GESTE_WEITER` und `GESTE_ZURUECK` ändern.

## Einzelne Module testen

```bash
python hand_tracking.py    # nur Gestenerkennung mit Vorschau
python beamer_mapper.py    # nur BeamerMapper
```

Das Beamer-Fenster lässt sich auch ohne Kamera testen, nur mit den Pfeiltasten:

```python
import beamer, main
beamer.Beamer(main.VARIANTEN["Produkt_Spielzeugauto_Variation_01"], use_hand_tracking=False).run()
```

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| `FileNotFoundError: ... gesture_recognizer.task` | Modelldatei herunterladen und neben `hand_tracking.py` legen |
| Kamerafenster bleibt schwarz oder öffnet sich nicht | Kamera-Index ändern (`camera_index=1` bei `read_qr_code()` bzw. `HandTracker`) und prüfen, ob eine andere App die Kamera nutzt |
| Erster QR-Scan dauert lange | Normal: QReader lädt beim ersten Mal sein Modell (und lädt es beim allerersten Start herunter) |
| QR-Code wird nicht erkannt | Code größer bzw. näher halten, auf gute Beleuchtung achten, keine Spiegelungen |
| Geste löst nicht aus | Hand komplett ins Bild halten und die Geste ca. 0,5 s halten; ggf. `MIN_SCORE` in `hand_tracking.py` senken |
| Pfeiltasten / ESC reagieren nicht | In das richtige Fenster klicken, damit es den Fokus hat |
| Strg + D reagiert nicht | In das Fenster `QR_Reader` klicken; alternativ `python beamer_mapper.py` starten |
| Installationsfehler bei `mediapipe` | Python 3.11 oder 3.12 in der venv verwenden |

Weitere Infos zur Gestenerkennung:
https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer#livestream_4
