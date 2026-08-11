"""
profile_editor.py
------------------
Panel flotante para configurar UN perfil del panal: elegir qué imagen
va en el Monitor 1, cual en el Monitor 2 (y sucesivos si hay mas), y
opcionalmente renombrar el perfil.
"""

import os
import tkinter as tk
from PIL import Image, ImageTk

try:
    from tkinterdnd2 import DND_FILES
    HAS_DND = True
except Exception:
    DND_FILES = None
    HAS_DND = False

SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

BG_COLOR = "#0b0b10"
PANEL_COLOR = "#15151f"
CARD_COLOR = "#1e1e2e"
CARD_HOVER = "#2a2a42"
CARD_SELECTED = "#3a2f70"
ACCENT = "#8b6bff"
TEXT_COLOR = "#f3f3f8"
MUTED_COLOR = "#8d8da3"

THUMB_W, THUMB_H = 150, 90
COLS = 5


class ProfileEditor:
    def __init__(self, root, cfg, config_module, profile_index,
                 monitor_count, get_wallpaper_dir, on_close):
        self.root = root
        self.cfg = cfg
        self.config_module = config_module
        self.profile_index = profile_index
        self.monitor_count = monitor_count
        self.get_wallpaper_dir = get_wallpaper_dir
        self.on_close = on_close

        self.win = None
        self.thumb_cache = {}
        self.active_monitor = 0
        self.monitor_tab_labels = []
        self.grid_container = None
        self.watch_after = None
        self.last_snapshot = []

    def show(self):
        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=BG_COLOR)

        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        self.win.geometry(f"{sw}x{sh}+0+0")
        self.win.attributes("-alpha", 0.94)
        self.win.bind("<Escape>", lambda e: self.close())
        self.win.focus_force()

        # Arrastrar y soltar: asigna la foto a la pestaña de monitor activa
        if HAS_DND:
            try:
                self.win.drop_target_register(DND_FILES)
                self.win.dnd_bind("<<Drop>>", self._on_drop)
            except Exception as e:
                print("Arrastrar y soltar no disponible:", e)

        self._build_ui(sw, sh)
        self._start_folder_watch()

    def _build_ui(self, sw, sh):
        profile = self.config_module.get_profile(self.cfg, self.profile_index)

        panel_w = min(900, sw - 100)
        panel_h = min(620, sh - 100)
        panel = tk.Frame(self.win, bg=PANEL_COLOR, highlightthickness=1,
                          highlightbackground=ACCENT)
        panel.place(relx=0.5, rely=0.5, anchor="center", width=panel_w, height=panel_h)

        header = tk.Frame(panel, bg=PANEL_COLOR)
        header.pack(fill="x", padx=26, pady=(22, 6))

        self.name_var = tk.StringVar(value=profile["name"])
        name_entry = tk.Entry(header, textvariable=self.name_var, bg=PANEL_COLOR,
                               fg=TEXT_COLOR, insertbackground=TEXT_COLOR,
                               font=("Segoe UI", 16, "bold"), bd=0,
                               highlightthickness=0)
        name_entry.pack(side="left")

        close_btn = tk.Label(header, text="✕", bg=PANEL_COLOR, fg=MUTED_COLOR,
                              font=("Segoe UI", 14), cursor="hand2")
        close_btn.pack(side="right")
        close_btn.bind("<Button-1>", lambda e: self.close())

        tk.Label(panel, text="Elige la imagen para cada monitor de este perfil  •  "
                              "arrastra una foto o pulsa 'Añadir fondos' para abrir el explorador",
                 bg=PANEL_COLOR, fg=MUTED_COLOR, font=("Segoe UI", 10)
                 ).pack(anchor="w", padx=26, pady=(0, 10))

        # Pestañas de monitor
        tabs = tk.Frame(panel, bg=PANEL_COLOR)
        tabs.pack(fill="x", padx=26)
        self.monitor_tab_labels = []
        for m in range(self.monitor_count):
            assigned = profile["monitors"].get(str(m))
            text = f"  Monitor {m + 1}" + ("  ✓" if assigned else "  (vacío)") + "  "
            b = tk.Label(tabs, text=text, bg=CARD_COLOR, fg=TEXT_COLOR,
                         font=("Segoe UI", 10, "bold"), cursor="hand2", padx=6, pady=8)
            b.pack(side="left", padx=(0, 8), pady=4)
            b.bind("<Button-1>", lambda e, i=m: self._select_monitor_tab(i))
            self.monitor_tab_labels.append(b)

        clear_btn = tk.Label(tabs, text="Vaciar perfil", bg=PANEL_COLOR, fg=MUTED_COLOR,
                              font=("Segoe UI", 10), cursor="hand2")
        clear_btn.pack(side="right", padx=4)
        clear_btn.bind("<Button-1>", lambda e: self._clear_profile())

        self._refresh_tabs()

        # Grilla de imagenes con scroll
        canvas_frame = tk.Frame(panel, bg=PANEL_COLOR)
        canvas_frame.pack(fill="both", expand=True, padx=20, pady=(10, 10))

        canvas = tk.Canvas(canvas_frame, bg=PANEL_COLOR, highlightthickness=0)
        scrollbar = tk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        self.grid_container = tk.Frame(canvas, bg=PANEL_COLOR)

        self.grid_container.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.grid_container, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self._populate_grid()

        footer = tk.Frame(panel, bg=PANEL_COLOR)
        footer.pack(fill="x", padx=26, pady=(0, 20))
        tk.Label(footer, text="Esc para cerrar", bg=PANEL_COLOR, fg=MUTED_COLOR,
                 font=("Segoe UI", 9)).pack(side="left")

        add_btn = tk.Label(footer, text="＋ Añadir fondos", bg=CARD_COLOR, fg=TEXT_COLOR,
                            font=("Segoe UI", 10, "bold"), cursor="hand2", padx=8, pady=6)
        add_btn.pack(side="left", padx=(14, 0))
        add_btn.bind("<Button-1>", lambda e: self._open_wallpaper_folder())

        save_btn = tk.Label(footer, text="  Guardar nombre  ", bg=ACCENT, fg="#ffffff",
                             font=("Segoe UI", 10, "bold"), cursor="hand2", padx=6, pady=6)
        save_btn.pack(side="right")
        save_btn.bind("<Button-1>", lambda e: self._save_name())

    def _select_monitor_tab(self, index):
        self.active_monitor = index
        self._refresh_tabs()

    def _refresh_tabs(self):
        profile = self.config_module.get_profile(self.cfg, self.profile_index)
        for i, lbl in enumerate(self.monitor_tab_labels):
            assigned = profile["monitors"].get(str(i))
            text = f"  Monitor {i + 1}" + ("  ✓" if assigned else "  (vacío)") + "  "
            lbl.config(text=text)
            if i == self.active_monitor:
                lbl.config(bg=ACCENT, fg="#ffffff")
            else:
                lbl.config(bg=CARD_COLOR, fg=TEXT_COLOR)

    def _populate_grid(self):
        for child in self.grid_container.winfo_children():
            child.destroy()

        wp_dir = self.get_wallpaper_dir()
        os.makedirs(wp_dir, exist_ok=True)
        files = [f for f in sorted(os.listdir(wp_dir)) if f.lower().endswith(SUPPORTED_EXT)]

        if not files:
            tk.Label(self.grid_container,
                     text=f"No hay imágenes en:\n{wp_dir}",
                     bg=PANEL_COLOR, fg=MUTED_COLOR, font=("Segoe UI", 11),
                     justify="center").grid(row=0, column=0, padx=20, pady=40)
            return

        profile = self.config_module.get_profile(self.cfg, self.profile_index)
        current_path = profile["monitors"].get(str(self.active_monitor))

        row = col = 0
        for fname in files:
            path = os.path.join(wp_dir, fname)
            thumb = self._get_thumbnail(path)
            if thumb is None:
                continue

            selected = os.path.normcase(os.path.abspath(path)) == \
                       os.path.normcase(os.path.abspath(current_path)) if current_path else False

            card = tk.Frame(self.grid_container, bg=CARD_SELECTED if selected else CARD_COLOR,
                             cursor="hand2")
            card.grid(row=row, column=col, padx=8, pady=8)

            img_label = tk.Label(card, image=thumb, bg=card["bg"])
            img_label.image = thumb
            img_label.pack(padx=4, pady=(4, 2))

            name_label = tk.Label(card, text=os.path.splitext(fname)[0],
                                   bg=card["bg"], fg=MUTED_COLOR, font=("Segoe UI", 9))
            name_label.pack(pady=(0, 6))

            for widget in (card, img_label, name_label):
                widget.bind("<Button-1>", lambda e, p=path: self._assign_image(p))
                if not selected:
                    widget.bind("<Enter>", lambda e, c=card: c.config(bg=CARD_HOVER))
                    widget.bind("<Leave>", lambda e, c=card: c.config(bg=CARD_COLOR))

            col += 1
            if col >= COLS:
                col = 0
                row += 1

    def _get_thumbnail(self, path):
        if path in self.thumb_cache:
            return self.thumb_cache[path]
        try:
            img = Image.open(path)
            img.thumbnail((THUMB_W, THUMB_H))
            canvas_img = Image.new("RGB", (THUMB_W, THUMB_H), (28, 28, 43))
            offset = ((THUMB_W - img.width) // 2, (THUMB_H - img.height) // 2)
            canvas_img.paste(img, offset)
            tk_img = ImageTk.PhotoImage(canvas_img)
            self.thumb_cache[path] = tk_img
            return tk_img
        except Exception as e:
            print(f"No se pudo cargar miniatura de {path}: {e}")
            return None

    def _assign_image(self, path):
        self.config_module.set_profile_monitor_image(
            self.cfg, self.profile_index, self.active_monitor, path
        )
        self._refresh_tabs()
        self._populate_grid()

    # ------------------------------------------------------------------
    # Segundo metodo para anadir fondos: abrir la carpeta en el Explorador.
    # Mientras el editor esta abierto se vigila la carpeta y, si cambia,
    # la grilla se refresca sola (por ejemplo al copiar fotos nuevas).
    def _open_wallpaper_folder(self):
        self.config_module.open_wallpaper_folder(self.get_wallpaper_dir())
        self._start_folder_watch()

    def _folder_snapshot(self):
        wp_dir = self.get_wallpaper_dir()
        try:
            names = os.listdir(wp_dir)
        except OSError:
            return []
        return sorted(n for n in names if n.lower().endswith(SUPPORTED_EXT))

    def _start_folder_watch(self):
        self.last_snapshot = self._folder_snapshot()
        self._cancel_folder_watch()
        if self.win is not None and self.win.winfo_exists():
            self.watch_after = self.win.after(1200, self._folder_watch_tick)

    def _folder_watch_tick(self):
        self.watch_after = None
        if self.win is None or not self.win.winfo_exists():
            return
        snap = self._folder_snapshot()
        if snap != self.last_snapshot:
            self.last_snapshot = snap
            self._populate_grid()
        self.watch_after = self.win.after(1200, self._folder_watch_tick)

    def _cancel_folder_watch(self):
        if self.watch_after is not None:
            try:
                if self.win is not None and self.win.winfo_exists():
                    self.win.after_cancel(self.watch_after)
            except Exception:
                pass
            self.watch_after = None

    def _on_drop(self, event):
        try:
            raw = self.win.tk.splitlist(event.data)
        except Exception:
            raw = [event.data]

        files = [f for f in raw if os.path.isfile(f) and
                 f.lower().endswith(SUPPORTED_EXT)]
        if not files:
            return

        if len(files) == 1 or self.monitor_count <= 1:
            # Un solo archivo -> se asigna a la pestaña de monitor activa
            self._assign_image(files[0])
        else:
            # Varios archivos -> se reparten en orden empezando en la pestaña activa
            for offset, path in enumerate(files[: self.monitor_count]):
                m = (self.active_monitor + offset) % self.monitor_count
                self.config_module.set_profile_monitor_image(
                    self.cfg, self.profile_index, m, path
                )
            self._refresh_tabs()
            self._populate_grid()

    def _clear_profile(self):
        self.config_module.clear_profile(self.cfg, self.profile_index)
        self._refresh_tabs()
        self._populate_grid()

    def _save_name(self):
        self.config_module.set_profile_name(
            self.cfg, self.profile_index, self.name_var.get().strip() or
            self.config_module.get_profile(self.cfg, self.profile_index)["name"]
        )
        self.close()

    def close(self):
        self._cancel_folder_watch()
        if self.win is not None and self.win.winfo_exists():
            self.win.destroy()
        self.win = None
        if self.on_close:
            self.on_close()
