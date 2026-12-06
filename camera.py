import sys

import cv2

FRAME_WIDTH = 640
FRAME_HEIGHT = 480
FPS = 30


def open_camera(index=0):
    """Öffnet die Kamera mit Einstellungen für wenig Verzögerung.

    Unter Windows ist DirectShow (CAP_DSHOW) deutlich schneller beim Öffnen
    als das Standard-Backend (MSMF). MJPG erlaubt 30 FPS auch bei USB-Webcams,
    und ein Puffer von 1 Bild verhindert, dass alte Bilder verarbeitet werden.
    """
    if sys.platform == "win32":
        camera = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not camera.isOpened():
            camera = cv2.VideoCapture(index)
    else:
        camera = cv2.VideoCapture(index)

    camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    camera.set(cv2.CAP_PROP_FPS, FPS)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return camera
