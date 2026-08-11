"""
tray.py
-------
Ícono en la bandeja del sistema (system tray) con menú: abrir selector,
abrir carpeta de fondos, iniciar con Windows y salir.
"""

import os
import sys
import threading
from PIL import Image, ImageDraw
import pystray


def _make_icon_image():
    """Genera un ícono simple (un cuadro/monitor estilizado) si no hay uno propio."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 10, 60, 46], radius=8, fill=(139, 107, 255, 255))
    d.rectangle([26, 46, 38, 54], fill=(139, 107, 255, 255))
    d.rectangle([16, 54, 48, 58], fill=(139, 107, 255, 255))
    d.rounded_rectangle([10, 15, 54, 41], radius=4, fill=(20, 20, 32, 255))
    return img


class TrayApp:
    def __init__(self, on_open, on_open_folder, on_toggle_startup,
                 on_exit, is_startup_enabled, hotkey_label):
        self.on_open = on_open
        self.on_open_folder = on_open_folder
        self.on_toggle_startup = on_toggle_startup
        self.on_exit = on_exit
        self.is_startup_enabled = is_startup_enabled
        self.hotkey_label = hotkey_label

        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        image = Image.open(icon_path) if os.path.exists(icon_path) else _make_icon_image()

        self.icon = pystray.Icon(
            "WallpaperSelector",
            image,
            "Selector de Fondos",
            menu=self._build_menu(),
        )

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(f"Abrir selector  ({self.hotkey_label})", lambda: self.on_open()),
            pystray.MenuItem("Abrir carpeta de fondos", lambda: self.on_open_folder()),
            pystray.MenuItem(
                "Iniciar con Windows",
                lambda: self.on_toggle_startup(),
                checked=lambda item: self.is_startup_enabled(),
            ),
            pystray.MenuItem("Salir", lambda: self._exit()),
        )

    def _exit(self):
        self.icon.stop()
        self.on_exit()

    def run_detached(self):
        thread = threading.Thread(target=self.icon.run, daemon=True)
        thread.start()
        return thread
