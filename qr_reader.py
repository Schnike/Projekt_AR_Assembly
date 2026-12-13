import logging
import threading

import cv2
import numpy as np
import qrcode
from qreader import QReader
from ultralytics.utils import LOGGER as ULTRALYTICS_LOGGER

from camera import open_camera

# qrdet (von QReader benutzt) übergibt intern 'half=False', was neuere
# Ultralytics-Versionen bei jedem Bild als "deprecated" melden. Harmlos -> stumm.
ULTRALYTICS_LOGGER.setLevel(logging.ERROR)

ESC_KEY = 27
CTRL_D_KEY = 4  # Strg+D liefert in OpenCV das Steuerzeichen 0x04

# Sonder-Rückgabewert von read_qr_code(): BeamerMapper starten statt Montage
BEAMER_MAPPER = "BeamerMapper"

# "n" = kleinstes Modell: etwa doppelt so schnell wie der Standard "s"
qreader = QReader(model_size="n")


def create_qr_code(data, file_name):
    img = qrcode.make(data)
    img.save(file_name + ".png")


class _QRWorker:
    """Dekodiert im Hintergrund immer das neueste Kamerabild.

    Die Erkennung dauert ~200 ms. Läuft sie im Anzeige-Thread, ruckelt das
    Kamerabild. So bleibt die Vorschau flüssig und der Worker nimmt sich
    einfach das jeweils aktuellste Bild, sobald er fertig ist.
    """

    def __init__(self):
        self._frame = None
        self._lock = threading.Lock()
        self._new_frame = threading.Event()
        self._stop = threading.Event()
        self.result = None
        self._thread = threading.Thread(target=self._run, name="QRWorker", daemon=True)
        self._thread.start()

    def submit(self, frame):
        with self._lock:
            self._frame = frame
        self._new_frame.set()

    def stop(self):
        self._stop.set()
        self._new_frame.set()
        self._thread.join(timeout=2.0)

    def _run(self):
        # Der erste Aufruf lädt das Modell (~4 s). Schon jetzt erledigen,
        # während parallel die Kamera geöffnet wird.
        qreader.detect_and_decode(image=np.zeros((64, 64, 3), np.uint8))

        while not self._stop.is_set():
            self._new_frame.wait()
            self._new_frame.clear()
            with self._lock:
                frame, self._frame = self._frame, None
            if frame is None or self._stop.is_set():
                continue

            # QReader erwartet RGB, OpenCV liefert BGR.
            # Rückgabe ist ein Tupel, z.B. ('Produkt_...',) oder (None,) oder ().
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            for decoded_text in qreader.detect_and_decode(image=rgb_frame):
                if decoded_text:
                    self.result = decoded_text
                    return


def read_qr_code(camera_index=0):
    """Öffnet die Kamera und gibt den Text des ersten erkannten QR-Codes zurück.

    Gibt None zurück, wenn mit ESC abgebrochen wurde, und BEAMER_MAPPER,
    wenn Strg+D gedrückt wurde.
    """
    worker = _QRWorker()  # zuerst starten: lädt das Modell parallel zur Kamera
    camera = open_camera(camera_index)
    try:
        while camera.isOpened():
            success, frame = camera.read()
            if not success:
                break

            if worker.result:
                print("QR-Code erkannt:", worker.result)
                return worker.result

            worker.submit(frame)

            preview = frame.copy()
            cv2.putText(preview, "QR-Code in die Kamera halten ...",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.putText(preview, "ESC = Abbruch   Strg+D = BeamerMapper",
                        (10, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            cv2.imshow("QR_Reader", preview)
            key = cv2.waitKey(1) & 0xFF
            if key == ESC_KEY:
                print("QR-Scan abgebrochen.")
                return None
            if key == CTRL_D_KEY:
                print("BeamerMapper aktiviert.")
                return BEAMER_MAPPER
    finally:
        worker.stop()
        camera.release()
        cv2.destroyAllWindows()
    return worker.result
