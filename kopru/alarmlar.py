# -*- coding: utf-8 -*-
"""Saatli alarmlar ve tek yuvalı robot teslimi."""
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import timedelta, timezone
from pathlib import Path

import ayarlar
import dogru_saat


GECIKME_SN = 300
# Sıradaki alarm robota bu kadar önce verilir; robot kendi saatiyle çalar. 12 saat: akşam kurulan sabah alarmı
# laptop gece uyusa ya da kapansa da çalar (firmware sınırı ALARM_ONCEDEN_MAX_SN = 13 saat).
ONCEDEN_KUR_SN = 12 * 3600
MESAJ_EN_UZUN = 80          # robot tamponu 200 bayt; "Saat 08:00. " + 80 Türkçe karakter sığar
_GUN_SN = 86400
_TURKIYE = timezone(timedelta(hours=3))
_SAAT = re.compile(r"([01]?[0-9]|2[0-3])[:.]([0-5][0-9])")


def hedef_saat(saat, yarin, simdi):
    eslesme = _SAAT.fullmatch(str(saat or "").strip())
    if not eslesme:
        raise ValueError("Saat HH:MM biçiminde olmalı (ör. 08:00).")
    if yarin is not None and type(yarin) is not bool:
        raise ValueError("Yarın bilgisi geçersiz.")
    saat, dakika = map(int, eslesme.groups())
    hedef = simdi.replace(hour=saat, minute=dakika, second=0, microsecond=0)
    if yarin or hedef <= simdi:
        hedef += timedelta(days=1)
    if (hedef - simdi).total_seconds() < 30:
        raise ValueError("Alarm en az 30 saniye sonrası için kurulabilir.")
    return hedef


def _yol():
    return Path(ayarlar.KAYIT_KLASORU) / "alarmlar.sqlite3"


@contextmanager
def _veritabani():
    yol = _yol()
    yol.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(yol, timeout=1.0)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""
            CREATE TABLE IF NOT EXISTS alarm (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                saat TEXT NOT NULL, her_gun INTEGER NOT NULL, hedef INTEGER NOT NULL,
                durum TEXT NOT NULL, son_durum TEXT, son_hedef INTEGER, mesaj TEXT
            )
        """)
        if "mesaj" not in {r[1] for r in db.execute("PRAGMA table_info(alarm)")}:
            try:
                db.execute("ALTER TABLE alarm ADD COLUMN mesaj TEXT")  # eski veritabanı
            except sqlite3.OperationalError as ex:
                if "duplicate column" not in str(ex).lower():          # aynı anda başka istek eklediyse sorun yok
                    raise
        db.execute("BEGIN IMMEDIATE")
        yield db


def _olay_id(row):
    return f"{row['id']:08x}{row['hedef']:08x}"


def _gorunum(row):
    return {"id": row["id"], "saat": row["saat"], "her_gun": bool(row["her_gun"]),
            "hedef": row["hedef"], "durum": row["durum"], "son_durum": row["son_durum"],
            "son_hedef": row["son_hedef"], "mesaj": row["mesaj"]}


def _mesaj_temizle(mesaj):
    if mesaj is None:
        return None
    if not isinstance(mesaj, str):
        raise ValueError("Alarm mesajı yazı olmalı.")
    mesaj = " ".join(mesaj.split())[:MESAJ_EN_UZUN].rstrip()
    return mesaj or None


def alarm_metni(saat, mesaj=None):
    """Zil susunca robotun söyleyeceği cümle: 'Saat 08:00. Günaydın, kalkma vakti!'."""
    if not mesaj:
        try:
            sa = int(str(saat).split(":")[0])
        except ValueError:
            sa = -1
        mesaj = "Günaydın, kalkma vakti!" if 4 <= sa < 11 else "Alarm zamanı geldi!"
    return f"Saat {saat}. {mesaj}"


def kur(saat, yarin=None, her_gun=False, simdi=None, mesaj=None):
    if type(her_gun) is not bool:
        raise ValueError("Tekrar bilgisi geçersiz.")
    mesaj = _mesaj_temizle(mesaj)
    simdi = dogru_saat.simdi(_TURKIYE) if simdi is None else simdi.astimezone(_TURKIYE)
    hedef = hedef_saat(saat, yarin, simdi)
    sonuc = int(hedef.timestamp())
    ssdd = hedef.strftime("%H:%M")
    with _veritabani() as db:
        _gecenleri_kapat(db, int(simdi.timestamp()))
        row = db.execute("""
            SELECT * FROM alarm WHERE hedef=? AND her_gun=? AND durum IN ('bekliyor','gonderildi','kuruldu')
        """, (sonuc, her_gun)).fetchone()
        if row and mesaj in (None, row["mesaj"]):
            return _gorunum(row)
        if row:     # aynı saat, yeni mesaj: robot aynı olay kimliğindeki metni yenilemez, eskisini kaldırıp yenisini kur
            db.execute("UPDATE alarm SET durum=? WHERE id=?",
                       ("iptal" if row["durum"] == "bekliyor" else "iptal_bekliyor", row["id"]))
        if db.execute("SELECT COUNT(*) FROM alarm WHERE durum IN ('bekliyor','gonderildi','kuruldu','iptal_bekliyor')").fetchone()[0] >= 32:
            raise ValueError("En fazla 32 açık alarm saklanabilir.")
        kimlik = db.execute(
            "INSERT INTO alarm(saat,her_gun,hedef,durum,mesaj) VALUES (?,?,?,'bekliyor',?)",
            (ssdd, her_gun, sonuc, mesaj)).lastrowid
        db.execute("""
            DELETE FROM alarm WHERE durum IN ('caldi','kacirildi','belirsiz','iptal')
            AND id NOT IN (SELECT id FROM alarm ORDER BY id DESC LIMIT 128)
        """)
        return _gorunum(db.execute("SELECT * FROM alarm WHERE id=?", (kimlik,)).fetchone())


def _bitir(db, row, durum, simdi):
    if row["her_gun"] and row["durum"] != "iptal_bekliyor":
        gun = max(1, (simdi - row["hedef"]) // _GUN_SN + 1)
        db.execute("""
            UPDATE alarm SET hedef=?, durum='bekliyor', son_durum=?, son_hedef=? WHERE id=?
        """, (row["hedef"] + gun * _GUN_SN, durum, row["hedef"], row["id"]))
    else:
        db.execute("UPDATE alarm SET durum=?, son_durum=?, son_hedef=? WHERE id=?",
                   (durum, durum, row["hedef"], row["id"]))


def _gecenleri_kapat(db, simdi, cihaz_bildiriyor=False):
    for row in db.execute("""
        SELECT * FROM alarm WHERE hedef<? AND durum IN ('bekliyor','gonderildi','kuruldu','iptal_bekliyor')
    """, (simdi - GECIKME_SN,)).fetchall():
        son = "kacirildi" if cihaz_bildiriyor or row["durum"] == "bekliyor" else "belirsiz"
        _bitir(db, row, son, simdi)


def liste(simdi=None):
    if not _yol().is_file():
        return []
    if simdi is None:
        simdi = int(dogru_saat.epoch())
    with _veritabani() as db:
        _gecenleri_kapat(db, simdi)
        return [_gorunum(row) for row in db.execute("""
            SELECT * FROM alarm ORDER BY
                CASE WHEN durum IN ('bekliyor','gonderildi','kuruldu','iptal_bekliyor') THEN 0 ELSE 1 END,
                CASE WHEN durum IN ('bekliyor','gonderildi','kuruldu','iptal_bekliyor') THEN hedef ELSE -id END
            LIMIT 64
        """)]


def iptal(kimlik):
    if not _yol().is_file():
        return None
    with _veritabani() as db:
        db.execute("""
            UPDATE alarm SET durum=CASE WHEN durum='bekliyor' THEN 'iptal' ELSE 'iptal_bekliyor' END
            WHERE id=? AND durum IN ('bekliyor','gonderildi','kuruldu')
        """, (kimlik,))
        row = db.execute("SELECT * FROM alarm WHERE id=?", (kimlik,)).fetchone()
        return _gorunum(row) if row else None


def nabiz(simdi, kurulu, basladi, denendi):
    """Cihazın eski kurulumunu uzlaştır ve sıradaki olayı tam bir yuva olarak döndür."""
    if not _yol().is_file():
        return None
    with _veritabani() as db:
        if basladi:
            try:
                kimlik, hedef = int(basladi[:8], 16), int(basladi[8:], 16)
            except ValueError:
                pass
            else:
                db.execute("""UPDATE alarm SET son_durum='caldi'
                    WHERE id=? AND son_hedef=? AND son_durum='belirsiz' AND hedef<>?""",
                           (kimlik, hedef, hedef))
        rows = db.execute("""
            SELECT * FROM alarm WHERE durum IN ('gonderildi','kuruldu','iptal_bekliyor','belirsiz')
        """).fetchall()
        for row in rows:
            olay = _olay_id(row)
            if olay == basladi:
                _bitir(db, row, "caldi", simdi)
            elif row["durum"] == "belirsiz":
                if simdi > row["hedef"] + GECIKME_SN and olay != denendi:
                    _bitir(db, row, "kacirildi", simdi)
                continue
            elif olay == denendi:
                _bitir(db, row, "belirsiz", simdi)
            elif row["durum"] == "iptal_bekliyor" and olay != kurulu:
                _bitir(db, row, "iptal", simdi)
            elif row["durum"] in ("gonderildi", "kuruldu") and olay != kurulu:
                db.execute("UPDATE alarm SET durum='bekliyor' WHERE id=?", (row["id"],))
            elif row["durum"] == "gonderildi" and olay == kurulu:
                db.execute("UPDATE alarm SET durum='kuruldu' WHERE id=?", (row["id"],))
        _gecenleri_kapat(db, simdi, cihaz_bildiriyor=True)
        row = db.execute("""
            SELECT * FROM alarm WHERE durum IN ('bekliyor','gonderildi','kuruldu') AND hedef<=?
            ORDER BY hedef,id LIMIT 1
        """, (simdi + ONCEDEN_KUR_SN,)).fetchone()
        if not row:
            return None
        if row["durum"] == "bekliyor":
            db.execute("UPDATE alarm SET durum='gonderildi' WHERE id=?", (row["id"],))
        return {"olay": _olay_id(row), "sn": max(0, row["hedef"] - simdi), "saat": row["saat"],
                "gecerli_sn": row["hedef"] + GECIKME_SN - simdi,
                "metin": alarm_metni(row["saat"], row["mesaj"])}
