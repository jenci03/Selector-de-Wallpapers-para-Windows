"""
hotkey.py
---------
Escucha un atajo de teclado global usando la API nativa de Windows
(RegisterHotKey), corriendo en su propio hilo con un mensaje-loop.
Esto evita depender de librerías de "keylogger" de terceros.
"""

import threading
import win32con
import win32gui
import win32api

MODIFIER_MAP = {
    "ctrl": win32con.MOD_CONTROL,
    "alt": win32con.MOD_ALT,
    "shift": win32con.MOD_SHIFT,
    "win": win32con.MOD_WIN,
}


class HotkeyListener(threading.Thread):
    def __init__(self, callback, modifiers=("ctrl", "alt"), key="w"):
        super().__init__(daemon=True)
        self.callback = callback
        self.modifiers = 0
        for m in modifiers:
            self.modifiers |= MODIFIER_MAP.get(m.lower(), 0)
        self.vk = ord(key.upper()[0])
        self.hwnd = None
        self._class_atom = None

    def run(self):
        wc = win32gui.WNDCLASS()
        wc.lpfnWndProc = self._wnd_proc
        wc.lpszClassName = "WallpaperSelectorHotkeyWnd"
        wc.hInstance = win32api.GetModuleHandle(None)
        try:
            self._class_atom = win32gui.RegisterClass(wc)
        except win32gui.error:
            # La clase ya existe (por ejemplo, tras un reinicio del hilo)
            self._class_atom = wc.lpszClassName

        self.hwnd = win32gui.CreateWindow(
            self._class_atom,
            "WallpaperSelectorHotkeyWnd",
            0, 0, 0, 0, 0, 0, 0,
            wc.hInstance,
            None,
        )

        win32gui.RegisterHotKey(self.hwnd, 1, self.modifiers, self.vk)
        try:
            win32gui.PumpMessages()
        finally:
            win32gui.UnregisterHotKey(self.hwnd, 1)

    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        if msg == win32con.WM_HOTKEY:
            try:
                self.callback()
            except Exception as e:
                print("Error en callback del hotkey:", e)
            return 0
        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

    def stop(self):
        if self.hwnd:
            win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)
