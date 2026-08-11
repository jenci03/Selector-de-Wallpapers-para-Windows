"""
overlay.py
----------
Overlay tipo "panal de abejas" (honeycomb). No es una ventana con
bordes ni barra de titulo: es una capa oscura a pantalla completa con
hexagonos flotando encima, cada uno representando un "perfil". Cada
perfil recuerda que imagen va en el Monitor 1, cual en el Monitor 2
(etc). Clic izquierdo en un hexagono ya configurado = aplica ambos
fondos al instante. Clic derecho (o clic en uno vacio) = abrir editor
para asignar imagenes a ese perfil.
"""

import math
import os
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk

try:
    from tkinterdnd2 import DND_FILES
    HAS_DND = True
except Exception:
    DND_FILES = None
    HAS_DND = False

import config as config_module
from profile_editor import ProfileEditor

SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

BG_COLOR = "#0a0a0f"
ACCENT = "#8b6bff"
ACCENT_DIM = "#4a3d85"
TEXT_COLOR = "#f3f3f8"
MUTED_COLOR = "#9797ad"
HEX_EMPTY_FILL = (26, 26, 38)
HEX_BORDER = "#6c5ce7"
HEX_BORDER_EMPTY = "#454560"
HEX_BORDER_HOVER = "#b39bff"

HEX_RADIUS = 66          # radio del hexagono (centro -> vertice)
ROWS = [3, 4, 3]         # forma del panal (3-4-3 = 10 celdas)


class HoneycombOverlay:
    def __init__(self, root, wallpaper_manager, get_wallpaper_dir, cfg):
        self.root = root
        self.wm = wallpaper_manager
        self.get_wallpaper_dir = get_wallpaper_dir
        self.cfg = cfg

        self.win = None
        self.canvas = None
        self.monitor_ids = []
        self.hex_items = {}     # profile_index -> dict con ids de canvas
        self.hex_centers = {}   # profile_index -> (cx, cy), para detectar drops
        self.thumb_cache = {}   # path -> PhotoImage pequeño (para composicion)
        self.tk_images = {}     # profile_index -> PhotoImage final (evita garbage collect)

    # ------------------------------------------------------------------
    def show(self):
        if self.win is not None and self.win.winfo_exists():
            self.win.lift()
            self.win.focus_force()
            return

        try:
            self.monitor_ids = self.wm.get_monitor_ids()
        except Exception as e:
            self._simple_error(f"No se pudo consultar los monitores:\n{e}")
            return

        if not self.monitor_ids:
            self._simple_error("No se detectaron monitores.")
            return

        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=BG_COLOR)

        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry(f"{sw}x{sh}+0+0")
        # Aparece de inmediato, sin animacion de "ventana abriendose"
        self.win.attributes("-alpha", 0.93)

        self.win.bind("<Escape>", lambda e: self.close())
        self.win.focus_force()

        self.canvas = tk.Canvas(self.win, bg=BG_COLOR, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        # Clic en el fondo (fuera de cualquier hexagono) cierra el overlay
        self.canvas.bind("<Button-1>", lambda e: self.close())

        # Arrastrar y soltar imagenes desde el Explorador de Windows
        # (opcional: si tkinterdnd2 no esta disponible, la app sigue
        # funcionando normalmente, solo sin esta funcion extra)
        if HAS_DND:
            try:
                self.canvas.drop_target_register(DND_FILES)
                self.canvas.dnd_bind("<<Drop>>", self._on_drop)
                self.canvas.dnd_bind(
                    "<<DropEnter>>", lambda e: self.win.attributes("-alpha", 0.97))
                self.canvas.dnd_bind(
                    "<<DropLeave>>", lambda e: self.win.attributes("-alpha", 0.93))
            except Exception as e:
                print("Arrastrar y soltar no disponible:", e)

        self._draw_header(sw)
        self._draw_honeycomb(sw, sh)

    def _simple_error(self, msg):
        from tkinter import messagebox
        messagebox.showerror("Selector de Fondos", msg)

    # ------------------------------------------------------------------
    def _draw_header(self, sw):
        title = tk.Label(self.win, text="SELECTOR DE FONDOS", bg=BG_COLOR,
                          fg=MUTED_COLOR, font=("Segoe UI", 10, "bold"))
        title.place(x=30, y=24)

        legend = tk.Label(
            self.win,
            text="Clic = aplicar perfil     Clic derecho = configurar     "
                 "Arrastra una foto aquí = asignarla     Esc = cerrar",
            bg=BG_COLOR, fg=MUTED_COLOR, font=("Segoe UI", 9),
        )
        legend.place(x=30, y=48)

        mon_legend = tk.Label(
            self.win,
            text=f"◧ Izquierda = Monitor 1     ◨ Derecha = Monitor 2"
                 + ("    (+ más abajo del hexágono si hay más monitores)"
                    if len(self.monitor_ids) > 2 else ""),
            bg=BG_COLOR, fg=MUTED_COLOR, font=("Segoe UI", 9),
        )
        mon_legend.place(x=sw - 30, y=24, anchor="ne")

        add_btn = tk.Label(self.win, text="＋ Añadir fondos", bg=BG_COLOR,
                            fg=ACCENT, font=("Segoe UI", 10, "bold"), cursor="hand2")
        add_btn.place(x=sw - 30, y=52, anchor="ne")
        add_btn.bind("<Button-1>", lambda e: self._open_wallpaper_folder())

    # ------------------------------------------------------------------
    def _hex_positions(self, sw, sh):
        """Calcula el centro (x, y) de cada hexagono en formacion de panal."""
        hex_w = math.sqrt(3) * HEX_RADIUS   # distancia horizontal entre centros de una fila
        row_h = 1.5 * HEX_RADIUS            # distancia vertical entre filas
        max_count = max(ROWS)

        total_h = row_h * (len(ROWS) - 1) + 2 * HEX_RADIUS
        start_y = (sh - total_h) / 2 + HEX_RADIUS + 20  # +20 deja espacio al header

        positions = []
        idx = 0
        for r, count in enumerate(ROWS):
            row_width = hex_w * (count - 1)
            start_x = (sw - row_width) / 2
            y = start_y + r * row_h
            for c in range(count):
                x = start_x + c * hex_w
                positions.append((idx, x, y))
                idx += 1
        return positions

    def _hex_corners(self, cx, cy, r):
        pts = []
        for i in range(6):
            angle = math.radians(60 * i - 30)  # orientacion "pointy-top" para panal clasico
            pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        return pts

    # ------------------------------------------------------------------
    def _draw_honeycomb(self, sw, sh):
        positions = self._hex_positions(sw, sh)
        profiles = self.cfg["profiles"]

        for idx, cx, cy in positions:
            if idx >= len(profiles):
                continue
            self._draw_hex_cell(idx, cx, cy, profiles[idx])

    def _draw_hex_cell(self, idx, cx, cy, profile):
        r = HEX_RADIUS
        self.hex_centers[idx] = (cx, cy)
        corners = self._hex_corners(cx, cy, r)
        flat_corners = [coord for pt in corners for coord in pt]

        monitors = profile.get("monitors", {})
        has_any = any(monitors.get(str(m)) for m in range(len(self.monitor_ids)))

        img = self._build_hex_thumbnail(monitors)
        tk_img = ImageTk.PhotoImage(img)
        self.tk_images[idx] = tk_img  # conservar referencia

        image_item = self.canvas.create_image(cx, cy, image=tk_img)
        border_item = self.canvas.create_polygon(
            flat_corners, fill="", outline=(HEX_BORDER if has_any else HEX_BORDER_EMPTY),
            width=2, smooth=False,
        )

        if not has_any:
            self.canvas.create_text(cx, cy, text="+", fill=MUTED_COLOR,
                                     font=("Segoe UI", 26, "bold"))

        label_text = profile.get("name", f"Perfil {idx + 1}")
        text_item = self.canvas.create_text(
            cx, cy + r + 14, text=label_text, fill=MUTED_COLOR, font=("Segoe UI", 9)
        )

        tags = (image_item, border_item, text_item)
        for item in tags:
            self.canvas.tag_bind(item, "<Button-1>", lambda e, i=idx: self._on_left_click(i))
            self.canvas.tag_bind(item, "<Button-3>", lambda e, i=idx: self._open_editor(i))
            self.canvas.tag_bind(
                item, "<Enter>",
                lambda e, b=border_item: self.canvas.itemconfig(b, outline=HEX_BORDER_HOVER)
            )
            self.canvas.tag_bind(
                item, "<Leave>",
                lambda e, b=border_item, h=has_any: self.canvas.itemconfig(
                    b, outline=(HEX_BORDER if h else HEX_BORDER_EMPTY))
            )

        self.hex_items[idx] = {
            "image": image_item, "border": border_item, "text": text_item
        }

    # ------------------------------------------------------------------
    def _build_hex_thumbnail(self, monitors):
        """Genera una imagen recortada en forma de hexagono, dividida en
        columnas verticales (una por monitor) mostrando cada wallpaper."""
        r = HEX_RADIUS
        size = int(r * 2)
        n = max(len(self.monitor_ids), 1)

        composite = Image.new("RGB", (size, size), HEX_EMPTY_FILL)
        col_w = size / n
        for m in range(n):
            path = monitors.get(str(m))
            x0 = int(m * col_w)
            x1 = int((m + 1) * col_w)
            strip_w = max(x1 - x0, 1)
            if path and os.path.exists(path):
                thumb = self._get_scaled(path, strip_w, size)
                composite.paste(thumb, (x0, 0))
            # separador sutil entre monitores
            if m > 0:
                d = ImageDraw.Draw(composite)
                d.line([(x0, 0), (x0, size)], fill=(10, 10, 14), width=2)

        # Mascara hexagonal (pointy-top) para recortar el composite
        mask = Image.new("L", (size, size), 0)
        md = ImageDraw.Draw(mask)
        cx = cy = size / 2
        pts = []
        for i in range(6):
            angle = math.radians(60 * i - 30)
            pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        md.polygon(pts, fill=255)

        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(composite, (0, 0), mask)
        return out

    def _get_scaled(self, path, w, h):
        key = (path, w, h)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        try:
            img = Image.open(path).convert("RGB")
            # "cover": escala y recorta al centro para llenar w x h
            src_ratio = img.width / img.height
            dst_ratio = w / h
            if src_ratio > dst_ratio:
                new_h = h
                new_w = int(h * src_ratio)
            else:
                new_w = w
                new_h = int(w / src_ratio)
            img = img.resize((max(new_w, 1), max(new_h, 1)))
            left = (img.width - w) / 2
            top = (img.height - h) / 2
            img = img.crop((int(left), int(top), int(left) + w, int(top) + h))
        except Exception as e:
            print(f"No se pudo procesar {path}: {e}")
            img = Image.new("RGB", (w, h), HEX_EMPTY_FILL)
        self.thumb_cache[key] = img
        return img

    # ------------------------------------------------------------------
    def _on_left_click(self, idx):
        profile = self.cfg["profiles"][idx]
        monitors = profile.get("monitors", {})
        has_any = any(monitors.get(str(m)) for m in range(len(self.monitor_ids)))

        if not has_any:
            self._open_editor(idx)
            return

        try:
            for m, monitor_id in enumerate(self.monitor_ids):
                path = monitors.get(str(m))
                if path and os.path.exists(path):
                    self.wm.set_wallpaper(monitor_id, path)
        except Exception as e:
            self._simple_error(f"No se pudo aplicar el perfil:\n{e}")
            return

        self.close()

    def _open_editor(self, idx):
        editor = ProfileEditor(
            self.root, self.cfg, config_module, idx,
            monitor_count=len(self.monitor_ids),
            get_wallpaper_dir=self.get_wallpaper_dir,
            on_close=self._redraw,
        )
        editor.show()

    def _open_wallpaper_folder(self):
        config_module.open_wallpaper_folder(self.get_wallpaper_dir())

    # ------------------------------------------------------------------
    def _hex_at_point(self, x, y):
        """Encuentra el perfil cuyo hexágono contiene el punto (x, y),
        usando distancia al centro (aprox. suficiente para hexágonos)."""
        best_idx, best_dist = None, None
        for idx, (cx, cy) in self.hex_centers.items():
            dist = math.hypot(x - cx, y - cy)
            if dist <= HEX_RADIUS and (best_dist is None or dist < best_dist):
                best_idx, best_dist = idx, dist
        return best_idx

    def _on_drop(self, event):
        try:
            raw = self.win.tk.splitlist(event.data)
        except Exception:
            raw = [event.data]

        files = [f for f in raw if os.path.isfile(f) and
                 f.lower().endswith(SUPPORTED_EXT)]
        if not files:
            return

        x = event.x_root - self.canvas.winfo_rootx()
        y = event.y_root - self.canvas.winfo_rooty()
        idx = self._hex_at_point(x, y)
        if idx is None:
            return

        n = max(len(self.monitor_ids), 1)
        cx, cy = self.hex_centers[idx]

        if len(files) == 1:
            # Un solo archivo: decide el monitor segun en que mitad del
            # hexagono se soltó (izquierda = Monitor 1, derecha = Monitor 2, ...)
            rel_x = x - (cx - HEX_RADIUS)
            col_w = (HEX_RADIUS * 2) / n
            m = int(rel_x // col_w) if col_w > 0 else 0
            m = max(0, min(m, n - 1))
            config_module.set_profile_monitor_image(self.cfg, idx, m, files[0])
        else:
            # Varios archivos a la vez: se reparten en orden entre los monitores
            for m, path in enumerate(files[:n]):
                config_module.set_profile_monitor_image(self.cfg, idx, m, path)

        self._redraw()

    def _redraw(self):
        # Al cerrar el editor, redibuja el panal para reflejar cambios
        if self.win is not None and self.win.winfo_exists():
            self.canvas.delete("all")
            self.hex_items = {}
            self.hex_centers = {}
            sw = self.win.winfo_width()
            sh = self.win.winfo_height()
            self._draw_header(sw)
            self._draw_honeycomb(sw, sh)

    # ------------------------------------------------------------------
    def close(self):
        if self.win is not None and self.win.winfo_exists():
            self.win.destroy()
        self.win = None
