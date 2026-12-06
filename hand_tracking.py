import threading
import time
from pathlib import Path

import cv2
import mediapipe as mp

from camera import open_camera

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

# Ab welcher Sicherheit eine Geste zählt und wie lange sie gehalten werden muss
MIN_SCORE = 0.6
HOLD_SECONDS = 0.4


def draw_wire_mesh(frame, hands_landmarks):
    """Zeichnet Skelett-Linien und Gelenkpunkte für jede erkannte Hand."""
    height, width = frame.shape[:2]
    for landmarks in hands_landmarks:
        points = [(int(lm.x * width), int(lm.y * height)) for lm in landmarks]

        for start, end in HAND_CONNECTIONS:
            cv2.line(frame, points[start], points[end], MESH_COLOR, 2, cv2.LINE_AA)

        for point in points:
            cv2.circle(frame, point, 4, POINT_COLOR, -1, cv2.LINE_AA)


class HandTracker:
    """Gestenerkennung in einem eigenen Thread.

    on_gesture(name) wird EINMAL aufgerufen, wenn eine Geste HOLD_SECONDS lang
    gehalten wurde. Erst wenn die Geste wieder losgelassen wird, kann sie erneut
    auslösen (sonst würde ein gehaltener Daumen alle Schritte durchschalten).

    Achtung: on_gesture läuft im Tracking-Thread, nicht im GUI-Thread.
    """

    def __init__(self, on_gesture=None, camera_index=0, show_preview=True, num_hands=1):
        self.on_gesture = on_gesture
        self.camera_index = camera_index
        self.show_preview = show_preview
        self.num_hands = num_hands  # 1 Hand ist schneller als 2

        self._stop_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self._gestures = []   # [(name, score), ...] – vom MediaPipe-Callback gesetzt
        self._landmarks = []
        self._result_frame = None  # das Bild, zu dem _landmarks gehören
        self._result_count = 0

        # Zustand für "Geste halten"
        self._candidate = None
        self._candidate_since = 0.0
        self._fired = None

    # --- Thread steuern -----------------------------------------------------
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="HandTracker", daemon=True)
        self._thread.start()

    def stop(self, timeout=2.0):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout)

    def is_running(self):
        return self._thread is not None and self._thread.is_alive()

    # --- MediaPipe ------------------------------------------------------------
    def _on_result(self, result, output_image, timestamp_ms):
        """Wird von MediaPipe aufgerufen (eigener interner Thread)."""
        gestures = [(hand[0].category_name, hand[0].score) for hand in result.gestures if hand]
        frame = None
        if self.show_preview:
            # Das analysierte Bild mitnehmen: so passt das Skelett exakt zur Hand,
            # statt dem aktuellen Kamerabild hinterherzulaufen.
            frame = cv2.cvtColor(output_image.numpy_view(), cv2.COLOR_RGB2BGR)
        with self._lock:
            self._gestures = gestures
            self._landmarks = result.hand_landmarks
            self._result_frame = frame
            self._result_count += 1

    def _check_gesture(self, gestures):
        """Entprellt die erkannte Geste und löst on_gesture aus."""
        now = time.monotonic()
        current = next((name for name, score in gestures
                        if score >= MIN_SCORE and name != "None"), None)

        if current != self._candidate:
            self._candidate = current
            self._candidate_since = now
            return

        # Erst reagieren, wenn der Zustand HOLD_SECONDS stabil ist (gegen Flackern)
        if now - self._candidate_since < HOLD_SECONDS or current == self._fired:
            return

        self._fired = current
        if current is None:
            return  # Hand stabil losgelassen -> Geste wieder scharf

        print("Geste ausgelöst:", current)
        if self.on_gesture:
            self.on_gesture(current)

    def _run(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Modelldatei nicht gefunden: {MODEL_PATH}\n"
                "Bitte gesture_recognizer.task herunterladen und neben hand_tracking.py legen."
            )

        options = GestureRecognizerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=VisionRunningMode.LIVE_STREAM,
            num_hands=self.num_hands,
            result_callback=self._on_result,
        )

        with GestureRecognizer.create_from_options(options) as recognizer:
            camera = open_camera(self.camera_index)
            last_count = 0
            fps, fps_frames, fps_start = 0.0, 0, time.monotonic()
            try:
                while camera.isOpened() and not self._stop_event.is_set():
                    success, frame = camera.read()
                    if not success:
                        break

                    # Spiegeln fühlt sich als Vorschau natürlicher an
                    frame = cv2.flip(frame, 1)

                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
                    timestamp_ms = time.monotonic_ns() // 1_000_000
                    # Asynchron: ist MediaPipe noch beschäftigt, wird das Bild verworfen
                    recognizer.recognize_async(mp_image, timestamp_ms)

                    with self._lock:
                        count = self._result_count
                        gestures = list(self._gestures)
                        landmarks = list(self._landmarks)
                        result_frame = self._result_frame

                    if count == last_count:
                        continue  # noch kein neues Ergebnis -> nichts zu tun
                    last_count = count

                    self._check_gesture(gestures)

                    if self.show_preview and result_frame is not None:
                        fps_frames += 1
                        elapsed = time.monotonic() - fps_start
                        if elapsed >= 1.0:
                            fps, fps_frames, fps_start = fps_frames / elapsed, 0, time.monotonic()

                        draw_wire_mesh(result_frame, landmarks)
                        for i, (name, score) in enumerate(gestures):
                            cv2.putText(result_frame, f"Hand {i + 1}: {name} ({score:.2f})",
                                        (10, 30 + i * 30), cv2.FONT_HERSHEY_SIMPLEX,
                                        0.8, (0, 255, 0), 2)
                        cv2.putText(result_frame, f"{fps:.0f} FPS", (10, result_frame.shape[0] - 10),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
                        cv2.imshow("Hand Tracking", result_frame)
                        if cv2.waitKey(1) & 0xFF == ESC_KEY:
                            break
            finally:
                camera.release()
                if self.show_preview:
                    cv2.destroyAllWindows()


def run():
    """Hand-Tracking allein testen (blockiert bis ESC)."""
    tracker = HandTracker(on_gesture=lambda name: print(">>", name))
    tracker.start()
    try:
        while tracker.is_running():
            time.sleep(0.1)
    except KeyboardInterrupt:
        tracker.stop()


if __name__ == "__main__":
    run()
