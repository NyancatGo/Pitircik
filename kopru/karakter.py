"""Tek robot için isteğe bağlı yerel profil ve ikinci çıkarım katmanı."""
import json
import os
import secrets
import tempfile
import threading
from pathlib import Path

import ayarlar

_kilit = threading.RLock()
_son = None
_son_yuz = None
_baslangic = None
_onceki = None
_son_ifade = None


class ProfilDegisti(Exception):
    """Başka bir kayıt işlemi formun dayandığı sürümü değiştirdi."""


def _yol():
    return Path(ayarlar.KAYIT_KLASORU) / "karakter.json"


def oku():
    with _kilit:
        try:
            veri = json.loads(_yol().read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        if (not isinstance(veri, dict) or any(type(veri.get(k)) is not bool for k in ("otonom", "uyku"))
                or any(type(veri.get(k)) is not int or not 0 <= veri[k] <= 100 for k in ("sevgi", "guven", "sosyal"))
                or any(not isinstance(veri.get(k), str) for k in ("ad", "favori"))):
            raise ValueError("Profil okunamadı")
        if "revizyon" not in veri:
            # Eski dosyaya bir kez kimlik ver. Sensör puanları form sürümünü değiştirmez.
            veri["revizyon"] = secrets.token_hex(16)
            _yaz(veri)
        if not isinstance(veri["revizyon"], str) or not veri["revizyon"]:
            raise ValueError("Profil sürümü geçersiz")
        return veri


def _yaz(veri):
    yol = _yol()
    yol.parent.mkdir(parents=True, exist_ok=True)
    f = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=yol.parent, delete=False)
    try:
        with f:                             # Windows açık dosyayı ne taşır ne siler: önce kapansın
            json.dump(veri, f, ensure_ascii=False)
        os.replace(f.name, yol)
    finally:
        Path(f.name).unlink(missing_ok=True)


def ayarla(veri, *, surumu_denetle=False, silme_revizyonu=None):
    global _onceki, _son_yuz, _son
    with _kilit:
        if veri is None:
            if silme_revizyonu is not None and silme_revizyonu != (oku() or {}).get("revizyon"):
                raise ProfilDegisti
            _yol().unlink(missing_ok=True)
            _onceki = _son_yuz = _son = None
            return None
        if any(type(veri.get(k)) is not bool for k in ("otonom", "uyku")):
            raise ValueError("Ayar eksik")
        mevcut = oku()
        if surumu_denetle and veri.get("revizyon") != (mevcut or {}).get("revizyon"):
            raise ProfilDegisti
        profil = mevcut or dict(sevgi=20, guven=50, sosyal=10)
        for k, limit in (("ad", 24), ("favori", 60)):
            if not isinstance(veri.get(k), str) or len(veri[k]) > limit:
                raise ValueError("Profil bilgisi geçersiz")
            profil[k] = " ".join(veri[k].split())
        profil.update(revizyon=secrets.token_hex(16), otonom=veri["otonom"], uyku=veri["uyku"])
        _yaz(profil)
        _onceki = _son_yuz = _son = None
        return profil


def sohbet_oldu():
    """Soru cevaplandı. Robot konuşurken nabız atamaz, bu yüzden sohbeti köprü bildirir."""
    global _son_ifade
    with _kilit:
        p = oku()
        if p:
            _son_ifade = None
            p["sosyal"] = min(100, p["sosyal"] + 2)
            _yaz(p)


def hatirla(metin):
    """Sadece kayıtlı alanlardan yanıtla. Profilin tamamını modele yollama."""
    if metin not in ("benim adim ne", "adim ne", "neyi severim", "beni taniyor musun",
                     "beni hatirliyor musun", "aramiz nasil", "bana guveniyor musun"):
        return None
    try:
        p = oku()
    except (OSError, ValueError):
        return None
    if not p:
        return None
    ad = p["ad"]
    hitap = f", {ad}" if ad else ""
    if metin == "neyi severim":
        return f'{p["favori"]} sevdiğini hatırlıyorum.' if p["favori"] else None
    if metin == "aramiz nasil":
        if p["guven"] < 35:
            return f"Biraz daha nazik oynayalım{hitap}."
        if p["sevgi"] >= 60:
            return f"Birlikte vakit geçirmek çok hoşuma gidiyor{hitap}!"
        if p["sosyal"] >= 40:
            return f"Sohbet etmeyi seviyoruz{hitap}. Bugün ne konuşalım?"
        return f"Seni tanımaya devam ediyorum{hitap}. Birlikte oyun oynayalım mı?"
    if metin == "bana guveniyor musun":
        return ("Yanında rahatım" if p["guven"] >= 60 else "Beni yavaşça seversen rahatlarım") + hitap + "."
    return f"Seni hatırlıyorum{hitap}!" if ad else None


def cikar(d, p):
    """Min/max üyelikler. M ve E, kartın değiştirilmemiş birinci katmanından gelir."""
    m, e = d["m"], d["e"]
    ilgi = min(100, d["s"] * 15)
    uzun = min(100, d["i"] * 100 / 60)
    sert = min(100, max(0, (d["h"] - .5) * 125))
    stres = max(sert, min(100 - m, 100 - p["guven"]))
    merak = min(e, 100 - stres, max(uzun, ilgi))
    yakinlik = max(min(p["sevgi"], p["guven"]), min(m, ilgi))
    istek = min(e, 100 - stres, max(yakinlik, p["sosyal"]))
    uyku = min(uzun, max(100 - e, 90 if d.get("gece_kisik") else 0))
    if stres >= 65:
        ifade, yuz = "Tedirgin", "sad"
    elif uyku >= 65:
        ifade, yuz = "Uykulu", "sleepy"
    elif istek >= 65:
        ifade, yuz = "Sevecen", "happy"
    elif merak >= 55:
        ifade, yuz = "Meraklı", "surprised"
    else:
        ifade, yuz = "Sakin", None
    return dict(stres=round(stres), merak=round(merak), bag=round(yakinlik),
                istek=round(istek), uyku=round(uyku), ifade=ifade, yuz=yuz)


def nabiz(d, oturum, an, bos):
    global _onceki, _baslangic, _son_yuz, _son, _son_ifade
    with _kilit:
        p = oku()
        if not p or any(d.get(k) is None for k in ("s", "h", "i")):
            return None
        if _baslangic != oturum or _son is None or not 0 <= an - _son < 15:
            _onceki = None
            _son_yuz = an
            _son_ifade = None
        _baslangic, _son = oturum, an
        eski, _onceki = _onceki, d
        if eski:
            sev = d["s"] > eski["s"] and d["h"] < .5
            sert = eski["h"] < 1.1 <= d["h"]
            if sev or sert:
                _son_ifade = None
                once = (p["sevgi"], p["guven"])
                p["sevgi"] = min(100, p["sevgi"] + 2 * sev)
                p["guven"] = max(0, min(100, p["guven"] + sev - 3 * sert))
                if once != (p["sevgi"], p["guven"]):
                    _yaz(p)
        sonuc = cikar(d, p)
        d["karakter"] = dict(sonuc, sevgi=p["sevgi"], guven=p["guven"], sosyal=p["sosyal"])
        yuz = sonuc["yuz"]
        if (not bos or not oturum or not eski or not yuz or d["durum"] != "IDLE"
                or eski["durum"] != "IDLE" or d.get("sayaclar") or d.get("cevrimdisi")
                or d.get("canli") is False or d.get("sayaclar_ham") or _son_ifade == yuz
                or an - _son_yuz < 90):
            return None
        if yuz == "sleepy":
            if not p["uyku"] or d["i"] < 40:
                return None
        elif not p["otonom"] or d.get("gece_kisik") or d["i"] >= 45:
            return None
        _son_yuz, _son_ifade = an, yuz
        if d.get("mimik"):
            return "/mimik " + yuz
        return "/yuz " + yuz
