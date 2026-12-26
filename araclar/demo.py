"""Robotsuz ve anahtarsız deneme ortamı: gerçek köprü, sahte OpenAI ve sanal robot, tek komutla.

    python araclar/demo.py                  # köprüyü 5000 portunda açar, sanal robotu bağlar
    python araclar/demo.py --kapi 5100      # başka port

Telefon uygulaması gerçek bir robota bağlanır gibi buna bağlanır: ekranda yazan eşleştirme sayfasını aç, QR kodu okut.
Kayıtlar geçici bir klasöre yazılır; `kayitlar/` klasörüne, robota ve OpenAI hesabına dokunulmaz.

Komutlar: sev, salla, yatir, ters, duz, d2, sor <metin>, durum, ekran, /seri-komut, cik
"""
import argparse
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "araclar"), str(KOK / "araclar" / "sanal_kart")]
import sanal_kart as S  # noqa: E402


def uygula(robot, satir):
    """Bir komutu sanal robotta uygular, yazılacak metni döner."""
    ad, _, kalan = satir.strip().partition(" ")
    if ad == "sev":
        robot.dokun()
    elif ad == "salla":
        robot.salla()
    elif ad in ("yatir", "ters", "duz"):
        robot.don(*{"yatir": (1, 0, 0.05), "ters": (0, 0.05, -1), "duz": (0, 0, 1)}[ad])
    elif ad == "d2":
        robot.bas(S.DUGME_2)
    elif ad == "sor" and kalan:
        robot.seri(f"/sor {kalan}")
    elif ad == "durum":
        d = robot.d
        return f"{d['durum']}  mutluluk {d['m']:.0f}  enerji {d['e']:.0f}  köprü {'bağlı' if d['kopru'] else 'yok'}"
    elif ad == "ekran":
        return "\n".join("".join("#" if a or b else " " for a, b in zip(ust, alt))
                         for ust, alt in zip(*[iter(robot.ekran()[1])] * 2))
    elif ad.startswith("/"):
        robot.seri(satir.strip())
    elif ad:
        return "Komutlar: sev, salla, yatir, ters, duz, d2, sor <metin>, durum, ekran, /seri-komut, cik"
    return ""


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kapi", type=int, default=5000)
    a = p.parse_args(argv)
    try:
        exe = S.derle()
    except RuntimeError as e:
        sys.exit(str(e))
    from demo_koprusu import DemoKoprusu, K, ayarlar          # kopru/ klasörünü yola o ekler
    if K.kopru_acik_mi(a.kapi):
        sys.exit(f"{a.kapi} portunda zaten bir köprü açık. Önce onu kapat ya da --kapi ile başka port ver.")
    ayarlar.PORT = a.kapi
    kopru = DemoKoprusu(a.kapi, stt=0.3, llm=0.8, tts=0.3, host=ayarlar.HOST)
    with kopru, S.SanalKart(exe, a.kapi, tercih={"sohbet": False}) as robot:
        robot.hazir()
        print(f"Robot hazır, köprü {a.kapi} portunda. Yapay zekâ sahte: hazır cevaplar verir, ses yerine ton çalar.\n"
              f"Telefonu bağlamak için: http://127.0.0.1:{a.kapi}/uygulama/eslestir\n"
              "Komutlar: sev, salla, yatir, ters, duz, d2, sor <metin>, durum, ekran, /seri-komut, cik")
        while True:
            try:
                satir = input("> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if satir == "cik":
                break
            soylenen, okunan = len(kopru.okunan), len(robot.gunluk())
            yazi = uygula(robot, satir)
            robot.uyu(0.3)
            if satir.startswith("sor "):
                try:
                    robot.bekle(lambda: len(kopru.okunan) > soylenen, 15)
                    robot.bekle(lambda: robot.durum() not in ("THINKING", "TALKING"), 30)
                    yazi = "Pıtırcık: " + " ".join(dict.fromkeys(kopru.okunan[soylenen:]))
                except AssertionError:
                    yazi = "Cevap gelmedi."
            elif satir.startswith("/"):
                yazi = "\n".join(m for _, m in robot.gunluk()[okunan:])
            if yazi:
                print(yazi)


if __name__ == "__main__":
    main()
