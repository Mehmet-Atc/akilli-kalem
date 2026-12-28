"""Is there a newer version? At most once a day the version number is read from GitHub (nothing about the user is sent)."""
import json
import os
import time
import urllib.request

SURUM = "1.1.0"
ADRES = "https://raw.githubusercontent.com/Mehmet-Atc/akilli-kalem/main/SURUM.txt"
SAYFA = "https://github.com/Mehmet-Atc/akilli-kalem/releases/latest"
GUN = 24 * 3600


def sayi(s):
    try:
        return tuple(int(p) for p in s.strip().lstrip("v").split("."))
    except ValueError:
        return (0,)


def denetle(veri, adres=ADRES, simdi=None):
    """Returns the newer version number, or None. Network errors are silent; the answer is kept for a day."""
    simdi = simdi or time.time()
    yol = os.path.join(veri, "guncelleme.json")
    try:
        with open(yol, encoding="utf-8") as f:
            k = json.load(f)
    except (OSError, ValueError):
        k = {}
    if simdi - k.get("zaman", 0) > GUN:
        try:
            istek = urllib.request.Request(adres, headers={"User-Agent": "AkilliKalem/" + SURUM})
            with urllib.request.urlopen(istek, timeout=6) as c:
                son = c.read(64).decode("ascii", "replace").strip()
            if sayi(son) > (0,):
                k = {"zaman": simdi, "son": son}
                os.makedirs(veri, exist_ok=True)
                with open(yol, "w", encoding="utf-8") as f:
                    json.dump(k, f)
        except (OSError, ValueError):
            return None
    son = k.get("son", "")
    return son if sayi(son) > sayi(SURUM) else None
