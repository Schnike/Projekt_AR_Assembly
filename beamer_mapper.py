"""BeamerMapper: Ein Pfeil im Beamer-Fenster, den man verschieben, drehen und
skalieren kann, um die Werkbank-Umgebung manuell einzumessen.

Maus:
  Pfeil ziehen             -> verschieben
  Gelber Kreis ziehen      -> drehen
  Blaues Quadrat ziehen    -> skalieren
  Mausrad                  -> skalieren   (Shift + Mausrad -> drehen)

Tastatur:
  Pfeiltasten              -> verschieben (Shift = 10x schneller)
  Q / E                    -> drehen      (Shift = 15° statt 1°)
  + / -                    -> skalieren
  R                        -> zurücksetzen
  S                        -> speichern (mapping.json)
  H                        -> Hilfe ein/aus
  F11                      -> Vollbild ein/aus
  ESC                      -> speichern und beenden
"""

import json
import math
import tkinter as tk
from pathlib import Path

MAPPING_FILE = Path(__file__).parent / "mapping.json"

# Pfeil in lokalen Koordinaten (zeigt nach rechts, Mittelpunkt = 0,0)
ARROW_SHAPE = [(-60, -12), (20, -12), (20, -32), (60, 0),
               (20, 32), (20, 12), (-60, 12)]
ROTATE_HANDLE = (90, 0)    # Kreis vor der Pfeilspitze
SCALE_HANDLE = (-60, 32)   # Quadrat an der hinteren unteren Ecke
HANDLE_SIZE = 8

MIN_SCALE, MAX_SCALE = 0.2, 20.0


class BeamerMapper:
    def __init__(self, mapping_file=MAPPING_FILE):
        self.mapping_file = Path(mapping_file)

        self.fenster = tk.Tk()
        self.fenster.title("Beamer – BeamerMapper")
        self.fenster.geometry("1024x600")
        self.fenster.configure(bg="black")

        self.canvas = tk.Canvas(self.fenster, bg="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Zustand des Pfeils
        self.x, self.y = 512.0, 300.0
        self.rotation = 0.0   # Grad, im Uhrzeigersinn (Bildschirm-y zeigt nach unten)
        self.scale = 1.0
        self.load()

        self._drag_mode = None
        self._drag_offset = (0.0, 0.0)
        self.show_help = True
        self.fullscreen = False

        self._bind_events()
        self.fenster.after(50, self.draw)  # erst zeichnen, wenn die Größe feststeht

    # --- Geometrie -----------------------------------------------------------
    def to_screen(self, lx, ly):
        """Lokale Pfeil-Koordinate -> Bildschirm-Koordinate."""
        a = math.radians(self.rotation)
        sx, sy = lx * self.scale, ly * self.scale
        return (self.x + sx * math.cos(a) - sy * math.sin(a),
                self.y + sx * math.sin(a) + sy * math.cos(a))

    # --- Zeichnen ------------------------------------------------------------
    def draw(self):
        c = self.canvas
        c.delete("all")

        points = [coord for p in ARROW_SHAPE for coord in self.to_screen(*p)]
        c.create_polygon(points, fill="white", outline="lime", width=2, tags="arrow")

        # Mittelpunkt
        cx, cy = self.x, self.y
        c.create_line(cx - 6, cy, cx + 6, cy, fill="red", tags="arrow")
        c.create_line(cx, cy - 6, cx, cy + 6, fill="red", tags="arrow")

        # Dreh-Griff
        tip = self.to_screen(60, 0)
        rx, ry = self.to_screen(*ROTATE_HANDLE)
        c.create_line(*tip, rx, ry, fill="yellow", dash=(3, 3))
        c.create_oval(rx - HANDLE_SIZE, ry - HANDLE_SIZE, rx + HANDLE_SIZE, ry + HANDLE_SIZE,
                      fill="yellow", outline="", tags="rotate")

        # Skalier-Griff
        qx, qy = self.to_screen(*SCALE_HANDLE)
        c.create_rectangle(qx - HANDLE_SIZE, qy - HANDLE_SIZE, qx + HANDLE_SIZE, qy + HANDLE_SIZE,
                           fill="deepskyblue", outline="", tags="scale")

        info = f"x={self.x:.0f}  y={self.y:.0f}  rot={self.rotation:.1f}°  scale={self.scale:.2f}"
        c.create_text(10, c.winfo_height() - 10, text=info, anchor="sw",
                      fill="gray", font=("Consolas", 12))

        if self.show_help:
            c.create_text(10, 10, anchor="nw", fill="gray", font=("Consolas", 11), text=(
                "BeamerMapper\n"
                "Ziehen: Pfeil = verschieben, gelb = drehen, blau = skalieren\n"
                "Mausrad = skalieren, Shift+Mausrad = drehen\n"
                "Pfeiltasten = verschieben, Q/E = drehen, +/- = skalieren\n"
                "R = reset, S = speichern, H = Hilfe, F11 = Vollbild, ESC = speichern & beenden"))

    # --- Eingaben ------------------------------------------------------------
    def _bind_events(self):
        f, c = self.fenster, self.canvas
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_drag)
        c.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag_mode", None))
        c.bind("<MouseWheel>", self._on_wheel)              # Windows / macOS
        c.bind("<Button-4>", lambda e: self.change_scale(1.05))   # Linux
        c.bind("<Button-5>", lambda e: self.change_scale(1 / 1.05))
        c.bind("<Configure>", lambda e: self.draw())

        for key, (dx, dy) in {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}.items():
            f.bind(f"<{key}>", lambda e, dx=dx, dy=dy: self.move(dx, dy))
            f.bind(f"<Shift-{key}>", lambda e, dx=dx, dy=dy: self.move(dx * 10, dy * 10))
        f.bind("<q>", lambda e: self.rotate(-1))
        f.bind("<e>", lambda e: self.rotate(1))
        f.bind("<Q>", lambda e: self.rotate(-15))
        f.bind("<E>", lambda e: self.rotate(15))
        for key in ("<plus>", "<KP_Add>"):
            f.bind(key, lambda e: self.change_scale(1.05))
        for key in ("<minus>", "<KP_Subtract>"):
            f.bind(key, lambda e: self.change_scale(1 / 1.05))
        f.bind("<r>", lambda e: self.reset())
        f.bind("<s>", lambda e: self.save())
        f.bind("<h>", lambda e: self.toggle_help())
        f.bind("<F11>", lambda e: self.toggle_fullscreen())
        f.bind("<Escape>", lambda e: self.close())
        f.protocol("WM_DELETE_WINDOW", self.close)

    def _on_press(self, event):
        hit = self.canvas.find_withtag("current")
        tags = self.canvas.gettags(hit[0]) if hit else ()
        if "rotate" in tags:
            self._drag_mode = "rotate"
        elif "scale" in tags:
            self._drag_mode = "scale"
        elif "arrow" in tags:
            self._drag_mode = "move"
            self._drag_offset = (self.x - event.x, self.y - event.y)
        else:
            self._drag_mode = None

    def _on_drag(self, event):
        if self._drag_mode == "move":
            self.x = event.x + self._drag_offset[0]
            self.y = event.y + self._drag_offset[1]
        elif self._drag_mode == "rotate":
            # Der Dreh-Griff liegt auf der lokalen x-Achse -> Winkel direkt zur Maus
            self.rotation = math.degrees(math.atan2(event.y - self.y, event.x - self.x)) % 360
        elif self._drag_mode == "scale":
            dist = math.hypot(event.x - self.x, event.y - self.y)
            self.scale = self._clamp_scale(dist / math.hypot(*SCALE_HANDLE))
        else:
            return
        self.draw()

    def _on_wheel(self, event):
        steps = 1 if event.delta > 0 else -1
        if event.state & 0x0001:  # Shift gedrückt
            self.rotate(5 * steps)
        else:
            self.change_scale(1.05 ** steps)

    # --- Aktionen --------------------------------------------------------------
    @staticmethod
    def _clamp_scale(s):
        return max(MIN_SCALE, min(MAX_SCALE, s))

    def move(self, dx, dy):
        self.x += dx
        self.y += dy
        self.draw()

    def rotate(self, degrees):
        self.rotation = (self.rotation + degrees) % 360
        self.draw()

    def change_scale(self, factor):
        self.scale = self._clamp_scale(self.scale * factor)
        self.draw()

    def reset(self):
        self.x = self.canvas.winfo_width() / 2
        self.y = self.canvas.winfo_height() / 2
        self.rotation, self.scale = 0.0, 1.0
        self.draw()

    def toggle_help(self):
        self.show_help = not self.show_help
        self.draw()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.fenster.attributes("-fullscreen", self.fullscreen)

    # --- Speichern / Laden -------------------------------------------------------
    def to_dict(self):
        return {
            "pfeil": {
                "x": round(self.x, 1),
                "y": round(self.y, 1),
                "rotation": round(self.rotation, 2),
                "scale": round(self.scale, 3),
            },
            "fenster": {
                "breite": self.canvas.winfo_width(),
                "hoehe": self.canvas.winfo_height(),
            },
        }

    def save(self):
        self.mapping_file.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")
        print("Mapping gespeichert:", self.mapping_file)

    def load(self):
        if not self.mapping_file.exists():
            return
        try:
            pfeil = json.loads(self.mapping_file.read_text(encoding="utf-8"))["pfeil"]
            self.x, self.y = float(pfeil["x"]), float(pfeil["y"])
            self.rotation = float(pfeil["rotation"])
            self.scale = self._clamp_scale(float(pfeil["scale"]))
            print("Mapping geladen:", self.mapping_file)
        except (KeyError, ValueError, json.JSONDecodeError) as err:
            print("mapping.json ungültig, starte mit Standardwerten:", err)

    # --- Start / Ende ------------------------------------------------------------
    def run(self):
        self.fenster.mainloop()

    def close(self):
        self.save()
        self.fenster.destroy()


if __name__ == "__main__":
    BeamerMapper().run()
