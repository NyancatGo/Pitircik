# -*- coding: utf-8 -*-
"""Wi-Fi penceresinin Windows tarafı: robotun USB portu, laptopun ağı ve çevredeki Wi-Fi'lar.

Ek paket istemez. Yalnız Windows'ta içe aktarılır; karar veren kod wifi_arayuzu.py içindedir."""
import ctypes
import os
import re
import struct
import subprocess
import uuid
import webbrowser
import winreg
from ctypes import wintypes as w

ESPRESSIF = "VID_303A"                          # robotun kendi USB girişi bu kimlikle görünür
PENCERESIZ = 0x08000000                         # CREATE_NO_WINDOW: PowerShell penceresi yanıp sönmesin
_GECERSIZ = ctypes.c_void_p(-1).value

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_iphlp = ctypes.WinDLL("iphlpapi")
try:
    _wlan = ctypes.WinDLL("wlanapi")
except OSError:                                 # Wi-Fi bileşeni olmayan Windows
    _wlan = None


# --------------------------------------------------------------------------
# Seri port
# --------------------------------------------------------------------------
class _DCB(ctypes.Structure):
    _fields_ = [("DCBlength", w.DWORD), ("BaudRate", w.DWORD), ("bayraklar", w.DWORD), ("wReserved", w.WORD),
                ("XonLim", w.WORD), ("XoffLim", w.WORD), ("ByteSize", w.BYTE), ("Parity", w.BYTE), ("StopBits", w.BYTE),
                ("XonChar", ctypes.c_ubyte), ("XoffChar", ctypes.c_ubyte), ("ErrorChar", ctypes.c_ubyte),
                ("EofChar", ctypes.c_ubyte), ("EvtChar", ctypes.c_ubyte), ("wReserved1", w.WORD)]


class _Sureler(ctypes.Structure):
    _fields_ = [(ad, w.DWORD) for ad in ("okuma_ara", "okuma_carpan", "okuma_sabit", "yazma_carpan", "yazma_sabit")]


_k32.CreateFileW.restype = w.HANDLE
_k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
_k32.ReadFile.argtypes = [w.HANDLE, w.LPVOID, w.DWORD, w.LPDWORD, w.LPVOID]
_k32.WriteFile.argtypes = [w.HANDLE, w.LPCVOID, w.DWORD, w.LPDWORD, w.LPVOID]
_k32.CloseHandle.argtypes = [w.HANDLE]
_k32.SetupComm.argtypes = [w.HANDLE, w.DWORD, w.DWORD]
_k32.GetCommState.argtypes = _k32.SetCommState.argtypes = [w.HANDLE, ctypes.POINTER(_DCB)]
_k32.SetCommTimeouts.argtypes = [w.HANDLE, ctypes.POINTER(_Sureler)]


class SeriPort:
    """Robotun seri portu. Port yoksa FileNotFoundError, başka program açtıysa PermissionError, kablo çıkarsa OSError.

    DTR ve RTS kapalı açılır: ikisi açıkken (wifi_bagla.ps1) kart yeniden başlıyordu, kapalıyken (seri_test.ps1) başlamıyor."""

    def __init__(self, ad):
        self._h = _k32.CreateFileW(rf"\\.\{ad}", 0xC0000000, 0, None, 3, 0, None)     # okuma+yazma, paylaşımsız, var olan
        if self._h == _GECERSIZ:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            _k32.SetupComm(self._h, 4096, 4096)
            dcb = _DCB(DCBlength=ctypes.sizeof(_DCB))
            self._denetle(_k32.GetCommState(self._h, ctypes.byref(dcb)))
            dcb.BaudRate, dcb.ByteSize, dcb.Parity, dcb.StopBits = 115200, 8, 0, 0
            dcb.bayraklar = 1                                                       # yalnız fBinary: DTR, RTS ve akış denetimi kapalı
            dcb.XonChar, dcb.XoffChar = 0x11, 0x13                                  # ikisi eşitse Windows ayarı reddeder
            self._denetle(_k32.SetCommState(self._h, ctypes.byref(dcb)))
            # Okuma beklemez, eldekini verir. Yazma en fazla 1,5 sn bekler.
            self._denetle(_k32.SetCommTimeouts(self._h, ctypes.byref(_Sureler(0xFFFFFFFF, 0, 0, 0, 1500))))
        except OSError:
            self.kapat()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.kapat()

    @staticmethod
    def _denetle(sonuc):
        if not sonuc:
            raise ctypes.WinError(ctypes.get_last_error())

    def oku(self) -> bytes:
        tampon, n = ctypes.create_string_buffer(4096), w.DWORD()
        self._denetle(_k32.ReadFile(self._h, tampon, len(tampon), ctypes.byref(n), None))
        return tampon.raw[:n.value]

    def yaz(self, veri: bytes):
        n = w.DWORD()
        self._denetle(_k32.WriteFile(self._h, veri, len(veri), ctypes.byref(n), None))
        if n.value != len(veri):
            raise TimeoutError("seri porta yazılamadı")

    def kapat(self):
        if self._h not in (None, _GECERSIZ):
            _k32.CloseHandle(self._h)
        self._h = None


def _alt_anahtarlar(yol):
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, yol) as k:
            return [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except OSError:
        return []


def robot_portlari():
    """Robotun takılı olduğu seri portlar, çoğunlukla tek: ['COM5']."""
    takili = {}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as k:
            for i in range(winreg.QueryInfoKey(k)[1]):
                aygit, port, _ = winreg.EnumValue(k, i)
                takili[port] = aygit
    except OSError:
        return []                               # açılıştan beri hiç seri aygıt takılmadı
    robot, usb = set(), r"SYSTEM\CurrentControlSet\Enum\USB"
    for aygit in _alt_anahtarlar(usb):
        if not aygit.upper().startswith(ESPRESSIF):
            continue
        for ornek in _alt_anahtarlar(rf"{usb}\{aygit}"):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"{usb}\{aygit}\{ornek}\Device Parameters") as k:
                    robot.add(winreg.QueryValueEx(k, "PortName")[0])
            except OSError:
                pass
    # Kimlik okunamadıysa Windows'un aynı sürücüyü verdiği USB portları aday olur (Bluetooth portları değil).
    bulunan = robot & takili.keys() or {port for port, aygit in takili.items() if "USBSER" in aygit.upper()}
    return sorted(bulunan, key=lambda port: (len(port), port))


# --------------------------------------------------------------------------
# Laptopun ağ kartları
# --------------------------------------------------------------------------
class _Soket(ctypes.Structure):
    _fields_ = [("lpSockaddr", ctypes.c_void_p), ("iSockaddrLength", ctypes.c_int)]


class _Adres(ctypes.Structure):
    pass


_Adres._fields_ = [("Length", w.ULONG), ("Flags", w.DWORD), ("Next", ctypes.POINTER(_Adres)), ("Address", _Soket),
                   ("PrefixOrigin", ctypes.c_int), ("SuffixOrigin", ctypes.c_int), ("DadState", ctypes.c_int),
                   ("ValidLifetime", w.ULONG), ("PreferredLifetime", w.ULONG), ("LeaseLifetime", w.ULONG),
                   ("OnLinkPrefixLength", ctypes.c_ubyte)]


class _Kart(ctypes.Structure):
    pass


_Kart._fields_ = [("Length", w.ULONG), ("IfIndex", w.DWORD), ("Next", ctypes.POINTER(_Kart)), ("AdapterName", ctypes.c_char_p),
                  ("FirstUnicastAddress", ctypes.POINTER(_Adres)), ("FirstAnycastAddress", ctypes.c_void_p),
                  ("FirstMulticastAddress", ctypes.c_void_p), ("FirstDnsServerAddress", ctypes.c_void_p),
                  ("DnsSuffix", w.LPCWSTR), ("Description", w.LPCWSTR), ("FriendlyName", w.LPCWSTR),
                  ("PhysicalAddress", ctypes.c_ubyte * 8), ("PhysicalAddressLength", w.ULONG), ("Flags", w.ULONG),
                  ("Mtu", w.ULONG), ("IfType", w.ULONG), ("OperStatus", ctypes.c_int), ("Ipv6IfIndex", w.DWORD),
                  ("ZoneIndices", w.ULONG * 16), ("FirstPrefix", ctypes.c_void_p), ("TransmitLinkSpeed", ctypes.c_uint64),
                  ("ReceiveLinkSpeed", ctypes.c_uint64), ("FirstWinsServerAddress", ctypes.c_void_p),
                  ("FirstGatewayAddress", ctypes.c_void_p)]


def kartlar():
    """Bağlı ağ kartları: [{'kimlik', 'sira', 'tur', 'ip', 'onek', 'cikis'}].

    tur: wifi, kablo ya da baska (Tailscale, VPN). cikis: bir modeme ya da telefona bağlı, yani ağ geçidi var."""
    boy = w.ULONG(32768)
    for _ in range(4):
        tampon = ctypes.create_string_buffer(boy.value)
        # AF_INET; ağ geçitlerini kat, anycast, multicast ve DNS'i atla
        kod = _iphlp.GetAdaptersAddresses(2, 0x8E, None, tampon, ctypes.byref(boy))
        if kod != 111:                          # ERROR_BUFFER_OVERFLOW: yeni boyla yeniden
            break
    if kod:
        return []
    bulunan, kart = [], ctypes.cast(tampon, ctypes.POINTER(_Kart))
    while kart:
        k = kart.contents
        adres = k.FirstUnicastAddress if k.OperStatus == 1 else None
        while adres:
            a = adres.contents
            ip = ".".join(map(str, ctypes.string_at(a.Address.lpSockaddr, 8)[4:8]))
            if not ip.startswith(("127.", "169.254.")):
                bulunan.append({"kimlik": k.AdapterName.decode("ascii").upper(), "sira": k.IfIndex, "ip": ip,
                                "tur": {71: "wifi", 6: "kablo"}.get(k.IfType, "baska"), "onek": a.OnLinkPrefixLength,
                                "cikis": bool(k.FirstGatewayAddress)})
            adres = a.Next
        kart = k.Next
    return bulunan


# --------------------------------------------------------------------------
# Çevredeki Wi-Fi'lar (Windows WLAN API). Yapı ölçüleri wlanapi.h'den.
# --------------------------------------------------------------------------
def ssid_coz(ham, yer):
    """DOT11_SSID → ad. Gizli ya da okunamayan ağ boş döner."""
    boy = struct.unpack_from("<I", ham, yer)[0]
    try:
        ad = ham[yer + 4:yer + 4 + min(boy, 32)].decode("utf-8")
    except UnicodeDecodeError:
        return ""
    return "" if re.search(r"[\x00-\x1f\x7f]", ad) else ad


def aglari_coz(liste, bss):
    """WLAN_AVAILABLE_NETWORK_LIST ve WLAN_BSS_LIST baytlarından ağlar; aynı ad bir kez.

    bantlar boşsa bilinmiyor demektir."""
    bantlar = {}
    for i in range(struct.unpack_from("<I", bss, 4)[0] if bss else 0):
        yer = 8 + 360 * i
        khz = struct.unpack_from("<I", bss, yer + 92)[0]
        bantlar.setdefault(ssid_coz(bss, yer), set()).add("2,4" if khz < 3_000_000 else "5" if khz < 5_925_000 else "6")
    aglar = {}
    for i in range(struct.unpack_from("<I", liste)[0] if liste else 0):
        yer = 8 + 628 * i
        ad = ssid_coz(liste, yer + 512)
        sinyal, sifreli, kimlik = struct.unpack_from("<III", liste, yer + 604)
        if not ad or (ad in aglar and aglar[ad]["sinyal"] >= sinyal):
            continue
        # 3, 6, 8, 11: WPA, WPA2 ve WPA3'ün kullanıcı adı isteyen kurumsal türleri (eduroam)
        aglar[ad] = {"ad": ad, "sinyal": min(sinyal, 100), "sifreli": bool(sifreli), "kurumsal": kimlik in (3, 6, 8, 11),
                     "bantlar": sorted(bantlar.get(ad, ()))}
    return list(aglar.values())


def _wlan_al(boyut, islev, *arg):
    """WLAN işlevinin ayırdığı belleği bayta kopyalayıp bırakır: (hata kodu, baytlar). boyut(p): kaç bayt."""
    p = ctypes.c_void_p()
    kod = islev(*arg, ctypes.byref(p))
    if kod or not p.value:
        return kod, b""
    try:
        return 0, ctypes.string_at(p.value, boyut(p.value))
    finally:
        _wlan.WlanFreeMemory(p)


def wifi(tara=False):
    """{'hata', 'bagli': {kart kimliği: ağ adı}, 'aglar': [...]}. tara=True yeni tarama başlatır, sonucu ~4 sn sonra gelir.

    hata: None, 'yok' (Wi-Fi kartı ya da hizmeti yok), 'kapali' (Wi-Fi kapalı), 'konum' (Windows konum izni istiyor)."""
    sonuc = {"hata": "yok", "bagli": {}, "aglar": []}
    if _wlan is None:
        return sonuc
    h, surum = w.HANDLE(), w.DWORD()
    if _wlan.WlanOpenHandle(2, None, ctypes.byref(surum), ctypes.byref(h)):
        return sonuc
    try:
        _, kart_listesi = _wlan_al(lambda p: 8 + 532 * ctypes.c_uint32.from_address(p).value, _wlan.WlanEnumInterfaces, h, None)
        kodlar = []
        for i in range(struct.unpack_from("<I", kart_listesi)[0] if kart_listesi else 0):
            ham = kart_listesi[8 + 532 * i:8 + 532 * (i + 1)]
            guid = ctypes.create_string_buffer(ham[:16], 16)
            if struct.unpack_from("<I", ham, 528)[0] == 1:                          # wlan_interface_state_connected
                boy = w.DWORD()
                kod, baglanti = _wlan_al(lambda _p, boy=boy: boy.value, lambda *a: _wlan.WlanQueryInterface(
                    h, guid, 7, None, ctypes.byref(boy), a[-1], None))              # 7: şu anki bağlantı
                kodlar.append(kod)
                sonuc["bagli"]["{%s}" % str(uuid.UUID(bytes_le=ham[:16])).upper()] = ssid_coz(baglanti, 520) if baglanti else ""
            kod, liste = _wlan_al(lambda p: 8 + 628 * ctypes.c_uint32.from_address(p).value,
                                  _wlan.WlanGetAvailableNetworkList, h, guid, 0, None)
            kodlar.append(kod)
            _, bss = _wlan_al(lambda p: ctypes.c_uint32.from_address(p).value,
                              _wlan.WlanGetNetworkBssList, h, guid, None, 3, 0, None)
            sonuc["aglar"] += aglari_coz(liste, bss)
            if tara:                                                                # listeden sonra: sürücü eski listeyi silebilir
                kodlar.append(_wlan.WlanScan(h, guid, None, None, None))
            # Radyo kapalıysa ERROR_NDIS_DOT11_POWER_STATE_INVALID, konum izni yoksa ERROR_ACCESS_DENIED
            sonuc["hata"] = "kapali" if 0x80342002 in {k & 0xFFFFFFFF for k in kodlar} else "konum" if 5 in kodlar else None
    finally:
        _wlan.WlanCloseHandle(h, None)
    return sonuc


# --------------------------------------------------------------------------
# PowerShell'den tek satır (yalnız gerekince)
# --------------------------------------------------------------------------
def _powershell(betik):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                            "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + betik],
                           capture_output=True, timeout=20, creationflags=PENCERESIZ, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.decode("utf-8", "replace").strip()


_PROFIL = ("$p=[Windows.Networking.Connectivity.NetworkInformation,Windows.Networking.Connectivity,ContentType=WindowsRuntime]"
           "::GetInternetConnectionProfile(); ")


def etkin_nokta_adi():
    """Windows Mobil Etkin Nokta açıksa adı, değilse boş. Şifresi okunmaz."""
    return _powershell(
        _PROFIL + "if($p){$m=[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager,"
        "Windows.Networking.NetworkOperators,ContentType=WindowsRuntime]::CreateFromConnectionProfile($p); "
        "if($m.TetheringOperationalState -eq 'On'){$m.GetCurrentAccessPointConfiguration().Ssid}}")


def baglanti_adi(kart_sirasi):
    """Laptopun bağlı olduğu Wi-Fi'ın adı; Windows konum izni vermediğinde de çalışır."""
    return _powershell(
        "$ad=''; try{" + _PROFIL + "if($p.IsWlanConnectionProfile){$ad=$p.WlanConnectionProfileDetails.GetConnectedSsid()}}catch{}; "
        f"if(!$ad){{$ad=(Get-NetConnectionProfile -InterfaceIndex {int(kart_sirasi)}).Name}}; $ad")


# --------------------------------------------------------------------------
# Pencere ve ayar sayfaları
# --------------------------------------------------------------------------
def pencere_ac(adres):
    """Adresi sekmesiz bir uygulama penceresinde açar: Edge ya da Chrome. İkisi de yoksa varsayılan tarayıcıda."""
    for ad in ("msedge.exe", "chrome.exe"):
        for kok in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                yol = winreg.QueryValue(kok, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{ad}").strip('"')
                subprocess.Popen([yol, f"--app={adres}", "--window-size=500,860"])
                return
            except OSError:
                continue
    webbrowser.open(adres)


def ac(hedef):
    """Dosyayı, web adresini ya da Windows ayar sayfasını çift tıklanmış gibi açar."""
    if str(hedef).lower().endswith(".bat"):     # startfile, C:\\Users\\Public\\Desktop yolunu kullanıcının masaüstüne çeviriyor
        subprocess.Popen(["cmd.exe", "/c", str(hedef)], creationflags=subprocess.CREATE_NEW_CONSOLE, cwd=os.path.dirname(hedef))
        return
    os.startfile(hedef)


def uyari(metin):
    ctypes.windll.user32.MessageBoxW(None, metin, "Pıtırcık Wi-Fi", 0x30)
