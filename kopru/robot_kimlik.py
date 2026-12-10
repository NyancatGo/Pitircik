"""İsteğe bağlı, çift yönlü robot nabız kimliği."""
import hmac
import os
import re
import secrets
import threading


BAGLAM = secrets.token_hex(8)
_SIRALAR = {}
_KILIT = threading.Lock()
_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX16 = re.compile(r"[0-9a-f]{16}")
_SIRA = re.compile(r"[1-9][0-9]{0,9}")


def anahtar():
    metin = os.getenv("PITIRCIK_ROBOT_ANAHTARI", "").strip().lower()
    if not metin:
        return None
    if not _HEX64.fullmatch(metin):
        raise ValueError("Robot anahtarı yapılandırması geçersiz.")
    return bytes.fromhex(metin)


def imzala(anahtar_degeri, yon, oturum, sira, ham):
    onek = f"{yon}|{BAGLAM}|{oturum}|{sira}|".encode("ascii")
    return hmac.digest(anahtar_degeri, onek + ham, "sha256").hex()


def dogrula(anahtar_degeri, oturum, sira, imza, ham):
    if not (_HEX16.fullmatch(oturum) and _SIRA.fullmatch(sira) and _HEX64.fullmatch(imza)):
        return False
    if not hmac.compare_digest(imza, imzala(anahtar_degeri, "N1", oturum, sira, ham)):
        return False
    no = int(sira)
    with _KILIT:
        if no <= _SIRALAR.get(oturum, 0) or (oturum not in _SIRALAR and len(_SIRALAR) >= 256):
            return False
        _SIRALAR[oturum] = no
    return True
