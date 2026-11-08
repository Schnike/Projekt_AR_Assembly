import time
from pathlib import Path

import cv2
import mediapipe as mp

BaseOptions = mp.tasks.BaseOptions
GestureRecognizer = mp.tasks.vision.GestureRecognizer
GestureRecognizerOptions = mp.tasks.vision.GestureRecognizerOptions
VisionRunningMode = mp.tasks.vision.RunningMode

MODEL_PATH = Path(__file__).parent / "gesture_recognizer.task"
ESC_KEY = 27

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),        # Index
    (0, 9), (9, 10), (10, 11), (11, 12),   # Middle
    (0, 13), (13, 14), (14, 15), (15, 16), # Ring
    (0, 17), (17, 18), (18, 19), (19, 20), # Pinky
    (5, 9), (9, 13), (13, 17)              # Palm connections
]
MESH_COLOR = (0, 255, 0)
POINT_COLOR = (0, 0, 255)

# Letzte erkannte Gesten, damit sie im Vorschaufenster angezeigt werden können
latest_gestures = []
latest_landmarks = []



def on_result(result, output_image: mp.Image, timestamp_ms: int):
    """Wird von MediaPipe aufgerufen, sobald ein Ergebnis vorliegt."""
    global latest_gestures, latest_landmarks
    latest_gestures = [
        (hand[0].category_name, hand[0].score)
        for hand in result.gestures
        if hand
    ]
    latest_landmarks = result.hand_landmarks
    if latest_gestures:
        print(f"Gestures at {timestamp_ms} ms: {latest_gestures}")


def draw_wire_mesh(frame, hands_landmarks):
    """Zeichnet Skelett-Linien und Gelenkpunkte für jede erkannte Hand."""
    height, width = frame.shape[:2]
    for landmarks in hands_landmarks:
        points = [(int(lm.x * width), int(lm.y * height)) for lm in landmarks]

        for start, end in HAND_CONNECTIONS:
            cv2.line(frame, points[start], points[end], MESH_COLOR, 2, cv2.LINE_AA)

        for point in points:
            cv2.circle(frame, point, 4, POINT_COLOR, -1, cv2.LINE_AA)

def run():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Modelldatei nicht gefunden: {MODEL_PATH}\n"
            "Bitte gesture_recognizer.task herunterladen und neben hand_tracking.py legen."
        )

    options = GestureRecognizerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=VisionRunningMode.LIVE_STREAM,
        num_hands=2,
        result_callback=on_result,
    )

    with GestureRecognizer.create_from_options(options) as recognizer:
        camera = cv2.VideoCapture(0)
        try:
            while camera.isOpened():
                success, frame = camera.read()
                if not success:
                    break

                # Spiegeln fühlt sich als Vorschau natürlicher an
                frame = cv2.flip(frame, 1)

                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
                timestamp_ms = time.monotonic_ns() // 1_000_000
                recognizer.recognize_async(mp_image, timestamp_ms)

                # Wire-Mesh auf die Hände zeichnen
                draw_wire_mesh(frame, latest_landmarks)

                # Erkannte Gesten ins Bild schreiben
                for i, (name, score) in enumerate(latest_gestures):
                    cv2.putText(
                        frame,
                        f"Hand {i + 1}: {name} ({score:.2f})",
                        (10, 30 + i * 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2,
                    )

                cv2.imshow("Hand Tracking", frame)
                if cv2.waitKey(1) & 0xFF == ESC_KEY:
                    break
        finally:
            camera.release()
            cv2.destroyAllWindows()