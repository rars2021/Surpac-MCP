"""Captura de ventanas sin tomar el mouse ni el foco: PrintWindow(PW_RENDERFULLCONTENT) sobre el HWND.

    ventanas(regex)             -> [(hwnd, titulo, pid)]
    capturar(hwnd, ruta_png)    -> ruta
"""
import ctypes
import re
from ctypes import wintypes

import win32con
import win32gui
import win32process
import win32ui
from PIL import Image

PW_RENDERFULLCONTENT = 2
ctypes.windll.user32.SetProcessDPIAware()


def ventanas(patron=None, pid=None, visibles=True):
    out = []

    def cb(h, _):
        if visibles and not win32gui.IsWindowVisible(h):
            return True
        t = win32gui.GetWindowText(h)
        if not t:
            return True
        _tid, p = win32process.GetWindowThreadProcessId(h)
        if (patron is None or re.search(patron, t)) and (pid is None or p == pid):
            out.append((h, t, p))
        return True

    win32gui.EnumWindows(cb, None)
    return out


def capturar(hwnd, ruta, recorte_borde=True):
    if win32gui.IsIconic(hwnd):
        raise RuntimeError("la ventana esta minimizada; PrintWindow no la dibuja")
    l, t, r, b = win32gui.GetWindowRect(hwnd)
    w, h = r - l, b - t
    hdc = win32gui.GetWindowDC(hwnd)
    src = win32ui.CreateDCFromHandle(hdc)
    mem = src.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(src, w, h)
    mem.SelectObject(bmp)
    ok = ctypes.windll.user32.PrintWindow(hwnd, mem.GetSafeHdc(), PW_RENDERFULLCONTENT)
    info = bmp.GetInfo()
    img = Image.frombuffer("RGB", (info["bmWidth"], info["bmHeight"]), bmp.GetBitmapBits(True), "raw", "BGRX", 0, 1)
    win32gui.DeleteObject(bmp.GetHandle())
    mem.DeleteDC()
    src.DeleteDC()
    win32gui.ReleaseDC(hwnd, hdc)
    if not ok:
        raise RuntimeError("PrintWindow fallo")
    if recorte_borde:  # Windows 10/11: borde invisible de ~7 px alrededor de la ventana
        rect = wintypes.RECT()
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect)) == 0:
            img = img.crop((rect.left - l, rect.top - t, rect.right - l, rect.bottom - t))
    # apps sin DPI-awareness (Java 6 de SPSS) se dibujan a escala logica: recortar el sobrante negro
    caja = img.getbbox()
    if caja:
        img = img.crop(caja)
    img.save(ruta)
    return ruta


def mover(hwnd, x, y, w, h):
    """Posiciona/redimensiona sin activar ni traer al frente."""
    win32gui.SetWindowPos(hwnd, 0, x, y, w, h, win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER)


def recortar_grafico(ruta):
    """Recorta al area grafica de Surpac: el marco verde del viewport activo son filas/columnas con un tramo
    verde continuo largo (las trazas verdes de los sondajes no forman lineas tan largas)."""
    img = Image.open(ruta).convert("RGB")
    w, h = img.size
    px = img.load()

    def verde(p):
        return p[1] > 140 and p[0] < 90 and p[2] < 90

    def tramo_max(seq):
        mejor = act = 0
        for v in seq:
            act = act + 1 if v else 0
            mejor = max(mejor, act)
        return mejor

    filas = [y for y in range(h) if tramo_max(verde(px[x, y]) for x in range(w)) > w * 0.4]
    cols = [x for x in range(w) if tramo_max(verde(px[x, y]) for y in range(h)) > h * 0.3]
    if not filas or not cols:
        return ruta
    img.crop((min(cols) + 3, min(filas) + 3, max(cols) - 2, max(filas) - 2)).save(ruta)
    return ruta
