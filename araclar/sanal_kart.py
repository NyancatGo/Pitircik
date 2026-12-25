"""Sanal kart: gerçek pitircik_ana.ino'yu bilgisayarda derler ve sürer.

Firmware kaynağı değişmeden derlenir; RoboEyes, eFLL, ArduinoJson ve Adafruit GFX gerçektir.
Yalnız donanım sahtedir (ekran, ivmeölçer, butonlar, mikrofon, amfi, Wi-Fi, FreeRTOS).
Fiziksel kartın yerine geçmez: zamanlama, bellek, ses ve radyo ancak robotta görülür.

Gerekenler: arduino-cli ile kurulmuş kitaplıklar ve bir C++ derleyicisi. Sırayla aranır:
CXX ortam değişkeni, g++, clang++, zig, "pip install ziglang". Karta hiçbir şey yüklemez.

    python araclar/sanal_kart.py            # derler, açar, ekranı yazar (köprü gerekmez)
"""
import hashlib
import json
import os
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

KOK = Path(__file__).resolve().parents[1]
KAYNAK = Path(__file__).resolve().parent / "sanal_kart"
INO = KOK / "firmware" / "pitircik_ana" / "pitircik_ana.ino"
YONLENDIRME = ("Arduino.h", "Print.h", "WiFi.h", "esp_wifi.h", "HTTPClient.h", "Preferences.h", "ESP_I2S.h",
               "Wire.h", "SPI.h", "esp_random.h", "psa/crypto.h", "pgmspace.h", "avr/pgmspace.h",
               "Adafruit_I2CDevice.h", "Adafruit_SPIDevice.h")
DUGME_1, DUGME_2, DOKUNMA = 40, 39, 47


def _derleyici():
    if os.environ.get("CXX"):
        return [p.strip('"') for p in shlex.split(os.environ["CXX"], posix=os.name != "nt")]
    for ad in ("g++", "clang++"):
        if shutil.which(ad):
            return [ad]
    if shutil.which("zig"):
        return ["zig", "c++"]
    try:
        import ziglang  # noqa: F401
        return [sys.executable, "-m", "ziglang", "c++"]
    except ImportError:
        return None


def _kitaplik_kok():
    if os.environ.get("ARDUINO_KITAPLIK"):
        return Path(os.environ["ARDUINO_KITAPLIK"])
    r = subprocess.run(["arduino-cli", "config", "get", "directories.user"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return Path(r.stdout.strip()) / "libraries"


def hazir_mi():
    """(derleyici, kitaplık klasörü) ya da neden derlenemeyeceğini anlatan RuntimeError."""
    derleyici = _derleyici()
    if not derleyici:
        raise RuntimeError("C++ derleyicisi yok (g++, clang++ ya da ziglang).")
    kok = _kitaplik_kok()
    eksik = [a for a in ("Adafruit_GFX_Library", "FluxGarage_RoboEyes", "eFLL", "ArduinoJson") if not (kok / a).is_dir()]
    if eksik:
        raise RuntimeError(f"Arduino kitaplığı bulunamadı: {', '.join(eksik)} ({kok})")
    return derleyici, kok


def derle(ino=INO, klasor=None):
    """Sanal kartı derler, çalıştırılabilir dosyanın yolunu döner. Değişmeyen parçalar yeniden derlenmez."""
    derleyici, kok = hazir_mi()
    klasor = Path(klasor or os.environ.get("SANAL_KART_KLASOR") or Path(tempfile.gettempdir()) / "pitircik_sanal_kart")
    basliklar = klasor / "basliklar"
    for ad in YONLENDIRME:
        yol = basliklar / ad
        if not yol.is_file():
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_text('#pragma once\n#include "kart.h"\n', encoding="ascii")
    icerik = [str(p) for p in (KAYNAK, basliklar, kok / "Adafruit_GFX_Library" / "src", kok / "FluxGarage_RoboEyes" / "src",
                               kok / "eFLL", kok / "ArduinoJson" / "src")]
    ortak = ["-std=gnu++20", "-O1", "-w", "-DARDUINO=10819", *[f"-I{p}" for p in icerik]]
    ino = Path(ino).resolve()
    firmware = [ino, *sorted(ino.parent.glob("*.h"))]
    basliklar_ozet = [KAYNAK / "kart.h", KAYNAK / "Adafruit_SSD1306.h"]
    isler = [(KAYNAK / "kart.cpp", [], []), (KAYNAK / "yazilim.cpp", [f'-DINO_YOLU="{ino.as_posix()}"'], firmware),
             (kok / "Adafruit_GFX_Library" / "src" / "Adafruit_GFX.cpp", [], []),
             *[(p, [], []) for p in sorted((kok / "eFLL").glob("*.cpp"))]]

    def nesne(is_):
        kaynak, ek, bagli = is_
        ozet = hashlib.sha256(repr([derleyici, ortak, ek]).encode())
        for p in [kaynak, *basliklar_ozet, *bagli]:
            ozet.update(p.read_bytes())
        o = klasor / f"{kaynak.stem}-{ozet.hexdigest()[:16]}.o"
        if not o.is_file():
            gecici = o.with_suffix(f".{os.getpid()}.o")
            r = subprocess.run([*derleyici, *ortak, *ek, "-c", str(kaynak), "-o", str(gecici)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                raise RuntimeError(f"{kaynak.name} derlenemedi:\n{r.stderr[-4000:]}")
            os.replace(gecici, o)
        return o

    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as havuz:
        nesneler = list(havuz.map(nesne, isler))
    ad = hashlib.sha256("".join(o.name for o in nesneler).encode()).hexdigest()[:16]
    hedef = klasor / f"kart-{ad}{'.exe' if os.name == 'nt' else ''}"
    if not hedef.is_file():
        gecici = hedef.with_name(f"gecici-{os.getpid()}-{hedef.name}")
        r = subprocess.run([*derleyici, *map(str, nesneler), "-o", str(gecici),
                            *(["-lws2_32", "-lwinmm"] if os.name == "nt" else ["-lpthread"])],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError(f"Sanal kart bağlanamadı:\n{r.stderr[-4000:]}")
        os.replace(gecici, hedef)
    return hedef


def bos_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _arg(metin):
    """Windows komut satırı Türkçe harfi bozar: ASCII dışını %XX yaz, kart.cpp geri çevirir."""
    return "".join(c if c.isascii() and c != "%" else quote(c, safe="") for c in str(metin))


class SanalKart:
    """Çalışan bir sanal kart. Zamanlar kartın kendi millis() değeridir (ms)."""

    def __init__(self, exe, kopru_port=None, hiz=1.0, tercih=None, tercih_dosyasi=None, gunluk=None, **ek):
        self.exe, self.port = Path(exe), bos_port()
        ayar = {"ssid": "deneme", "pass": "deneme", "kopru_ip": "127.0.0.1", "ses": 85}
        if kopru_port:
            ayar["kopru_port"] = kopru_port
        if tercih_dosyasi and Path(tercih_dosyasi).is_file():
            ayar = {}                        # yeniden açılış: ayarlar kartın kendi belleğinden gelsin
        ayar.update(tercih or {})
        arg = [str(exe), "--kontrol", str(self.port), "--hiz", str(hiz)]
        for k, v in ayar.items():
            arg += ["--tercih", _arg(f"{k}={int(v) if isinstance(v, bool) else v}")]
        if tercih_dosyasi:
            arg += ["--tercih-dosyasi", str(tercih_dosyasi)]
        if gunluk:
            arg += ["--gunluk", str(gunluk)]
        for k, v in ek.items():
            for deger in v if isinstance(v, (list, tuple)) else [v]:
                arg += [f"--{k.replace('_', '-')}", _arg(deger)]
        self.hiz, self._kilit, self._satir = hiz, threading.Lock(), 0
        self.satirlar = []
        self.surec = subprocess.Popen(arg, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        son = time.monotonic() + 15
        while True:
            try:
                self._s = socket.create_connection(("127.0.0.1", self.port), timeout=10)
                break
            except OSError:
                if self.surec.poll() is not None or time.monotonic() > son:
                    self.surec.kill()
                    raise RuntimeError(f"Sanal kart açılmadı: {self.surec.stderr.read()[-500:]!r}")
                time.sleep(0.02)
        self._s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._f = self._s.makefile("rb")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.kapat()

    def kapat(self):
        try:
            self._s.sendall(b"kapat\n")
        except OSError:
            pass
        try:
            self.surec.wait(3)
        except subprocess.TimeoutExpired:
            self.surec.kill()
            self.surec.wait()
        self._f.close()
        self._s.close()
        self.surec.stderr.close()

    def komut(self, metin):
        with self._kilit:
            self._s.sendall(metin.encode("utf-8") + b"\n")
            ham = self._f.readline()
        if not ham:
            raise RuntimeError(f"Sanal kart kapandı (çıkış {self.surec.poll()})")
        return json.loads(ham.decode("utf-8", "replace"))

    # --- gözlem
    @property
    def d(self):
        return self.komut("durum")

    def durum(self):
        return self.d["durum"]

    def gunluk(self):
        """Seri porta yazılan bütün satırlar: [(ms, metin)]."""
        y = self.komut(f"gunluk {self._satir}")
        self._satir = y["son"]
        self.satirlar += [tuple(s) for s in y["satirlar"]]
        return self.satirlar

    def yazdi(self, parca, t0=0):
        return [t for t, s in self.gunluk() if t >= t0 and parca in s]

    def durumlar(self, t0=0):
        """t0'dan beri geçilen durumlar: [(ms, ad)]."""
        return [(t, s.split("Durum -> ")[1]) for t, s in self.gunluk() if t >= t0 and "Durum -> " in s]

    def bekle(self, kosul, sn=10.0, ne=""):
        """Koşul doğru olana dek (sanal sn) bekler ve doğru değeri döner; olmazsa AssertionError."""
        son = time.monotonic() + sn / self.hiz
        while True:
            v = kosul()
            if v:
                return v
            if time.monotonic() > son:
                sonuncular = "\n".join(f"{t:>8} {s}" for t, s in self.gunluk()[-14:])
                raise AssertionError(f"{sn} sn içinde olmadı: {ne}\ndurum={self.d}\n{sonuncular}")
            time.sleep(0.01)

    def bekle_durum(self, *adlar, sn=10.0):
        return self.bekle(lambda: self.durum() in adlar, sn, f"durum {adlar}")

    def hazir(self, sn=30):
        """Açılış bitti: görevler başladı, selam ya da açılış cümlesi söylendi, robot boşta."""
        self.bekle(lambda: self.yazdi("Pitircik hazir"), sn, "açılış")
        self.bekle(lambda: self.durum() not in ("THINKING", "TALKING"), sn, "açılış konuşması")
        return self

    def uyu(self, sn):
        time.sleep(sn / self.hiz)

    def ekran(self):
        """(yazı, 128x64 piksel satırları)."""
        y = self.komut("ekran")
        b = bytes.fromhex(y["bit"])
        return y["yazi"], [[(b[x + (s // 8) * 128] >> (s & 7)) & 1 for x in range(128)] for s in range(64)]

    def ekran_png(self, yol, buyut=4):
        _, p = self.ekran()
        ham = b"".join((b"\0" + b"".join(bytes([255 if v else 12]) * buyut for v in satir)) * 1 for satir in p for _ in range(buyut))

        def parca(ad, veri):
            return struct.pack(">I", len(veri)) + ad + veri + struct.pack(">I", zlib.crc32(ad + veri))
        Path(yol).write_bytes(b"\x89PNG\r\n\x1a\n" + parca(b"IHDR", struct.pack(">IIBBBBB", 128 * buyut, 64 * buyut, 8, 0, 0, 0, 0))
                              + parca(b"IDAT", zlib.compress(ham, 9)) + parca(b"IEND", b""))

    def ses(self, t0=0):
        """t0'dan beri çalınan ses: [(ms, rms, örnek)]."""
        return self.komut(f"ses {t0}")["dilim"]

    # --- etki
    def pin(self, no, deger):
        self.komut(f"pin {no} {deger}")

    def dugme1(self, basili):
        self.pin(DUGME_1, 0 if basili else 1)

    def bas(self, no, sn=0.08):
        self.pin(no, 0)
        self.uyu(sn)
        self.pin(no, 1)

    def dokun(self, sn=0.08):
        self.pin(DOKUNMA, 1)
        self.uyu(sn)
        self.pin(DOKUNMA, 0)

    def seri(self, satir):
        self.komut(f"seri {satir}")

    def don(self, x, y, z, ms=600):
        self.komut(f"don {x} {y} {z} {ms}")

    def salla(self, ms=1100, hz=3.0, g=1.3, eksen=(1, 0, 0)):
        self.komut("salla {} {} {} {} {} {}".format(ms, hz, g, *eksen))

    def konus(self, pcm, gecikme_ms=0):
        """Mikrofona 16 kHz s16le ses verir."""
        with tempfile.NamedTemporaryFile(suffix=".raw", delete=False) as f:
            f.write(pcm)
        try:
            self.komut(f"mik {gecikme_ms} {f.name}")
        finally:
            os.unlink(f.name)


if __name__ == "__main__":
    with SanalKart(derle()) as kart:
        kart.hazir()
        kart.seri("/durum")
        kart.uyu(0.5)
        for t, s in kart.gunluk():
            print(f"{t / 1000:8.2f} {s}")
        for satir in kart.ekran()[1][::2]:
            print("".join("#" if v else "." for v in satir))
