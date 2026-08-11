"""
config.py
---------
Maneja la configuracion persistente de la app: carpeta donde estan los
fondos de pantalla, el atajo de teclado, y los "perfiles" del panal
(cada perfil guarda que imagen va en cada monitor).

Se guarda en: %APPDATA%\\WallpaperSelector\\config.json
"""

import json
import os

APPDATA = os.environ.get("APPDATA", os.path.expanduser("~"))
CONFIG_DIR = os.path.join(APPDATA, "WallpaperSelector")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")

DEFAULT_WALLPAPER_DIR = os.path.join(
    os.path.expanduser("~"), "Pictures", "Wallpapers"
)

NUM_PROFILES = 10
SETTINGS_VERSION = 2


def _default_profiles():
    return [{"name": f"Perfil {i + 1}", "monitors": {}} for i in range(NUM_PROFILES)]


DEFAULTS = {
    "wallpaper_dir": DEFAULT_WALLPAPER_DIR,
    # Modificadores validos: "ctrl", "alt", "shift", "win"
    "hotkey_modifiers": ["ctrl"],
    "hotkey_key": "w",
    "profiles": _default_profiles(),
    "settings_version": SETTINGS_VERSION,
}


def load_config():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULTS)
        return json.loads(json.dumps(DEFAULTS))

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Migracion de configs antiguas: a partir de la version 2 el atajo
        # por defecto es Ctrl + W (antes era Ctrl + Alt + W).
        if data.get("settings_version", 1) < SETTINGS_VERSION:
            data["hotkey_modifiers"] = DEFAULTS["hotkey_modifiers"]
            data["hotkey_key"] = DEFAULTS["hotkey_key"]
            data["settings_version"] = SETTINGS_VERSION
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        merged = json.loads(json.dumps(DEFAULTS))
        merged.update(data)
        # Asegura que siempre haya al menos NUM_PROFILES perfiles
        profiles = merged.get("profiles") or []
        while len(profiles) < NUM_PROFILES:
            profiles.append({"name": f"Perfil {len(profiles) + 1}", "monitors": {}})
        merged["profiles"] = profiles
        return merged
    except Exception:
        return json.loads(json.dumps(DEFAULTS))


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def ensure_wallpaper_dir(cfg):
    os.makedirs(cfg["wallpaper_dir"], exist_ok=True)
    return cfg["wallpaper_dir"]


def open_wallpaper_folder(path):
    """Abre 'path' en el Explorador de Windows y lo trae por encima de
    las demás ventanas (como las del propio selector, que son 'topmost').

    La ventana del Explorador se mantiene encima mientras tenga el foco;
    en cuanto el usuario pasa a otra ventana, vuelve a su comportamiento
    normal (para no quedar flotando sobre todo).
    """
    import threading
    import time
    import urllib.parse

    import pythoncom
    import win32con
    import win32gui
    from win32com.client import Dispatch

    os.makedirs(path, exist_ok=True)
    os.startfile(path)
    target = os.path.normcase(os.path.abspath(path))

    def _foreground():
        try:
            pythoncom.CoInitialize()
        except Exception:
            return
        try:
            shell = Dispatch("Shell.Application")
            hwnd = None
            deadline = time.time() + 4.0
            while time.time() < deadline:
                for w in shell.Windows():
                    try:
                        url = w.LocationURL or ""
                        folder = os.path.normcase(os.path.normpath(
                            urllib.parse.unquote(url).replace("file:///", "", 1)))
                        if folder == target:
                            hwnd = int(w.HWND)
                            break
                    except Exception:
                        continue
                if hwnd:
                    break
                time.sleep(0.15)
            if not hwnd:
                return
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.BringWindowToTop(hwnd)
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0,
                                  win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
                                  | win32con.SWP_SHOWWINDOW)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
                pass
            while True:
                time.sleep(0.25)
                try:
                    if win32gui.GetForegroundWindow() != hwnd:
                        break
                except Exception:
                    break
            win32gui.SetWindowPos(hwnd, win32con.HWND_NOTOPMOST, 0, 0, 0, 0,
                                  win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)
        except Exception:
            pass
        finally:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    threading.Thread(target=_foreground, daemon=True).start()


def get_profile(cfg, index):
    return cfg["profiles"][index]


def set_profile_monitor_image(cfg, index, monitor_index, image_path):
    cfg["profiles"][index]["monitors"][str(monitor_index)] = image_path
    save_config(cfg)


def set_profile_name(cfg, index, name):
    cfg["profiles"][index]["name"] = name
    save_config(cfg)


def clear_profile(cfg, index):
    cfg["profiles"][index]["monitors"] = {}
    save_config(cfg)
