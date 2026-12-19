"""Türkçe bilgisi: hangi harf dizilişleri Türkçede olasıdır? Küçük bir kelime listesinden öğrenilir."""
import math
import os
from collections import Counter

KUCUK = str.maketrans("Iİ", "ıi")
HARFLER = "abcçdefgğhıijklmnoöprsştuüvyz"


def kucult(m):
    return m.translate(KUCUK).lower()


class Dil:
    def __init__(self, dosya=os.path.join(os.path.dirname(os.path.abspath(__file__)), "sozluk.txt"), disarida=()):
        with open(dosya, encoding="utf-8") as f:
            self.kelimeler = set(f.read().split()) - {kucult(k) for k in disarida}
        self.uc, self.iki, self.tek = Counter(), Counter(), Counter()
        for k in self.kelimeler:
            k = "^^" + k + "$"
            for i in range(2, len(k)):
                self.uc[k[i - 2:i + 1]] += 1
                self.iki[k[i - 1:i + 1]] += 1
                self.tek[k[i]] += 1
        self.uc_top, self.iki_top = Counter(), Counter()
        for k, n in self.uc.items():
            self.uc_top[k[:2]] += n
        for k, n in self.iki.items():
            self.iki_top[k[0]] += n
        self.top = sum(self.tek.values())
        self.bellek = {}

    def puan(self, metin):
        """Rastgele dizilişe göre ne kadar Türkçe? Artı: olası, eksi: olası değil. Yalnızca harflerden oluşan metinler için."""
        m = kucult(metin)
        if m in self.bellek:
            return self.bellek[m]
        k, p = "^^" + m + "$", 0.0
        for i in range(2, len(k)):
            a = (self.tek[k[i]] + .5) / (self.top + 20)
            b = (self.iki[k[i - 1:i + 1]] + 4 * a) / (self.iki_top[k[i - 1]] + 4)
            c = (self.uc[k[i - 2:i + 1]] + 4 * b) / (self.uc_top[k[i - 2:i]] + 4)
            p += max(-2.0, .45 * math.log(c * 30))
        p += 2.5 if m in self.kelimeler else 0
        if len(self.bellek) > 20000:
            self.bellek.clear()
        self.bellek[m] = p
        return p
