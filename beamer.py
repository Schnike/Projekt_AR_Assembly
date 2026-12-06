import queue
import tkinter as tk

import hand_tracking

# Welche Geste was auslöst
GESTE_WEITER = "Thumb_Up"
GESTE_ZURUECK = "Thumb_Down"


class Beamer:
    """Beamer-Fenster: zeigt Schritt für Schritt und dann 'Fertig'.

    Steuerung:
      Daumen hoch  -> nächster Schritt   (Hand-Tracking im Hintergrund-Thread)
      Daumen runter-> vorheriger Schritt
      Pfeil rechts -> nächster Schritt
      Pfeil links  -> vorheriger Schritt
      ESC          -> beenden
    """

    def __init__(self, variante, use_hand_tracking=True):
        self.name = variante["name"]
        self.schritte = variante["schritte"]
        self.step = 0

        # tkinter ist nicht thread-sicher: Der Tracking-Thread legt Gesten nur
        # in diese Queue, das GUI holt sie regelmäßig ab (_poll_gestures).
        self.gesten_queue = queue.Queue()
        self.tracker = None
        if use_hand_tracking:
            self.tracker = hand_tracking.HandTracker(on_gesture=self.gesten_queue.put)

        self.fenster = tk.Tk()
        self.fenster.title("Beamer")
        self.fenster.geometry("800x450")
        self.fenster.configure(bg="black")
        # Für den echten Beamer: Vollbild einschalten
        # self.fenster.attributes("-fullscreen", True)

        self.titel = tk.Label(self.fenster, text=self.name,
                              font=("Arial", 20), fg="gray", bg="black")
        self.titel.pack(pady=20)

        self.label = tk.Label(self.fenster, font=("Arial", 32, "bold"),
                              fg="white", bg="black", wraplength=750)
        self.label.pack(expand=True)

        self.hinweis = tk.Label(self.fenster, font=("Arial", 14),
                                fg="gray", bg="black")
        self.hinweis.pack(pady=20)

        self.fenster.bind("<Right>", lambda e: self.next_step())
        self.fenster.bind("<Left>", lambda e: self.prev_step())
        self.fenster.bind("<Escape>", lambda e: self.close())
        self.fenster.protocol("WM_DELETE_WINDOW", self.close)

        self.update_view()

    # --- Schritte -----------------------------------------------------------
    def next_step(self):
        if self.step < len(self.schritte):
            self.step += 1
            self.update_view()

    def prev_step(self):
        if self.step > 0:
            self.step -= 1
            self.update_view()

    def update_view(self):
        if self.step < len(self.schritte):
            self.label.config(text=self.schritte[self.step], fg="white")
            self.hinweis.config(
                text=f"{self.step + 1} / {len(self.schritte)}   –   👍 / → = weiter,  👎 / ← = zurück")
        else:
            self.label.config(text="Fertig! ✔", fg="lime")
            self.hinweis.config(text="Montage abgeschlossen   –   👎 / ← = zurück,  ESC = beenden")

    # --- Gesten aus dem Tracking-Thread ---------------------------------------
    def _poll_gestures(self):
        try:
            while True:
                geste = self.gesten_queue.get_nowait()
                if geste == GESTE_WEITER:
                    self.next_step()
                elif geste == GESTE_ZURUECK:
                    self.prev_step()
        except queue.Empty:
            pass
        self.fenster.after(50, self._poll_gestures)

    # --- Start / Ende ---------------------------------------------------------
    def run(self):
        if self.tracker:
            self.tracker.start()
        self._poll_gestures()
        self.fenster.mainloop()

    def close(self):
        if self.tracker:
            self.tracker.stop()
        self.fenster.destroy()
