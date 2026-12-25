"""Son cihaz oturumunda robot nabız anahtarını yerel seri porttan kurar."""
import argparse
import re
import secrets
import sys
import time
import winreg

import serial

ORTAM_ANAHTARI = "PITIRCIK_ROBOT_ANAHTARI"


def eslestir(port):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as ortam:
        try:
            anahtar = winreg.QueryValueEx(ortam, ORTAM_ANAHTARI)[0]
        except FileNotFoundError:
            anahtar = secrets.token_hex(32)
        if not isinstance(anahtar, str) or not re.fullmatch(r"[0-9a-f]{64}", anahtar):
            print("Windows'taki robot anahtarı geçersiz.")
            return False
        # DTR ve RTS kapalı açılır: açıkken port açmak kartı yeniden başlatır ve komut açılışta kaybolurdu.
        with serial.Serial(None, 115200, timeout=0.4, write_timeout=2) as hat:
            hat.port, hat.dtr, hat.rts = port, False, False
            hat.open()
            son, yaz = time.monotonic() + 40, 0.0       # kart yine de açılıyorsa (~15 sn) beklenir
            while time.monotonic() < son:
                if time.monotonic() >= yaz:
                    hat.write(f"\n/robotanahtar {anahtar}\n".encode("ascii"))
                    yaz = time.monotonic() + 5
                if b"Robot anahtari kaydedildi." in hat.readline():
                    winreg.SetValueEx(ortam, ORTAM_ANAHTARI, 0, winreg.REG_SZ, anahtar)
                    print("Robot ve Windows için nabız anahtarı kaydedildi.")
                    return True
        print("Robottan anahtar onayı gelmedi. Yeni firmware ve seri bağlantıyı kontrol et.")
        return False


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", required=True)
    a = p.parse_args()
    try:
        sys.exit(0 if eslestir(a.port) else 1)
    except (OSError, serial.SerialException) as ex:
        print(f"Yerel eşleştirme tamamlanamadı ({type(ex).__name__}).")
        sys.exit(1)
