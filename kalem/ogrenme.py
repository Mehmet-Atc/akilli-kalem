"""Personal learning: stores the letters the user writes and fine-tunes the last layer of the model to that writing.
Without numpy it falls back to a simpler method (looking at the most similar sample)."""
import json
import math
import os
import threading

from .model import SINIF, esit_aralik, numpy, ozellik, sinir

HARF_BASINA = 30
GUC, GENISLIK = 6.0, 1.5


class Ogrenme:
    def __init__(self, dosya=None, model=None, capa=None, arkada=True):
        """capa: file with general samples; keeps known letters from being forgotten during personal learning."""
        self.dosya, self.ornekler, self.kelimeler = dosya, [], {}
        self.model, self.capa, self.arkada = model, None, arkada
        self.ayarli = None                  # last layer tuned to the person (w2, b2)
        self._kilit, self._is = threading.Lock(), None
        self._yeniden = False
        if numpy and model and model.toplu and capa and os.path.exists(capa):
            with numpy.load(capa) as d:
                self.capa = (self._gizli(d["x"].astype("f4")), d["y"].astype(int))
        if dosya and os.path.exists(dosya):
            try:
                with open(dosya, encoding="utf-8") as f:
                    v = json.load(f)
                for h, c in v["harfler"]:
                    self._koy([[tuple(p) for p in k] for k in c], h)
                self.kelimeler = dict(v["kelimeler"])
            except (ValueError, KeyError, TypeError):
                os.replace(dosya, dosya + ".bozuk")       # the damaged record is kept aside and the program starts clean
                self.ornekler, self.kelimeler = [], {}
            self.ayarla()

    # ---- Samples ----
    def _koy(self, c, h):
        if h not in SINIF:
            return
        x0, y0, x1, y1 = sinir(c)
        s = SINIF[h]
        # 1 and l are written in two ways: a plain bar, or with a flag / curl
        s = s[1] if len(s) > 1 and x1 - x0 > .14 * (y1 - y0) else s[0]
        self.ornekler = self.ornekler + [(h, c, ozellik(c), s)]
        ayni = [o for o in self.ornekler if o[0] == h]
        if len(ayni) > HARF_BASINA:
            self.ornekler = [o for o in self.ornekler if o is not ayni[0]]

    def ekle(self, c, h):
        x0, y0, x1, y1 = sinir(c)
        k = 1000 / max(1, x1 - x0, y1 - y0)
        self._koy([[(round((x - x0) * k), round((y - y0) * k)) for x, y in esit_aralik(q, max(2, (y1 - y0) / 40))] for q in c], h)

    def kelime_ogren(self, okunan, dogru):
        self.kelimeler.pop(dogru, None)                   # a reading that proved right is no longer converted
        if len(okunan) >= 3 and okunan != dogru:
            self.kelimeler[okunan] = dogru

    def kaydet(self):
        self.ayarla()
        if not self.dosya:
            return
        os.makedirs(os.path.dirname(self.dosya), exist_ok=True)
        with open(self.dosya + ".yeni", "w", encoding="utf-8") as f:
            json.dump({"harfler": [(o[0], o[1]) for o in self.ornekler], "kelimeler": self.kelimeler}, f, ensure_ascii=False)
        os.replace(self.dosya + ".yeni", self.dosya)      # an interrupted write does not damage the old record

    # ---- Fine-tuning ----
    def _gizli(self, x):
        w1, b1, _, _ = self.model.toplu
        return numpy.maximum(x @ w1 + b1, 0)

    def ayarla(self):
        """Re-tunes the last layer, in the background so that the window does not freeze."""
        if self.capa is None or not self.ornekler:
            return
        if not self.arkada:
            self._ayarla()
            return
        with self._kilit:
            self._yeniden = True
            if self._is is None:
                self._is = threading.Thread(target=self._dongu, daemon=True)
                self._is.start()

    def _dongu(self):
        while True:
            with self._kilit:
                if not self._yeniden:
                    self._is = None
                    return
                self._yeniden = False
            self._ayarla()

    def bekle(self):
        t = self._is
        if t:
            t.join(10)

    def _ayarla(self, tur=70):
        ornek = self.ornekler
        ho = self._gizli(numpy.array([o[2] for o in ornek], "f4"))
        yo = numpy.array([o[3] for o in ornek])
        hc, yc = self.capa
        h, y = numpy.concatenate([ho, hc]), numpy.concatenate([yo, yc])
        # Personal samples weigh more; general samples (the anchor) protect the known letters.
        a = numpy.concatenate([numpy.full(len(yo), 1 / max(len(yo), 60)), numpy.full(len(yc), .35 / len(yc))]).astype("f4")[:, None]
        w0, b0 = self.model.toplu[2:]
        w = [w0.copy(), b0.copy()]
        m, v = [numpy.zeros_like(q) for q in w], [numpy.zeros_like(q) for q in w]
        sira = numpy.arange(len(y))
        for t in range(1, tur + 1):
            z = h @ w[0] + w[1]
            z -= z.max(1, keepdims=True)
            p = numpy.exp(z)
            p /= p.sum(1, keepdims=True)
            p[sira, y] -= 1
            p *= a
            for i, g in enumerate((h.T @ p + .003 * (w[0] - w0), p.sum(0) + .003 * (w[1] - b0))):
                m[i] += .1 * (g - m[i])
                v[i] += .001 * (g * g - v[i])
                w[i] = w[i] - .01 * (m[i] / (1 - .9 ** t)) / (numpy.sqrt(v[i] / (1 - .999 ** t)) + 1e-7)
        # If only a few letters were taught the change is applied gently, so that the others are not harmed.
        k = min(1.0, .25 + 1.5 * len(set(yo.tolist())) / w0.shape[1])
        self.ayarli = [e + (y2 - e) * numpy.float32(k) for e, y2 in zip((w0, b0), w)]

    def uygula(self, oz, p):
        """oz: features, p: scores of the general model. Returns the scores adjusted to the person."""
        if not self.ornekler or not oz:
            return p
        if self.ayarli:
            w, b = self.ayarli
            z = self._gizli(numpy.array(oz, "f4")) @ w + b
            z -= z.max(1, keepdims=True)
            return (z - numpy.log(numpy.exp(z).sum(1, keepdims=True))).tolist()
        return [self._benzer(o, q) for o, q in zip(oz, p)]

    def _benzer(self, oz, p):
        benzer = {}
        oo = math.sumprod(oz, oz)
        for _, _, o, s in self.ornekler:
            b = math.exp((2 * math.sumprod(oz, o) - oo - math.sumprod(o, o)) / GENISLIK ** 2)
            if b > benzer.get(s, 0):
                benzer[s] = b
        payda = math.log(1 + GUC * sum(benzer.values()))
        return [math.log(math.exp(v) + GUC * benzer.get(k, 0) + 1e-12) - payda for k, v in enumerate(p)]

    def kelime_sirala(self, l):
        d = self.kelimeler.get(l[0].metin) if l else None
        return [l[0]._replace(metin=d)] + [a for a in l if a.metin != d] if d else l
