"""Transparent drawing layer on top of the screen. Uses the Windows drawing library (GDI+); nothing to install."""
import ctypes
import math
from ctypes import POINTER, Structure, byref, c_byte, c_float, c_int, c_long, c_size_t, c_uint, c_uint32, c_void_p, c_wchar_p
from ctypes import wintypes as w

u32, g32, gp, k32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("gdi32"), ctypes.WinDLL("gdiplus"), ctypes.WinDLL("kernel32")

for _f, _a, _r in ((u32.GetDC, [c_void_p], c_void_p), (u32.ReleaseDC, [c_void_p, c_void_p], c_int), (g32.CreateCompatibleDC, [c_void_p], c_void_p),
                   (g32.SelectObject, [c_void_p, c_void_p], c_void_p), (g32.DeleteObject, [c_void_p], c_int), (g32.DeleteDC, [c_void_p], c_int),
                   (g32.BitBlt, [c_void_p, c_int, c_int, c_int, c_int, c_void_p, c_int, c_int, c_uint32], c_int),
                   (g32.CreateDIBSection, [c_void_p, c_void_p, c_uint, POINTER(c_void_p), c_void_p, c_uint32], c_void_p),
                   (u32.GetWindowLongW, [c_void_p, c_int], c_long), (u32.SetWindowLongW, [c_void_p, c_int, c_long], c_long),
                   (u32.GetAncestor, [c_void_p, c_uint], c_void_p)):
    _f.argtypes, _f.restype = _a, _r


class _Baslangic(Structure):
    _fields_ = [("surum", c_uint32), ("geri", c_void_p), ("a", c_int), ("b", c_int)]


class _Bilgi(Structure):
    _fields_ = [("boyut", c_uint32), ("en", c_long), ("boy", c_long), ("duzlem", w.WORD), ("bit", w.WORD), ("sikistirma", c_uint32), ("resim", c_uint32),
                ("x", c_long), ("y", c_long), ("kullanilan", c_uint32), ("onemli", c_uint32)]


class _Karisim(Structure):
    _fields_ = [("islem", c_byte), ("bayrak", c_byte), ("saydamlik", ctypes.c_ubyte), ("bicim", c_byte)]


class _Guncelle(Structure):
    _fields_ = [("cb", c_uint32), ("hdcDst", c_void_p), ("pptDst", c_void_p), ("psize", c_void_p), ("hdcSrc", c_void_p), ("pptSrc", c_void_p),
                ("crKey", c_uint32), ("pblend", c_void_p), ("dwFlags", c_uint32), ("prcDirty", c_void_p)]


class RectF(Structure):
    _fields_ = [("x", c_float), ("y", c_float), ("w", c_float), ("h", c_float)]


class PointF(Structure):
    _fields_ = [("x", c_float), ("y", c_float)]


_belirtec = c_size_t()
if gp.GdiplusStartup(byref(_belirtec), byref(_Baslangic(1, None, 0, 0)), None):
    raise OSError("The Windows drawing library (GDI+) could not be started.")


def argb(renk, a=255):
    return c_uint32(a << 24 | int(renk.lstrip("#"), 16))


class Yol:
    """GDI+ drawing path: curves, shapes, text."""
    def __init__(self):
        self.p = c_void_p()
        gp.GdipCreatePath(1, byref(self.p))          # 1: nested areas are filled too

    def __del__(self):
        if self.p:
            gp.GdipDeletePath(self.p)
            self.p = None

    def cizgiler(self, n, kapali=False):
        d = (PointF * len(n))(*[PointF(x, y) for x, y in n])
        gp.GdipStartPathFigure(self.p)
        gp.GdipAddPathLine2(self.p, d, len(n))
        if kapali:
            gp.GdipClosePathFigure(self.p)
        return self

    def egri(self, n):
        """Smooth curve through the points."""
        if len(n) == 1:
            n = [n[0], (n[0][0] + .1, n[0][1] + .1)]
        if len(n) == 2:
            return self.cizgiler(n)
        d = (PointF * len(n))(*[PointF(x, y) for x, y in n])
        gp.GdipStartPathFigure(self.p)
        gp.GdipAddPathCurve2(self.p, d, len(n), c_float(.5))
        return self

    def elips(self, x, y, en, boy):
        gp.GdipAddPathEllipse(self.p, c_float(x), c_float(y), c_float(en), c_float(boy))
        return self

    def yazi(self, metin, tip, em):
        """Adds text so that its baseline is y=0. Characters missing from the font come from a fallback font."""
        parcalar = []
        for h in metin:
            t = tip if h == " " or karakter_var(tip, h) else YEDEK
            if parcalar and parcalar[-1][0] == t:
                parcalar[-1][1] += h
            else:
                parcalar.append([t, h])
        if len(parcalar) == 1:
            return self._yazi(metin, tip, em, 0)
        x = 0.0
        for t, m in parcalar:
            self._yazi(m, t, em, x)
            x += genislik(m, t, em)
        return self

    def _yazi(self, metin, tip, em, x):
        aile, bicim, yuk, em_yuk = _aile(tip), c_void_p(), ctypes.c_uint16(), ctypes.c_uint16()
        gp.GdipGetCellAscent(aile, 0, byref(yuk))
        gp.GdipGetEmHeight(aile, 0, byref(em_yuk))
        gp.GdipStringFormatGetGenericTypographic(byref(bicim))
        r = RectF(x, -em * yuk.value / em_yuk.value, 0, 0)
        gp.GdipAddPathString(self.p, c_wchar_p(metin), len(metin), aile, 0, c_float(em), byref(r), bicim)
        return self

    def kaydir(self, dx, dy):
        m = c_void_p()
        gp.GdipCreateMatrix2(c_float(1), c_float(0), c_float(0), c_float(1), c_float(dx), c_float(dy), byref(m))
        gp.GdipTransformPath(self.p, m)
        gp.GdipDeleteMatrix(m)
        return self

    def sinir(self):
        r = RectF()
        gp.GdipGetPathWorldBounds(self.p, byref(r), None, None)
        return r.x, r.y, r.x + r.w, r.y + r.h


_aileler, _oran, _glif = {}, {}, {}
YEDEK = "Segoe UI"
g32.CreateFontW.restype = c_void_p
g32.CreateFontW.argtypes = [c_int] * 5 + [c_uint32] * 8 + [c_wchar_p]
g32.GetGlyphIndicesW.argtypes = [c_void_p, c_wchar_p, c_int, POINTER(ctypes.c_uint16), c_uint32]


def karakter_var(tip, h):
    """Does the font have a glyph for this character?"""
    if (tip, h) not in _glif:
        dc = g32.CreateCompatibleDC(None)
        f = g32.CreateFontW(-64, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 0, 0, tip)
        eski = g32.SelectObject(dc, f)
        n = ctypes.c_uint16()
        g32.GetGlyphIndicesW(dc, h, 1, byref(n), 1)
        g32.SelectObject(dc, eski)
        g32.DeleteObject(f)
        g32.DeleteDC(dc)
        _glif[tip, h] = n.value != 0xFFFF
    return _glif[tip, h]


def genislik(metin, tip, em):
    """Width taken by the text: from where it starts to the right edge of its ink, a small gap, and trailing spaces."""
    govde = metin.rstrip(" ")
    w = 0.0
    if govde:
        y = Yol()._yazi(govde, tip, em, 0)
        w = y.sinir()[2] + .07 * em
    return w + .28 * em * (len(metin) - len(govde))


def _aile(tip):
    if tip not in _aileler:
        a = c_void_p()
        _aileler[tip] = a if gp.GdipCreateFontFamilyFromName(c_wchar_p(tip), None, byref(a)) == 0 else None
    return _aileler[tip] or _aile("Segoe UI")


def tip_var(tip):
    _aile(tip)
    return _aileler[tip] is not None


def buyuk_harf_orani(tip):
    """Ratio of capital height to font size."""
    if tip not in _oran:
        l = []
        for h in "EDNRU":
            s = Yol().yazi(h, tip, 100).sinir()
            l.append((s[3] - s[1]) / 100)
        _oran[tip] = sorted(l)[2] or .7
    return _oran[tip]


class Resim:
    """Transparent picture in memory."""
    def __init__(self, en, boy):
        self.en, self.boy = en, boy
        b = _Bilgi(40, en, -boy, 1, 32, 0, 0, 0, 0, 0, 0)
        bit = c_void_p()
        self.dc = g32.CreateCompatibleDC(None)
        self.bmp = g32.CreateDIBSection(self.dc, byref(b), 0, byref(bit), None, 0)
        if not self.bmp:
            raise OSError("The drawing area could not be allocated.")
        self.eski = g32.SelectObject(self.dc, self.bmp)
        self.bit = bit
        self.g, self.im = c_void_p(), c_void_p()
        gp.GdipCreateBitmapFromScan0(en, boy, en * 4, 0xE200B, bit, byref(self.im))
        gp.GdipGetImageGraphicsContext(self.im, byref(self.g))
        gp.GdipSetSmoothingMode(self.g, 4)
        gp.GdipSetPixelOffsetMode(self.g, 4)
        self.d = (1.0, 0.0, 0.0)

    def gorus(self, d):
        """View: drawings are given in page coordinates and shown z times larger, moved by (tx, ty)."""
        self.d = d = tuple(map(float, d))
        if d == (1.0, 0.0, 0.0):
            gp.GdipResetWorldTransform(self.g)
            return
        m = c_void_p()
        gp.GdipCreateMatrix2(c_float(d[0]), c_float(0), c_float(0), c_float(d[0]), c_float(d[1]), c_float(d[2]), byref(m))
        gp.GdipSetWorldTransform(self.g, m)
        gp.GdipDeleteMatrix(m)

    def sinirla(self, r):
        """Limits drawing to rectangle r of the picture (in pixels, whatever the view is)."""
        if r:
            gp.GdipResetWorldTransform(self.g)
            gp.GdipSetClipRectI(self.g, r[0], r[1], r[2] - r[0], r[3] - r[1], 0)
            self.gorus(self.d)
        else:
            gp.GdipResetClip(self.g)

    def disla(self, maskeler):
        """Closes the erased areas to drawing; pass the returned value to geri_yukle() to undo."""
        d = c_uint()
        gp.GdipSaveGraphics(self.g, byref(d))
        for noktalar, yaricap in maskeler:
            y = Yol()
            if len(noktalar) == 1:
                (x, z), r = noktalar[0], yaricap
                y.elips(x - r, z - r, 2 * r, 2 * r)
            else:
                y.cizgiler(noktalar)
                k = c_void_p()
                gp.GdipCreatePen1(argb("#000000"), c_float(2 * yaricap), 2, byref(k))
                gp.GdipSetPenLineCap197819(k, 2, 2, 2)
                gp.GdipSetPenLineJoin(k, 2)
                gp.GdipWidenPath(y.p, k, None, c_float(.25))
                gp.GdipDeletePen(k)
            gp.GdipSetClipPath(self.g, y.p, 4)
        return d

    def geri_yukle(self, d):
        gp.GdipRestoreGraphics(self.g, d)

    def baytlar(self):
        self.bitir()
        return ctypes.string_at(self.bit, self.en * self.boy * 4)

    def temizle(self, renk=None):
        gp.GdipGraphicsClear(self.g, argb(renk) if renk else c_uint32(0))

    def ciz(self, yol, renk, kalinlik, a=255):
        k = c_void_p()
        gp.GdipCreatePen1(argb(renk, a), c_float(kalinlik), 2, byref(k))
        gp.GdipSetPenLineCap197819(k, 2, 2, 2)
        gp.GdipSetPenLineJoin(k, 2)
        gp.GdipDrawPath(self.g, k, yol.p)
        gp.GdipDeletePen(k)

    def doldur(self, yol, renk, a=255):
        f = c_void_p()
        gp.GdipCreateSolidFill(argb(renk, a), byref(f))
        gp.GdipFillPath(self.g, f, yol.p)
        gp.GdipDeleteBrush(f)

    def bitir(self):
        gp.GdipFlush(self.g, 1)
        g32.GdiFlush()

    def kopyala(self, kaynak, r):
        kaynak.bitir()
        self.bitir()
        g32.BitBlt(self.dc, r[0], r[1], r[2] - r[0], r[3] - r[1], kaynak.dc, r[0], r[1], 0xCC0020)
        g32.GdiFlush()

    def png(self, dosya, zemin=None):
        """Saves as PNG; transparent areas can get a background colour."""
        self.bitir()
        h = Resim(self.en, self.boy)
        if zemin:
            h.temizle(zemin)
        gp.GdipDrawImageI(h.g, self.im, 0, 0)
        kimlik = (c_byte * 16)(*[b - 256 if b > 127 else b for b in bytes.fromhex("06F47C55041AD3119A730000F81EF32E")])
        s = gp.GdipSaveImageToFile(h.im, c_wchar_p(dosya), byref(kimlik), None)
        h.sil()
        if s:
            raise OSError("The picture could not be saved: " + dosya)

    def sil(self):
        gp.GdipDeleteGraphics(self.g)
        gp.GdipDisposeImage(self.im)
        g32.SelectObject(self.dc, self.eski)
        g32.DeleteObject(self.bmp)
        g32.DeleteDC(self.dc)


def ekran_goruntusu(en, boy):
    r = Resim(en, boy)
    dc = u32.GetDC(None)
    g32.BitBlt(r.dc, 0, 0, en, boy, dc, 0, 0, 0xCC0020 | 0x40000000)
    u32.ReleaseDC(None, dc)
    g32.GdiFlush()
    # The alpha byte is empty in a screen copy; make all of it opaque.
    dizi = (ctypes.c_ubyte * (en * boy * 4)).from_address(r.bit.value)
    memoryview(dizi).cast("B")[3::4] = b"\xff" * (en * boy)
    return r


def pencere_no(tk_pencere):
    return int(tk_pencere.wm_frame(), 16)


u32.SetWindowLongPtrW.argtypes, u32.SetWindowLongPtrW.restype = [c_void_p, c_int, c_void_p], c_void_p


def ustunde_tut(ust, alt):
    """Binds window ust to alt in Windows: even if alt is clicked and raised, ust always stays above it."""
    u32.SetWindowLongPtrW(pencere_no(ust), -8, pencere_no(alt))


def odak_alma(pencere):
    """The window does not come forward or steal keyboard focus when clicked."""
    h = pencere_no(pencere)
    u32.SetWindowLongW(h, -20, u32.GetWindowLongW(h, -20) | 0x8000000)


class _FareNoktasi(Structure):
    _fields_ = [("x", c_int), ("y", c_int), ("zaman", c_uint32), ("ek", c_size_t)]


u32.GetMouseMovePointsEx.argtypes = [c_uint, POINTER(_FareNoktasi), POINTER(_FareNoktasi), c_int, c_uint32]


def fare_gecmisi(x, y, zaman, onceki):
    """Mouse movements that Windows merged while the program was busy: screen points between onceki and zaman."""
    d = (_FareNoktasi * 64)()
    # The search uses the position only (time 0): the time of a button event may not match that of the movement exactly.
    n = u32.GetMouseMovePointsEx(ctypes.sizeof(_FareNoktasi), byref(_FareNoktasi(x & 0xFFFF, y & 0xFFFF, 0, 0)), d, 64, 1)
    s = []
    for p in d[:max(n, 0)]:               # newest to oldest
        if p.zaman <= onceki:
            break
        q = (p.x - 65536 if p.x > 32767 else p.x, p.y - 65536 if p.y > 32767 else p.y)
        if p.zaman <= zaman and q != (x, y):
            s.append(q)
    return s[::-1]


def katmanli_yap(hwnd):
    """Makes the window transparent, click-through and never focused."""
    u32.SetWindowLongW(hwnd, -20, u32.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20 | 0x80 | 0x8000000)


def ekrana_ver(hwnd, resim, r=None):
    """Shows the picture (or only the changed part r) in the window."""
    resim.bitir()
    boyut, sifir, kar = w.SIZE(resim.en, resim.boy), w.POINT(0, 0), _Karisim(0, 0, 255, 1)
    d = w.RECT(*r) if r else None
    b = _Guncelle(ctypes.sizeof(_Guncelle), None, ctypes.addressof(sifir), ctypes.addressof(boyut), resim.dc, ctypes.addressof(sifir), 0, ctypes.addressof(kar), 2, ctypes.addressof(d) if d else None)
    return u32.UpdateLayeredWindowIndirect(c_void_p(hwnd), byref(b))


def uzaklik(p, a, b):
    """Distance from point p to segment a-b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    u = dx * dx + dy * dy
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / u)) if u else 0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
