"""Trains the letter model.  Usage: python egitim/egit.py <output.bin> <seconds> [sakla]

"sakla" (hold out): the exam fonts are left out of training, so accuracy can be measured honestly with them.
"""
import multiprocessing as mp
import os
import struct
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ornekler as O
from kalem.model import COP, IZGARA, OZ, UYELER, YON

GIZLI, PARTI = int(os.environ.get("GIZLI", 320)), 1024    # hidden layer size can be changed for experiments


def uygun(h, kaynak, c, u):
    en = max(k[:, 0].max() for k in c) - min(k[:, 0].min() for k in c)
    if u == "Iıl1":      # a 1 with a flag and a curly l are separate classes
        return h != "1" and not (h == "l" and (kaynak == "el" or en > 10)) and en < 45
    if u == "l":
        return en >= 10
    return True


def sinif_listeleri(orn):
    M = 190
    P = np.zeros((len(orn), M, 2), np.float32)
    S = np.full((len(orn), M), -1, np.int8)
    tip = np.zeros(len(orn), bool)
    for i, (_, _, c) in enumerate(orn):
        adim = 3.0
        while True:
            e = [O.esit_aralik(k, adim) for k in c]
            if sum(map(len, e)) <= M:
                break
            adim *= 1.2
        n = 0
        for j, k in enumerate(e):
            P[i, n:n + len(k)] = k
            S[i, n:n + len(k)] = j
            n += len(k)
        tip[i] = len(c) > 3
    el, yt = [], []
    for u in UYELER:
        uy = [i for i, (h, k, c) in enumerate(orn) if h in u and uygun(h, k, c, u)]
        el.append(np.array([i for i in uy if orn[i][1] == "el"], int))
        yt.append(np.array([i for i in uy if orn[i][1] != "el"], int))
        if not uy:
            raise SystemExit("Class without samples: " + u)
    return P, S, tip, el, yt


def boz(P, S, tip, r):
    """Batch distortion. P (B,M,2), S (B,M) stroke number, -1 for empty."""
    B, M = S.shape
    var = S >= 0
    z = (.5 + r.random((B, 1)) * 2.8).astype(np.float32)
    g = lambda *b: r.standard_normal(b, dtype=np.float32)
    x, y = P[..., 0].copy(), P[..., 1].copy()
    son = np.maximum(var.sum(1) - 1, 0)
    orta = (np.where(var, x, 1e9).min(1) + np.where(var, x, -1e9).max(1))[:, None] / 2
    x -= orta
    kay = np.where(tip[:, None], .8, 1.7) * z
    NS = 16
    cs = np.clip(S, 0, NS - 1)
    al = lambda a: np.take_along_axis(a, cs, 1)
    uz = np.zeros((B, NS), np.float32)
    np.add.at(uz, (np.arange(B)[:, None].repeat(M, 1)[var], cs[var]), 3.0)
    az = np.minimum(1, .4 + uz / 60) * kay
    # Very short strokes such as dots get a random direction.
    kisa = al(uz) < 10
    u = np.arange(M, dtype=np.float32)[None] * 3
    f = .02 + r.random((B, 1)) * .05
    dalga = 2.1 * z * r.random((B, 1))
    f4 = np.where(tip[:, None], 0, al((r.random((B, NS)) * 6).astype(np.float32)))
    # Proportions that differ between people: the middle of the letter shifts up/down and left/right.
    ust, alt = np.where(var, y, 1e9).min(1)[:, None], np.where(var, y, -1e9).max(1)[:, None]
    en = np.maximum(np.where(var, np.abs(x), 0).max(1), 4)[:, None]
    yn, xn = (y - ust) / np.maximum(alt - ust, 4), x / en
    bel = lambda t: np.sin(np.pi * np.clip(t, 0, 1)).astype(np.float32)
    y, x = (y + g(B, 1) * .07 * np.minimum(z, 2) * (alt - ust) * bel(yn),
            x + g(B, 1) * .09 * np.minimum(z, 2) * en * bel((xn + 1) / 2) + g(B, 1) * .06 * np.minimum(z, 2) * en * bel(yn))
    x2 = x * (1 + g(B, 1) * .0024 * z * (y - 50))
    y2 = y + g(B, 1) * .0012 * z * x * x
    x = x2 + al(g(B, NS) * az) + dalga * np.sin(u * f * 2 + r.random((B, 1)) * 6 + f4) + g(B, M) * np.where(kisa, 1.6, .4 * z)
    y = y2 + al(g(B, NS) * az) + dalga * np.sin(u * f * 2.3 + r.random((B, 1)) * 6 + f4) + g(B, M) * np.where(kisa, 1.6, .4 * z)
    x = x * np.maximum(.45, 1 + g(B, 1) * .11 * z) + (100 - y) * g(B, 1) * .07 * z
    y = 100 + (y - 100) * np.maximum(.5, 1 + g(B, 1) * .05 * z)
    d = g(B, 1) * .04 * z
    x, y = x * np.cos(d) - y * np.sin(d), x * np.sin(d) + y * np.cos(d)
    # The smoothing that the engine applies
    ic = np.zeros((B, M), bool)
    ic[:, 1:-1] = var[:, 1:-1] & (S[:, :-2] == S[:, 1:-1]) & (S[:, 2:] == S[:, 1:-1])
    for _ in range(2):
        for a in (x, y):
            o = a.copy()
            o[:, 1:-1] = (a[:, :-2] + 2 * a[:, 1:-1] + a[:, 2:]) / 4
            a[ic] = o[ic]
    return np.stack([x, y], -1).astype(np.float32)


def ozellik(P, S):
    """Same calculation as kalem.model.ozellik, for a whole batch."""
    B, M = S.shape
    var = S >= 0
    x, y = P[..., 0], P[..., 1]
    x0, x1 = np.where(var, x, 1e9).min(1), np.where(var, x, -1e9).max(1)
    y0, y1 = np.where(var, y, 1e9).min(1), np.where(var, y, -1e9).max(1)
    w, h = x1 - x0, y1 - y0
    b = np.maximum(np.maximum(w, h), 1e-3)
    sx = np.where(w > .02 * b, np.sqrt(w / b) / np.maximum(w, 1e-6), 1 / b)[:, None]
    sy = np.where(h > .02 * b, np.sqrt(h / b) / np.maximum(h, 1e-6), 1 / b)[:, None]
    nx, ny = (x - ((x0 + x1) / 2)[:, None]) * sx + .5, (y - ((y0 + y1) / 2)[:, None]) * sy + .5
    bag = var[:, 1:] & (S[:, 1:] == S[:, :-1])
    bi, si = np.nonzero(bag)
    ax, ay = nx[bi, si], ny[bi, si]
    dx, dy = nx[bi, si + 1] - ax, ny[bi, si + 1] - ay
    u = np.hypot(dx, dy)
    aci = np.mod(np.arctan2(dy, dx), np.pi) / np.pi * YON
    gx = np.clip((ax + dx / 2) * (IZGARA - 1), 0, IZGARA - 1.001)
    gy = np.clip((ay + dy / 2) * (IZGARA - 1), 0, IZGARA - 1.001)
    ix, iy, iz = gx.astype(int), gy.astype(int), aci.astype(int)
    tx, ty, tz = gx - ix, gy - iy, aci - iz
    top = np.zeros(B * (OZ - 2))
    for a in (0, 1):
        for c in (0, 1):
            for d in (0, 1):
                no = bi * (OZ - 2) + ((iy + a) * IZGARA + ix + c) * YON + (iz + d) % YON
                top += np.bincount(no, u * (ty if a else 1 - ty) * (tx if c else 1 - tx) * (tz if d else 1 - tz), B * (OZ - 2))
    f = np.sqrt(top.reshape(B, -1))
    f *= 4 / np.sqrt(np.maximum((f * f).sum(1, keepdims=True), 1e-9))
    return np.concatenate([f, (w / b)[:, None], (h / b)[:, None]], 1).astype(np.float32)


# How often each class is practised: math symbols are rarer in use than letters and digits, and having many of them
# must not take training time away from the letters. "Not a letter" gets the same share as before (8 of COP + 8).
AGIRLIK = np.array([1.0 if any(h.isalnum() for h in u) else .5 for u in UYELER] + [0.0])
AGIRLIK[-1] = AGIRLIK.sum() * 8 / COP
AGIRLIK /= AGIRLIK.sum()


def uretici(orn, tohum, kuyruk):
    r = np.random.default_rng(tohum)
    P, S, tip, el, yt = sinif_listeleri(orn)
    while True:
        y = r.choice(COP + 1, PARTI, p=AGIRLIK)
        no = np.empty(PARTI, int)
        for i, s in enumerate(y):
            if s == COP:
                no[i] = r.integers(len(orn))
            else:
                l = el[s] if len(yt[s]) == 0 or (len(el[s]) and r.random() < .5) else yt[s]
                no[i] = l[r.integers(len(l))]
        A, SA = boz(P[no], S[no], tip[no], r), S[no].copy()
        # "Not a letter": two neighbouring letters together, or a letter + part of its neighbour
        j = np.nonzero(y == COP)[0]
        n2 = r.integers(0, len(orn), len(j))
        B, SB = boz(P[n2], S[n2], tip[n2], r), S[n2].copy()
        sag = np.where(SA[j] >= 0, A[j, :, 0], -1e9).max(1)
        sol = np.where(SB >= 0, B[..., 0], 1e9).min(1)
        B[..., 0] += (sag - sol + 5 + r.random(len(j)) * 22)[:, None]
        tur = r.integers(0, 3, len(j))
        for k in range(len(j)):
            if tur[k] == 1 and SB[k].max() > 0:
                SB[k][SB[k] > 0] = -1
            elif tur[k] == 2 and SA[j[k]].max() > 0:
                SA[j[k]][SA[j[k]] == 0] = -1
        fx = ozellik(A, SA)
        fx[j] = ozellik(np.concatenate([A[j], B], 1), np.concatenate([SA[j], np.where(SB >= 0, SB + 20, -1)], 1))
        kuyruk.put((fx, y.astype(np.int16)))


def main():
    cikti, sure, sakla = sys.argv[1], float(sys.argv[2]), len(sys.argv) > 3
    orn = O.elle()
    for t in O.TIPLER + ([] if sakla else O.SINAV):
        l = O.yazi_tipi(t)
        print(f"{t}:{len(l)}", end=" ")
        orn += l
    C, r = len(UYELER) + 1, np.random.default_rng(1)
    print(f"\n{len(orn)} samples, {C} classes", flush=True)
    kuyruk = mp.Queue(40)
    isci = [mp.Process(target=uretici, args=(orn, 100 + i, kuyruk), daemon=True) for i in range(max(2, mp.cpu_count() - 6))]
    for p in isci:
        p.start()
    W = [r.normal(0, .15, (OZ, GIZLI)).astype("f4"), np.zeros(GIZLI, "f4"), r.normal(0, .05, (GIZLI, C)).astype("f4"), np.zeros(C, "f4")]
    m1, m2 = [np.zeros_like(w) for w in W], [np.zeros_like(w) for w in W]
    kuyruk.get()
    t0, adim, kayip, dogru, say, rapor = time.time(), 0, 0., 0, 0, sure / 8
    while (gecen := time.time() - t0) < sure:
        x, y = kuyruk.get()
        adim += 1
        hiz = .002 * (.01 + .495 * (1 + np.cos(np.pi * gecen / sure)))
        h = np.maximum(x @ W[0] + W[1], 0) * ((r.random((len(x), GIZLI), dtype="f4") > .15) / np.float32(.85))
        z = h @ W[2] + W[3]
        z -= z.max(1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(1, keepdims=True)
        s = np.arange(len(x))
        kayip -= np.log(np.maximum(p[s, y], 1e-9)).sum()
        dogru += (p.argmax(1) == y).sum()
        say += len(x)
        e = p - .04 / C
        e[s, y] -= .96
        e = (e / len(x)).astype("f4")
        dh = (e @ W[2].T) * (h > 0) / np.float32(.85)
        for i, g in enumerate([x.T @ dh, dh.sum(0), h.T @ e, e.sum(0)]):
            m1[i] += .1 * (g - m1[i])
            m2[i] += .001 * (g * g - m2[i])
            d = m1[i] / (1 - .9 ** adim) / (np.sqrt(m2[i] / (1 - .999 ** adim)) + 1e-7)
            W[i] -= (hiz * (d + (.004 * W[i] if i % 2 == 0 else 0))).astype("f4")
        if gecen > rapor:
            print(f"{gecen:.0f} s, step {adim}, loss {kayip / say:.3f}, training accuracy %{100 * dogru / say:.1f}", flush=True)
            kayip, dogru, say, rapor = 0., 0, 0, rapor + sure / 8
    os.makedirs(os.path.dirname(os.path.abspath(cikti)), exist_ok=True)
    with open(cikti, "wb") as f:
        f.write(struct.pack("<3i", OZ, GIZLI, C))
        for w in (W[0].T, W[1], W[2].T, W[3]):      # each row holds the weights of one neuron
            f.write(np.ascontiguousarray(w, "<f4").tobytes())
    # Anchor: a few samples of every class, so that personal learning does not forget the general knowledge.
    var = np.zeros(C, int)
    secim = []
    while (var < 14).any() and len(secim) < 40 * PARTI:
        x, y = kuyruk.get()
        for i in range(len(x)):
            if var[y[i]] < 14:
                var[y[i]] += 1
                secim.append((x[i], y[i]))
    np.savez_compressed(cikti.replace(".bin", "-capa.npz"), x=np.array([a for a, _ in secim], "f2"), y=np.array([b for _, b in secim], "i2"))
    for p in isci:
        p.terminate()
    print("Model written:", cikti)


if __name__ == "__main__":
    main()
