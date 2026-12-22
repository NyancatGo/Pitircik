"""Yalnız yerel cihaz kabulü için sabit STT, LLM ve PCM üreten köprü."""
import argparse
import ipaddress
import math
import os
import struct
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "kopru"))

import ayarlar  # noqa: E402
import pitircik_kopru as K  # noqa: E402


def hazirla(klasor):
    klasor = Path(klasor).resolve()
    canli_kayit = (KOK / "kayitlar").resolve()
    if klasor == canli_kayit or canli_kayit in klasor.parents:
        raise ValueError("Kabul köprüsü ayrı bir kayıt klasörü ister.")
    ayarlar.KAYIT_KLASORU = klasor
    ayarlar.SAYAC_DOSYASI = klasor / "gunluk_sayac.json"
    ayarlar.HIZLI_YOL = False
    # Anahtar veya OpenAI istemcisi oluşturulmadan bütün üretim yolları değiştirilir.
    os.environ.pop("OPENAI_API_KEY", None)
    K._client = object()
    K.stt_cagri = lambda *_: ("Kabul denemesi", "sahte")
    K.llm_cagri = lambda *_args, **_kwargs: (
        {"cevap": "Kabul denemesi tamam.", "duygu": "notr", "ekran": "Kabul denemesi"},
        "sahte", [], {})
    pcm = b"".join(struct.pack("<h", int(4000 * math.sin(2 * math.pi * 440 * i / 16000)))
                   for i in range(4000))
    K.tts_cumleleri = lambda *_args, **_kwargs: iter((pcm,))
    K.uygulama_api.anahtar_al()
    return K.app


def _windows_robot_anahtari():
    if sys.platform != "win32" or "PITIRCIK_ROBOT_ANAHTARI" in os.environ:
        return
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as ortam:
            anahtar, _ = winreg.QueryValueEx(ortam, "PITIRCIK_ROBOT_ANAHTARI")
            if isinstance(anahtar, str):
                os.environ["PITIRCIK_ROBOT_ANAHTARI"] = anahtar
    except FileNotFoundError:
        pass


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kayit-klasoru", required=True, type=Path)
    p.add_argument("--robot-agi", default="192.168.137.0/24")
    p.add_argument("--port", default=5000, type=int)
    a = p.parse_args()
    try:
        ag = ipaddress.IPv4Network(a.robot_agi)
        if not ag.is_private or ag.prefixlen < 24:
            raise ValueError("Robot ağı dar ve özel bir IPv4 ağı olmalı.")
        os.environ["PITIRCIK_IZINLI_AGLAR"] = f"127.0.0.0/8,{ag}"
        os.environ["PITIRCIK_UZAK_AGLAR"] = "yok"
        _windows_robot_anahtari()
        app = hazirla(a.kayit_klasoru)
    except ValueError as ex:
        p.error(str(ex))
    if K.kopru_acik_mi(a.port):
        p.error(f"{a.port} portunda zaten bir köprü açık. Onu kapat ya da --port ile başka bir port ver.")
    app.run(host="0.0.0.0", port=a.port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
