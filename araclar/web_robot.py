"""Robotun gerçek yazılımını tarayıcı için derler: web/ sayfası + kart.mjs + kart.wasm.

    python araclar/web_robot.py              # web/cikti/ klasörüne derler
    python araclar/web_robot.py --ac         # derler, http://localhost:8410 adresinde açar

Sanal kartla aynı kaynakları kullanır (bkz. sanal_kart.py); yalnız görevler ve saat farklıdır (tarayici.h).
Emscripten ister: https://emscripten.org/docs/getting_started/downloads.html (emcc PATH'te ya da EMSDK ayarlı).
Denemesi: node araclar/test_web_robot.mjs
"""
import argparse
import functools
import http.server
import os
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path

import sanal_kart as S

WEB = S.KOK / "web"
CIKTI = WEB / "cikti"
SAYFA = ("index.html", "stil.css", "sayfa.js")
BAGLAMA = ("-O2", "-sASYNCIFY=1", "-sMODULARIZE=1", "-sEXPORT_ES6=1", "-sENVIRONMENT=web,node", "-sALLOW_MEMORY_GROWTH=1",
           "-sSTACK_SIZE=262144", "-sEXPORTED_FUNCTIONS=_malloc,_free", "-sEXPORTED_RUNTIME_METHODS=ccall,HEAPU8,HEAP16")


def _empp():
    kok = os.environ.get("EMSDK")
    yol = (kok and shutil.which("em++", path=str(Path(kok) / "upstream" / "emscripten"))) or shutil.which("em++")
    if not yol:
        raise RuntimeError("Emscripten bulunamadı: em++ PATH'te değil, EMSDK ayarlı değil.")
    return [yol]


def derle(cikti=CIKTI):
    """Sayfayı ve kartı cikti klasörüne koyar, klasörü döner."""
    S.kitaplik_denetle()
    derleyici, cikti = _empp(), Path(cikti)
    klasor = Path(os.environ.get("SANAL_KART_KLASOR") or Path(tempfile.gettempdir()) / "pitircik_sanal_kart") / "web"
    parcalar = S.nesneler(S.INO, klasor, derleyici, ("-O2",))
    cikti.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([*derleyici, *map(str, parcalar), *BAGLAMA, "-o", str(cikti / "kart.mjs")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"Web kartı bağlanamadı:\n{r.stderr[-4000:]}")
    # GPL: sayfa, derlendiği kaynağın tam hâline bağlantı verir.
    r = subprocess.run(["git", "-C", str(S.KOK), "rev-parse", "HEAD"], capture_output=True, text=True)
    surum = r.stdout.strip() or "main"
    for ad in SAYFA:
        metin = (WEB / ad).read_text(encoding="utf-8")
        (cikti / ad).write_text(metin.replace("tree/main\">@SURUM@", f'tree/{surum}">commit {surum[:7]}'), encoding="utf-8")
    return cikti


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ac", action="store_true", help="derledikten sonra yerel sunucuda aç")
    p.add_argument("--kapi", type=int, default=8410)
    a = p.parse_args()
    try:
        klasor = derle()
    except RuntimeError as e:
        sys.exit(str(e))
    print(f"{klasor}: " + ", ".join(f"{d.name} {d.stat().st_size / 1e6:.2f} MB" for d in sorted(klasor.glob("kart.*"))))
    if a.ac:
        with http.server.ThreadingHTTPServer(("127.0.0.1", a.kapi), functools.partial(
                http.server.SimpleHTTPRequestHandler, directory=str(klasor))) as sunucu:
            webbrowser.open(f"http://localhost:{a.kapi}")
            sunucu.serve_forever()
