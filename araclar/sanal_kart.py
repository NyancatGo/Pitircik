"""Sanal kart: gerçek pitircik_ana.ino'yu (ya da başka bir ESP32 .ino'sunu) bilgisayarda derler ve sürer.

Kaynak değişmeden derlenir; RoboEyes, eFLL, ArduinoJson ve Adafruit GFX gerçektir.
Yalnız donanım sahtedir (ekran, ivmeölçer, butonlar, mikrofon, amfi, Wi-Fi, FreeRTOS).
Fiziksel kartın yerine geçmez: zamanlama, bellek, ses ve radyo ancak robotta görülür.

Gerekenler: arduino-cli ile kurulmuş kitaplıklar ve bir C++ derleyicisi. Sırayla aranır:
CXX ortam değişkeni, g++, clang++, zig, "pip install ziglang". Karta hiçbir şey yüklemez.

    python araclar/sanal_kart.py                     # derler, açar, ekranı yazar (köprü gerekmez)
    python araclar/sanal_kart.py baska/baska.ino     # başka bir program: 3 saniye çalıştırır
"""
import hashlib
import json
import os
import re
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
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

KOK = Path(__file__).resolve().parents[1]
KAYNAK = Path(__file__).resolve().parent / "sanal_kart"
INO = KOK / "firmware" / "pitircik_ana" / "pitircik_ana.ino"
YONLENDIRME = ("Arduino.h", "Print.h", "WiFi.h", "esp_wifi.h", "HTTPClient.h", "Preferences.h", "ESP_I2S.h",
               "Wire.h", "SPI.h", "esp_random.h", "psa/crypto.h", "pgmspace.h", "avr/pgmspace.h",
               "Adafruit_I2CDevice.h", "Adafruit_SPIDevice.h", "freertos/FreeRTOS.h", "freertos/task.h",
               "freertos/queue.h", "freertos/semphr.h")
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


@lru_cache(maxsize=1)
def _kitaplik_kok():
    if os.environ.get("ARDUINO_KITAPLIK"):
        return Path(os.environ["ARDUINO_KITAPLIK"])
    r = subprocess.run(["arduino-cli", "config", "get", "directories.user"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return Path(r.stdout.strip()) / "libraries"


def _dahiller(yol):
    return re.findall(r'^\s*#\s*include\s*[<"]([^>"]+)[>"]', yol.read_text(encoding="utf-8", errors="replace"), re.M)


@lru_cache(maxsize=8)
def _kitapliklar(ino, kok):
    """.ino'nun kullandığı Arduino kitaplıkları: (başlık klasörleri, derlenecek .cpp'ler).

    Arduino gibi başlık adından bulur. Yalnız kullanılan başlıkların yanındaki aynı adlı .cpp derlenir."""
    nerede = {}
    for k in sorted(p for p in kok.iterdir() if p.is_dir()) if kok.is_dir() else ():
        for klasor in (k / "src", k):
            if klasor.is_dir():
                for b in klasor.glob("*.h"):
                    nerede.setdefault(b.name, b)
    klasorler, kaynaklar, gorulen, sira = [], [], set(), [ino, *sorted(ino.parent.glob("*.h"))]
    while sira:
        dosya = sira.pop()
        if dosya in gorulen:
            continue
        gorulen.add(dosya)
        for ad in _dahiller(dosya):
            if ad in YONLENDIRME or (KAYNAK / ad).is_file():
                continue
            yakin = (dosya.parent / ad).resolve()
            bulunan = yakin if yakin.is_file() else nerede.get(ad)
            if bulunan is None or bulunan in gorulen or ino.parent in bulunan.parents:
                continue
            sira.append(bulunan)
            if bulunan == nerede.get(ad) and bulunan.parent not in klasorler:
                klasorler.append(bulunan.parent)
            cpp = bulunan.with_suffix(".cpp")
            if cpp.is_file() and cpp not in kaynaklar:
                kaynaklar.append(cpp)
                sira.append(cpp)
    return sorted(klasorler), sorted(kaynaklar)


def _bildirimler(ino, klasor):
    """Arduino, .ino'daki işlevleri tanımlanmadan çağırtır: bildirimleri ilk işlevin önüne koyan bir kopya döner.

    Yalnız dosya düzeyindeki işlevler alınır. #if içindekiler ve parametresinde varsayılan değer olanlar atlanır:
    onları kullanmadan önce tanımlamak gerekir."""
    metin = ino.read_text(encoding="utf-8")
    # Aynı uzunlukta bir gölge: yorum, metin ve blok içleri boşluk olur, satırlar yerinde kalır.
    bos = lambda m: re.sub(r"[^\n]", " ", m.group())  # noqa: E731
    golge = re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', bos, metin, flags=re.S)
    duz, derinlik, kosul = [], 0, 0
    for satir in golge.split("\n"):
        if re.match(r"\s*#", satir):
            kosul += bool(re.match(r"\s*#\s*if", satir)) - bool(re.match(r"\s*#\s*endif", satir))
            duz.append(" " * len(satir))
            continue
        yeni = ""
        for c in satir:
            derinlik -= c == "}"
            yeni += c if derinlik == 0 and not kosul else " "
            derinlik += c == "{"
        duz.append(yeni)
    tanim = re.compile(r"^(?!(?:else|return|struct|class|enum|union|typedef|template|using|namespace|extern)\b)"
                       r"((?:[\w:<>,*&]+[ \t]+)+[*&]?\w+[ \t]*\((?:[^;{}()=]|\([^;{}()=]*\))*\))\s*(?=\{)", re.M)
    bulunan = list(tanim.finditer("\n".join(duz)))
    if not bulunan:
        return ino
    bas = bulunan[0].start()
    basliklar = "\n".join(f"{metin[m.start(1):m.end(1)]};" for m in bulunan)
    hedef = klasor / f"{ino.stem}-{hashlib.sha256(str(ino).encode()).hexdigest()[:8]}.cpp"
    yeni = (f'#line 1 "{ino.as_posix()}"\n{metin[:bas]}\n{basliklar}\n'
            f'#line {metin.count(chr(10), 0, bas) + 1} "{ino.as_posix()}"\n{metin[bas:]}')
    if not hedef.is_file() or hedef.read_text(encoding="utf-8") != yeni:
        gecici = hedef.with_suffix(f".{os.getpid()}.cpp")
        gecici.write_text(yeni, encoding="utf-8")
        _koy(gecici, hedef)
    return hedef


def _koy(gecici, hedef):
    """Biten dosyayı yerine koyar. Aynı anda derleyen başka bir süreç daha önce koyduysa onunki kalır:
    içerik aynıdır ve Windows kullanılan dosyanın üstüne yazdırmaz."""
    try:
        os.replace(gecici, hedef)
    except PermissionError:
        if not hedef.is_file():
            raise
        gecici.unlink(missing_ok=True)


def hazir_mi(ino=INO):
    """(derleyici, kitaplık klasörü) ya da neden derlenemeyeceğini anlatan RuntimeError."""
    derleyici = _derleyici()
    if not derleyici:
        raise RuntimeError("C++ derleyicisi yok (g++, clang++ ya da ziglang).")
    return derleyici, kitaplik_denetle(ino)


def kitaplik_denetle(ino=INO):
    kok = _kitaplik_kok()
    gerek = ("Adafruit_GFX_Library", "FluxGarage_RoboEyes", "eFLL", "ArduinoJson") if Path(ino).name == INO.name else ()
    eksik = [a for a in gerek if not (kok / a).is_dir()]
    if eksik:
        raise RuntimeError(f"Arduino kitaplığı bulunamadı: {', '.join(eksik)} ({kok})")
    return kok


def nesneler(ino, klasor, derleyici, secenek=()):
    """Sanal kartı, .ino'yu ve kitaplıklarını derler; nesne dosyalarını döner. Değişmeyen parça yeniden derlenmez."""
    ino, klasor, kok = Path(ino).resolve(), Path(klasor), _kitaplik_kok()
    basliklar = klasor / "basliklar"
    for ad in YONLENDIRME:
        yol = basliklar / ad
        if not yol.is_file():
            yol.parent.mkdir(parents=True, exist_ok=True)
            gecici = yol.with_name(f"{yol.name}.{os.getpid()}")
            gecici.write_text('#pragma once\n#include "kart.h"\n', encoding="ascii")
            _koy(gecici, yol)
    klasorler, kaynaklar = _kitapliklar(ino, kok)
    ortak = ["-std=gnu++20", "-O1", "-w", "-DARDUINO=10819", *secenek,
             *[f"-I{p}" for p in (KAYNAK, basliklar, ino.parent, *klasorler)]]
    pitircik = ino.name == INO.name
    durum = KAYNAK / "pitircik_durum.h" if pitircik else ino.parent / "sanal_durum.h"
    program = ino if pitircik else _bildirimler(ino, klasor)
    ek = [f'-DINO_YOLU="{program.as_posix()}"', *([f'-DDURUM_YOLU="{durum.as_posix()}"'] if durum.is_file() else [])]
    bagli = [ino, *sorted(ino.parent.glob("*.h")), *([durum] if durum.is_file() else [])]
    isler = [(KAYNAK / "kart.cpp", [], [KAYNAK / "tarayici.h"]), (KAYNAK / "yazilim.cpp", ek, bagli),
             *[(p, [], []) for p in kaynaklar]]

    def nesne(is_):
        kaynak, ek, bagli = is_
        ozet = hashlib.sha256(repr([derleyici, ortak, ek]).encode())
        for p in [kaynak, KAYNAK / "kart.h", KAYNAK / "Adafruit_SSD1306.h", *bagli]:
            ozet.update(p.read_bytes())
        o = klasor / f"{kaynak.stem}-{ozet.hexdigest()[:16]}.o"
        if not o.is_file():
            gecici = o.with_suffix(f".{os.getpid()}.o")
            r = subprocess.run([*derleyici, *ortak, *ek, "-c", str(kaynak), "-o", str(gecici)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                ad = ino.name if kaynak.name == "yazilim.cpp" else kaynak.name
                raise RuntimeError(f"{ad} derlenemedi:\n{r.stderr[-4000:]}")
            _koy(gecici, o)
        return o

    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as havuz:
        return list(havuz.map(nesne, isler))


def derle(ino=INO, klasor=None):
    """Sanal kartı derler, çalıştırılabilir dosyanın yolunu döner."""
    derleyici, _ = hazir_mi(ino)
    klasor = Path(klasor or os.environ.get("SANAL_KART_KLASOR") or Path(tempfile.gettempdir()) / "pitircik_sanal_kart")
    parcalar = nesneler(ino, klasor, derleyici)
    ad = hashlib.sha256("".join(o.name for o in parcalar).encode()).hexdigest()[:16]
    hedef = klasor / f"kart-{ad}{'.exe' if os.name == 'nt' else ''}"
    if not hedef.is_file():
        gecici = hedef.with_name(f"gecici-{os.getpid()}-{hedef.name}")
        r = subprocess.run([*derleyici, *map(str, parcalar), "-o", str(gecici),
                            *(["-lws2_32", "-lwinmm"] if os.name == "nt" else ["-lpthread"])],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError(f"Sanal kart bağlanamadı:\n{r.stderr[-4000:]}")
        _koy(gecici, hedef)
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

    def cikis(self, no):
        """digitalWrite ya da analogWrite ile yazılan son değer."""
        return self.komut(f"cikis {no}")["deger"]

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
    program = Path(sys.argv[1]) if len(sys.argv) > 1 else INO
    with SanalKart(derle(program)) as kart:
        if program == INO:
            kart.hazir()
            kart.seri("/durum")
            kart.uyu(0.5)
        else:
            kart.uyu(3)
        for t, s in kart.gunluk():
            print(f"{t / 1000:8.2f} {s}")
        if any(map(any, kart.ekran()[1])):
            for satir in kart.ekran()[1][::2]:
                print("".join("#" if v else "." for v in satir))
