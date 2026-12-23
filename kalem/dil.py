"""Language knowledge: which letter sequences are likely? Learned from a small word list."""
import math
import os
from collections import Counter

KLASOR = os.path.dirname(os.path.abspath(__file__))
KUCUK = str.maketrans("Iİ", "ıi")
TR, EN = "tr", "en"
SOZLUK = {TR: "sozluk.txt", EN: "sozluk_en.txt"}
KULLANILMAYAN = {TR: "", EN: "ıİğĞşŞçÇöÖüÜ"}       # letters that do not exist in this language
SEYREK = {TR: "qwxQWX", EN: ""}
SEMBOLLER = "+-×÷=()<>≠≤≥±√π°∞≈%/,."
ALISTIRMA = {TR: "abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ0123456789",
             EN: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}


class Dil:
    def __init__(self, dil=TR, disarida=()):
        self.ad, self.seyrek = dil, SEYREK[dil]
        with open(os.path.join(KLASOR, SOZLUK[dil]), encoding="utf-8") as f:
            self.kelimeler = set(f.read().split()) - {self.kucult(k) for k in disarida}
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

    def kucult(self, m):
        return m.translate(KUCUK).lower() if self.ad == TR else m.lower()

    def puan(self, metin):
        """How typical is the text compared with a random sequence? Positive: likely, negative: unlikely. Only for texts made of letters."""
        m = self.kucult(metin)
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
