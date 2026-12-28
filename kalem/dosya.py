"""Saving and opening work (.akalem files) and writing pages as PDF. Nothing to install."""
import json
import os
import zlib

from .katman import Resim
from .kesir import KesirOge
from .ogeler import CizgiOge, SekilOge, YaziOge

UZANTI = ".akalem"
SURUM = 1


def _n(l):
    return [[round(x, 1), round(y, 1)] for x, y in l]


def _t(l):
    return [(float(x), float(y)) for x, y in l]


def _sil(o):
    return [[_n(n), round(r, 2)] for n, r in o.silinen]


def oge_yaz(o):
    if isinstance(o, YaziOge):
        d = {"tur": "yazi", "metin": o.metin, "tip": o.tip, "renk": o.renk, "x": o.x, "taban": o.taban, "boy": o.boy, "murekkep": [_n(c) for c in o.murekkep],
             "mboy": o.mboy, "mtaban": o.mtaban, "secenekler": list(o.secenekler), "duzeltildi": o.duzeltildi, "okunan": o.okunan}
    elif isinstance(o, KesirOge):
        d = {"tur": "kesir", "pay": o.pay and oge_yaz(o.pay), "payda": o.payda and oge_yaz(o.payda), "x0": o.x0, "x1": o.x1, "y": o.y, "renk": o.renk, "kalinlik": o.kalinlik}
    elif isinstance(o, SekilOge):
        d = {"tur": "sekil", "sekil": o.tur, "a": list(o.a), "b": list(o.b), "renk": o.renk, "kalinlik": o.kalinlik}
    else:
        d = {"tur": "cizgi", "noktalar": _n(o.noktalar), "renk": o.renk, "kalinlik": o.kalinlik, "fosfor": o.fosfor}
    if o.silinen:
        d["silinen"] = _sil(o)
    return d


def oge_oku(d):
    t = d["tur"]
    if t == "yazi":
        o = YaziOge(d["metin"], d["tip"], d["renk"], float(d["x"]), float(d["taban"]), float(d["boy"]), [_t(c) for c in d["murekkep"]],
                    float(d["mboy"]), float(d["mtaban"]), list(d.get("secenekler", [])), bool(d.get("duzeltildi")))
        o.okunan = d.get("okunan", o.metin)
    elif t == "kesir":
        o = KesirOge(d["pay"] and oge_oku(d["pay"]), d["payda"] and oge_oku(d["payda"]), float(d["x0"]), float(d["x1"]), float(d["y"]), d["renk"], float(d["kalinlik"]))
    elif t == "sekil":
        o = SekilOge(d["sekil"], tuple(d["a"]), tuple(d["b"]), d["renk"], float(d["kalinlik"]))
    elif t == "cizgi":
        o = CizgiOge(_t(d["noktalar"]), d["renk"], float(d["kalinlik"]), bool(d.get("fosfor")))
    else:
        raise ValueError("unknown item: " + t)
    if d.get("silinen"):
        o.silinen = tuple((_t(n), float(r)) for n, r in d["silinen"])
    return o


def kaydet(yol, sayfalar, no):
    """sayfalar: [{"ogeler": [...], "zemin": int, "gorus": (z, tx, ty)}, ...]. Written to a temporary file first, so a failure never spoils the old file."""
    v = {"program": "Akilli Kalem", "surum": SURUM, "sayfa": no,
         "sayfalar": [{"zemin": s["zemin"], "gorus": list(s["gorus"]), "ogeler": [oge_yaz(o) for o in s["ogeler"]]} for s in sayfalar]}
    gecici = yol + ".yaziliyor"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(gecici, yol)


def ac(yol):
    with open(yol, encoding="utf-8") as f:
        v = json.load(f)
    if v.get("program") != "Akilli Kalem" or not v.get("sayfalar"):
        raise ValueError("not a Smart Pen file")
    s = [{"ogeler": [oge_oku(d) for d in p["ogeler"]], "zemin": int(p.get("zemin", 0)) % 3, "gorus": tuple(map(float, p.get("gorus", (1, 0, 0))))} for p in v["sayfalar"]]
    return s, min(max(0, int(v.get("sayfa", 0))), len(s) - 1)


def sayfa_resmi(ogeler, zemin, ekran, en_cok=2400):
    """Draws a page on an opaque picture: the screen area together with everything written outside it."""
    x0, y0, x1, y1 = 0, 0, ekran[0], ekran[1]
    for o in ogeler:
        s = o.sinir()
        x0, y0, x1, y1 = min(x0, s[0] - 20), min(y0, s[1] - 20), max(x1, s[2] + 20), max(y1, s[3] + 20)
    k = min(2.0, en_cok / max(x1 - x0, y1 - y0))
    r = Resim(max(1, int((x1 - x0) * k)), max(1, int((y1 - y0) * k)))
    r.temizle(zemin or "#FFFFFF")
    r.gorus((k, -x0 * k, -y0 * k))
    for o in sorted(ogeler, key=lambda o: not getattr(o, "fosfor", False)):
        o.goster(r)
    return r, k


def pdf_yaz(yol, resimler):
    """resimler: [(Resim, scale), ...] -> a PDF with one page each. The pictures are stored without loss (Flate)."""
    nesne, sayfa_no = [], []

    def ekle(b):
        nesne.append(b)
        return len(nesne)
    katalog, sayfalar = ekle(None), ekle(None)
    for r, k in resimler:
        b = r.baytlar()
        rgb = bytearray(r.en * r.boy * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = b[2::4], b[1::4], b[0::4]           # BGRA -> RGB
        veri = zlib.compress(bytes(rgb), 6)
        gw, gh = r.en * .75 / k, r.boy * .75 / k                              # the page is as big as on a 96 dpi screen
        im = ekle(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n"
                  % (r.en, r.boy, len(veri)) + veri + b"\nendstream")
        ic = b"q %.2f 0 0 %.2f 0 0 cm /Im0 Do Q" % (gw, gh)
        cz = ekle(b"<< /Length %d >>\nstream\n" % len(ic) + ic + b"\nendstream")
        sayfa_no.append(ekle(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /XObject << /Im0 %d 0 R >> >> /Contents %d 0 R >>"
                             % (sayfalar, gw, gh, im, cz)))
    nesne[katalog - 1] = b"<< /Type /Catalog /Pages %d 0 R >>" % sayfalar
    nesne[sayfalar - 1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % n for n in sayfa_no), len(sayfa_no))
    cikti, yer = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for i, b in enumerate(nesne, 1):
        yer.append(len(cikti))
        cikti += b"%d 0 obj\n" % i + b + b"\nendobj\n"
    x = len(cikti)
    cikti += b"xref\n0 %d\n0000000000 65535 f \n" % (len(nesne) + 1) + b"".join(b"%010d 00000 n \n" % y for y in yer)
    cikti += b"trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(nesne) + 1, katalog, x)
    gecici = yol + ".yaziliyor"
    with open(gecici, "wb") as f:
        f.write(cikti)
    os.replace(gecici, yol)
