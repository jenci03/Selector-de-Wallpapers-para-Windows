"""
main.py
-------
Punto de entrada de "Selector de Fondos". Inicializa:
  - la ventana raiz de Tkinter (oculta),
  - el gestor de wallpapers (WallpaperManager),
  - el listener del atajo de teclado global,
  - el icono de la bandeja del sistema.

Cualquier error durante el arranque se guarda en:
    %APPDATA%\\WallpaperSelector\\error.log
y se muestra en un cuadro de dialogo, para que nunca falle "en silencio".

Ejecutar con pythonw.exe para que no aparezca ventana de consola:
    pythonw.exe main.py
"""

import os
import sys
import traceback
import winreg
import tkinter as tk

# tkinterdnd2 habilita "arrastrar y soltar" desde el Explorador de Windows.
# Es opcional: si no esta instalada o falla, la app igual debe abrir
# (simplemente sin esa funcion extra).
try:
    from tkinterdnd2 import TkinterDnD
    HAS_DND = True
except Exception:
    TkinterDnD = None
    HAS_DND = False

import config
from wallpaper_manager import WallpaperManager
from overlay import HoneycombOverlay
from hotkey import HotkeyListener
from tray import TrayApp

APP_NAME = "WallpaperSelector"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _is_frozen():
    """True cuando corre como .exe compilado con PyInstaller."""
    return getattr(sys, "frozen", False)


class App:
    def __init__(self):
        self.cfg = config.load_config()
        config.ensure_wallpaper_dir(self.cfg)

        if HAS_DND:
            self.root = TkinterDnD.Tk()
        else:
            self.root = tk.Tk()
        self.root.withdraw()  # la ventana raiz nunca se muestra

        self.wm = WallpaperManager()
        self.overlay = HoneycombOverlay(
            self.root,
            self.wm,
            get_wallpaper_dir=lambda: self.cfg["wallpaper_dir"],
            cfg=self.cfg,
        )

        self.hotkey_listener = HotkeyListener(
            callback=self._on_hotkey,
            modifiers=self.cfg["hotkey_modifiers"],
            key=self.cfg["hotkey_key"],
        )
        self.hotkey_listener.start()

        self.tray = TrayApp(
            on_open=self._on_hotkey,
            on_open_folder=self._open_wallpaper_folder,
            on_toggle_startup=self._toggle_startup,
            on_exit=self._exit,
            is_startup_enabled=self._is_startup_enabled,
            hotkey_label=self._hotkey_label(),
        )
        self.tray.run_detached()

    # ------------------------------------------------------------------
    def _hotkey_label(self):
        mods = " + ".join(m.capitalize() for m in self.cfg["hotkey_modifiers"])
        key = self.cfg["hotkey_key"].upper()
        return f"{mods} + {key}" if mods else key

    def _on_hotkey(self):
        # Llamado desde otro hilo (hotkey) o desde el tray (otro hilo tambien):
        # siempre se debe agendar en el hilo de Tkinter con root.after.
        self.root.after(0, self.overlay.show)

    def _on_change_folder(self, new_dir):
        self.cfg["wallpaper_dir"] = new_dir
        config.save_config(self.cfg)

    def _open_wallpaper_folder(self):
        config.open_wallpaper_folder(self.cfg["wallpaper_dir"])

    # ------------------------------------------------------------------
    def _is_startup_enabled(self):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ)
            winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return False

    def _startup_command(self):
        if _is_frozen():
            # Corriendo como .exe compilado: apunta directo al .exe
            return f'"{sys.executable}"'
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.exists(pythonw):
            pythonw = sys.executable
        script = os.path.abspath(__file__)
        return f'"{pythonw}" "{script}"'

    def _toggle_startup(self):
        enabled = self._is_startup_enabled()
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_ALL_ACCESS)
        if enabled:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        else:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, self._startup_command())
        winreg.CloseKey(key)

    # ------------------------------------------------------------------
    def _exit(self):
        try:
            self.hotkey_listener.stop()
        except Exception:
            pass
        self.root.after(0, self.root.quit)

    def run(self):
        self.root.mainloop()


def _log_path():
    os.makedirs(config.CONFIG_DIR, exist_ok=True)
    return os.path.join(config.CONFIG_DIR, "error.log")


def main():
    try:
        App().run()
    except Exception:
        err_text = traceback.format_exc()
        try:
            with open(_log_path(), "a", encoding="utf-8") as f:
                f.write(err_text + "\n" + ("-" * 60) + "\n")
        except Exception:
            pass
        try:
            import tkinter.messagebox as messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Selector de Fondos - No pudo iniciar",
                "La aplicacion encontro un error al arrancar.\n\n"
                f"Se guardo el detalle en:\n{_log_path()}\n\n"
                f"{err_text.strip().splitlines()[-1] if err_text.strip() else ''}",
            )
        except Exception:
            print(err_text)


if __name__ == "__main__":
    if sys.platform != "win32":
        print("Esta aplicacion solo funciona en Windows.")
        sys.exit(1)
    main()
