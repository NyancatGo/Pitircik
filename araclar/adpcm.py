"""IMA/DVI ADPCM (4 bit) kodlayıcı ve çözücü — robotun ek sesleri için (4 kat daha az flash).

Biçim: tek akış, tahmin=0 ve indeks=0 ile başlar; her bayt iki örnek taşır (önce düşük dörtlü).
Robottaki çözücü: firmware/pitircik_ana/adpcm.h (aynı tablolar, aynı sıra).
"""
import numpy as np

ADIM = [
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66,
    73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449,
    494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272,
    2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442,
    11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767,
]
INDEKS = [-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8]


def _sinirla(x, alt, ust):
    return alt if x < alt else ust if x > ust else x


def kodla(ornekler) -> bytes:
    """int16 örnekler -> ADPCM baytları (tek sayıda örnekte son dörtlü 0)."""
    x = np.asarray(ornekler, dtype=np.int32)
    tahmin, indeks = 0, 0
    dortluler = []
    for s in x.tolist():
        adim = ADIM[indeks]
        fark = s - tahmin
        n = 0
        if fark < 0:
            n = 8
            fark = -fark
        delta = adim >> 3
        if fark >= adim:
            n |= 4
            fark -= adim
            delta += adim
        adim >>= 1
        if fark >= adim:
            n |= 2
            fark -= adim
            delta += adim
        adim >>= 1
        if fark >= adim:
            n |= 1
            delta += adim
        tahmin = tahmin - delta if n & 8 else tahmin + delta
        tahmin = _sinirla(tahmin, -32768, 32767)
        indeks = _sinirla(indeks + INDEKS[n], 0, 88)
        dortluler.append(n)
    if len(dortluler) % 2:
        dortluler.append(0)
    return bytes((dortluler[i] & 0x0F) | ((dortluler[i + 1] & 0x0F) << 4) for i in range(0, len(dortluler), 2))


def coz(veri: bytes, ornek_sayisi: int) -> np.ndarray:
    """ADPCM baytları -> int16 (doğrulama için; robottaki çözücüyle aynı)."""
    tahmin, indeks = 0, 0
    cikis = np.zeros(ornek_sayisi, dtype=np.int16)
    k = 0
    for b in veri:
        for n in (b & 0x0F, b >> 4):
            if k >= ornek_sayisi:
                break
            adim = ADIM[indeks]
            delta = adim >> 3
            if n & 4:
                delta += adim
            if n & 2:
                delta += adim >> 1
            if n & 1:
                delta += adim >> 2
            tahmin = tahmin - delta if n & 8 else tahmin + delta
            tahmin = _sinirla(tahmin, -32768, 32767)
            indeks = _sinirla(indeks + INDEKS[n], 0, 88)
            cikis[k] = tahmin
            k += 1
    return cikis


def snr_db(asil, geri) -> float:
    a = np.asarray(asil, dtype=np.float64)
    g = np.asarray(geri, dtype=np.float64)[: a.size]
    gurultu = np.sum((a - g) ** 2) + 1e-9
    return 10.0 * np.log10(np.sum(a ** 2) / gurultu + 1e-12)
