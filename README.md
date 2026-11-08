# AR Assembly

Handerkennung und Gestenerkennung per Webcam mit MediaPipe und OpenCV.
Auf den erkannten Händen wird ein Wire-Mesh (Handskelett) eingeblendet,
die erkannte Geste wird im Bild angezeigt.

## Voraussetzungen

- Windows, macOS oder Linux
- Python 3.10 – 3.12 empfohlen (3.14 funktioniert evtl. nicht mit allen Paketen)
- Eine angeschlossene Webcam

## Installation

### 1. Virtuelle Umgebung erstellen und aktivieren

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
pip install mediapipe opencv-python
```


### 3. Modelldatei herunterladen

Die Datei `gesture_recognizer.task` gehört nicht zum Paket und muss im selben
Ordner wie `hand_tracking.py` liegen.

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
├── main.py
├── hand_tracking.py
├── gesture_recognizer.task
├── requirements.txt
└── README.md
```

## Starten

```bash
python main.py
```

Das Programm Beendet man wieder mit **ESC**.
## Erkannte Gesten (Standardmodell)

`Closed_Fist`✊, `Open_Palm`👋, `Pointing_Up`☝️, `Thumb_Down`👎, `Thumb_Up`👍, `Victory`✌️, `ILoveYou`🤟

## Fehlerbehebung

| Problem | Lösung |
|---|---|
| `FileNotFoundError: ... gesture_recognizer.task` | Modelldatei herunterladen und neben `hand_tracking.py` legen |
| Kamerafenster bleibt schwarz oder öffnet sich nicht | Kamera-Index in `cv2.VideoCapture(0)` auf `1` ändern, prüfen ob eine andere App die Kamera nutzt |
| Installationsfehler bei `mediapipe` | Python-Version 3.11 oder 3.12 in der venv verwenden |
| ESC reagiert nicht | Auf das Kamerafenster klicken, damit es den Fokus hat |

Bei weiter Problemen oder Fragen kann man sich auf diese Google Dokumentation wenden:
https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer#livestream_4
