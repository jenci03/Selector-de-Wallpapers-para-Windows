"""
wallpaper_manager.py
---------------------
Controla el fondo de pantalla de Windows, permitiendo asignar una imagen
distinta a cada monitor conectado. Usa la interfaz COM nativa
IDesktopWallpaper (disponible desde Windows 8 en adelante), que es la
misma que usa el propio "Personalizar > Fondo" de Windows.
"""

import comtypes
from comtypes import client, GUID, COMMETHOD, HRESULT, IUnknown
from ctypes import c_int, c_uint, POINTER
from ctypes.wintypes import BOOL, UINT, LPCWSTR, LPWSTR

CLSID_DesktopWallpaper = GUID('{C2CF3110-460E-4FC1-B9D0-8A1C0C9CC4BD}')
IID_IDesktopWallpaper = GUID('{B92B56A9-8B55-4E14-9A89-0199BBB6F93B}')


class IDesktopWallpaper(IUnknown):
    _iid_ = IID_IDesktopWallpaper
    _methods_ = [
        COMMETHOD([], HRESULT, 'SetWallpaper',
                  (['in'], LPCWSTR, 'monitorID'),
                  (['in'], LPCWSTR, 'wallpaper')),
        COMMETHOD([], HRESULT, 'GetWallpaper',
                  (['in'], LPCWSTR, 'monitorID'),
                  (['out'], POINTER(LPWSTR), 'wallpaper')),
        COMMETHOD([], HRESULT, 'GetMonitorDevicePathAt',
                  (['in'], UINT, 'monitorIndex'),
                  (['out'], POINTER(LPWSTR), 'monitorID')),
        COMMETHOD([], HRESULT, 'GetMonitorDevicePathCount',
                  (['out'], POINTER(UINT), 'count')),
        COMMETHOD([], HRESULT, 'GetMonitorRECT',
                  (['in'], LPCWSTR, 'monitorID'),
                  (['out'], POINTER(c_int), 'displayRect')),
        COMMETHOD([], HRESULT, 'SetBackgroundColor',
                  (['in'], c_uint, 'color')),
        COMMETHOD([], HRESULT, 'GetBackgroundColor',
                  (['out'], POINTER(c_uint), 'color')),
        COMMETHOD([], HRESULT, 'SetPosition',
                  (['in'], c_int, 'position')),
        COMMETHOD([], HRESULT, 'GetPosition',
                  (['out'], POINTER(c_int), 'position')),
        COMMETHOD([], HRESULT, 'SetSlideshow',
                  (['in'], POINTER(IUnknown), 'items')),
        COMMETHOD([], HRESULT, 'GetSlideshow',
                  (['out'], POINTER(POINTER(IUnknown)), 'items')),
        COMMETHOD([], HRESULT, 'SetSlideshowOptions',
                  (['in'], c_int, 'options'),
                  (['in'], UINT, 'slideshowTick')),
        COMMETHOD([], HRESULT, 'GetSlideshowOptions',
                  (['out'], POINTER(c_int), 'options'),
                  (['out'], POINTER(UINT), 'slideshowTick')),
        COMMETHOD([], HRESULT, 'AdvanceSlideshow',
                  (['in'], LPCWSTR, 'monitorID'),
                  (['in'], c_int, 'direction')),
        COMMETHOD([], HRESULT, 'GetStatus',
                  (['out'], POINTER(c_int), 'state')),
        COMMETHOD([], HRESULT, 'Enable',
                  (['in'], BOOL, 'enable')),
    ]


class WallpaperManager:
    """Envoltorio sencillo para asignar wallpapers por monitor."""

    def __init__(self):
        comtypes.CoInitialize()
        self._dw = client.CreateObject(
            CLSID_DesktopWallpaper, interface=IDesktopWallpaper
        )

    def get_monitor_ids(self):
        """Devuelve la lista de IDs de monitor (en el orden que Windows los reporta)."""
        count = self._dw.GetMonitorDevicePathCount()
        ids = []
        for i in range(count):
            ids.append(self._dw.GetMonitorDevicePathAt(i))
        return ids

    def set_wallpaper(self, monitor_id, image_path):
        """Asigna una imagen a un monitor específico (por su ID)."""
        self._dw.SetWallpaper(monitor_id, image_path)

    def set_wallpaper_all(self, image_path):
        """Asigna la misma imagen a todos los monitores."""
        for mid in self.get_monitor_ids():
            self.set_wallpaper(mid, image_path)
