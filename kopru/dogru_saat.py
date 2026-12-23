# -*- coding: utf-8 -*-
"""Köprünün saati: laptopun saati yanlışsa internetteki saat kullanılır.

Laptop kapanıp açılınca saati 8 saat geride kalabiliyor (22 ve 24 Aralık 2026'da oldu). Robot saati köprüden öğrenir:
gündüz kendini gece sanıp sesini yarıya indirir, ekranını kısar ve yanlış saat söylerdi."""
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
from urllib.request import Request, urlopen

_KAYNAK = "https://api.openai.com/v1/models"    # anahtar gönderilmez: 401 döner, Date başlığı yeter
_HATA_PAYI_SN = 90                              # bundan küçük farkta laptopun saati olduğu gibi kullanılır
_kok = None                                     # gerçek epoch - time.monotonic(); None: laptopun saati


def esitle(zaman_asimi=4.0) -> float:
    """Laptop saatinin internetten farkı (sn, eksi = geride). Fark küçükse ya da ölçülemezse 0."""
    global _kok
    _kok = None
    try:
        try:
            yanit = urlopen(Request(_KAYNAK, method="HEAD"), timeout=zaman_asimi)
        except HTTPError as hata:
            yanit = hata
        with yanit:
            gercek = parsedate_to_datetime(yanit.headers["Date"]).timestamp()
    except Exception:  # noqa: BLE001
        return 0.0
    fark = time.time() - gercek
    if abs(fark) <= _HATA_PAYI_SN:
        return 0.0
    _kok = gercek - time.monotonic()            # laptopun saati sonradan düzelirse de doğru kalır
    return fark


def epoch() -> float:
    return time.time() if _kok is None else _kok + time.monotonic()


def simdi(dilim=None) -> datetime:
    """datetime.now(dilim) yerine."""
    return datetime.fromtimestamp(epoch(), dilim)
