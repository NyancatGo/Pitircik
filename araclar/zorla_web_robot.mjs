// Rastgele kullanım denemesi: gerçek yazılım saatlerce (sanal) dürtülür, köprü bazen doğru bazen bozuk cevap verir.
//   python araclar/web_robot.py && node araclar/zorla_web_robot.mjs                 # 20 tohum, ~1 dk
//   node araclar/zorla_web_robot.mjs --tohum 100-199 --tur 40                        # başka tohumlar, daha uzun
//   node araclar/zorla_web_robot.mjs --tohum 137 --gunluk                            # tek tohumu ayrıntılı göster
// Aynı tohum hep aynı olayları üretir: bulunan hata yeniden yaşanır. Bakılanlar: çökme, donan ekran, basılınca
// dinlemeyen düğme, dokununca sevinmeyen robot, köprüye giden bozuk JSON, ekrana giden ve yazı tipinde olmayan harf.
import { pathToFileURL } from 'node:url';

const arg = (ad, yok) => { const i = process.argv.indexOf(ad); return i < 0 ? yok : process.argv[i + 1]; };
const [ilk, son = ilk] = arg('--tohum', '1-20').split('-').map(Number);
const TUR = Number(arg('--tur', 12)), GUNLUK = process.argv.includes('--gunluk');
const { default: kartAc } = await import(pathToFileURL(arg('--kart', 'web/cikti/kart.mjs')));

function zar(tohum) {                                // mulberry32
  let a = tohum >>> 0;
  const f = () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const z = { ara: (x, y) => x + Math.floor(f() * (y - x + 1)), sans: (p) => f() < p, sec: (d) => d[Math.floor(f() * d.length)], f };
  return z;
}
const PARCA = ['Merhaba', 'şşşğğğ', 'ÇĞİÖŞÜ', 'ıııııııı', '👍🏽', '“tırnak”', '\\n\\t', '"', 'a'.repeat(40), 'ğ'.repeat(33), ' ', '\u0000', 'Saat 08:00.', '%s%n%d', '…'];
const SERI = ['/durum', '/nefes', '/tanit', '/demo', '/unut', '/sayac', '/sayac iptal', '/cevrimdisi', '/cevrimici', '/baglan', '/yardim', '/ses 85', '/ses -5', '/ses 999999999999', '/ses',
  '/uyku 3', '/uyku 60', '/uyku 0', '/bulanik 4 0.2 20', '/bulanik x y z', '/bulanik nan inf -1', '/yuz happy', '/yuz sleepy', '/yuz thinking', '/yuz listening', '/yuz idle', '/yuz', '/mimik happy', '/mimik sad', '/mimik x',
  '/sicaklik 12', '/sicaklik 40', '/sicaklik sensor', '/sicaklik ofset 3', '/mikolc 1', '/mikolc 99', '/mik 14', '/hareket kalibre', '/hareket kapa', '/hareket ac', '/sohbet ac', '/sohbet kapa',
  '/hmm ac', '/hmm kapa', '/yazi ac', '/yazi kapa', '/alkis ac', '/gece ac', '/canli ac', '/canli kapa', '/tx 19', '/proto bgn', '/kopru 1.2.3.4', '/kopru 127.0.0.1', '/kopru', '/robotanahtar sil', '/robotanahtar abc', '/ssid', '/sifre x', '/tx 4', '/proto x', '/sicaklik ofset 99', '/sicaklik x', '/sicaklik', '/mik 3', '/hareket x', '/hmm x', '/yazi x', '/alkis kapa', '/alkis x', '/gece kapa', '/sayac x', '/bilinmeyen', '/', ''];

async function kos(tohum) {
  const z = zar(tohum), izler = [], sorun = [];
  const metin = (en) => { let s = ''; const n = z.ara(0, en); while (s.length < n) s += z.sec(PARCA); return s; };
  const ses = () => { const n = 2 * z.ara(0, z.sans(0.1) ? 200000 : 30000), b = new Uint8Array(n); for (let i = 0; i < n; i += 2) { const v = 9000 * Math.sin(i / 9); b[i] = v & 255; b[i + 1] = (v >> 8) & 255; } return b; };
  const bozuk = () => z.sec([null, true, -1, 2 ** 31, 1e300, '', 'x', [], {}, [[]], [null, 5], metin(700)]);
  const eylem = () => z.sec([
    () => ({ tur: 'zamanlayici', sn: z.ara(-5, 90), metin: metin(300) }), () => ({ tur: 'hatirlatma', sn: z.ara(1, 60), metin: metin(300) }),
    () => ({ tur: 'pomodoro', calisma_sn: z.ara(1, 40), mola_sn: z.ara(0, 20), tur_sayisi: z.ara(-1, 5), metinler: { mola: metin(300), calisma: metin(90), bitti: metin(90) } }),
    () => ({ tur: 'sayac_ekrani', mod: z.sec(['sureli', 'tam_ekran', 'gizle', 'x']), sn: z.ara(-1, 30) }), () => ({ tur: 'zar', sonuclar: Array.from({ length: z.ara(0, 5) }, () => z.ara(-2, 9)), toplam: z.ara(0, 99) }),
    () => ({ tur: 'yazi_tura', sonuc: z.sec(['yazi', 'tura', 'x']) }), () => ({ tur: 'tas_kagit_makas', robot: z.sec(['tas', 'kagit', 'makas']), oyuncu: 'tas', sonuc: z.sec(['kazandin', 'berabere', 'x']) }),
    () => ({ tur: 'melodi', ad: z.sec(['neseli', 'ninni', 'dogum_gunu', 'kucuk_yildiz', 'yok']) }), () => ({ tur: 'iptal', hedef: z.sec(['hepsi', 'zamanlayici', 'hatirlatma', 'pomodoro', 'x']) }),
    () => ({ tur: metin(20) }), bozuk])();
  const cevap = () => ({ ok: true, id: metin(z.sec([0, 8, 16, 60])).replace(/\W/g, 'a') || 'abc123', duyulan: metin(200), cevap: metin(z.sec([20, 200, 900])), ekran: metin(z.sec([10, 60, 400])), duygu: z.sec(['notr', 'mutlu', 'uzgun', 'saskin', 'x']),
    jest: z.sec(['yok', 'goz_kirp', 'kalp', 'yildiz', 'utanma', 'gulme', 'dusunme', 'saskin_zipla', 'uykulu', 'merak', 'x']), devam_dinle: z.sans(0.3), kutlama: z.sans(0.2), sessiz: z.sans(0.1),
    pcm_bytes: z.sec([-1, -1, -1, 0, 3200, 60000, 700000]), eylemler: Array.from({ length: z.sec([0, 0, 1, 2, 7]) }, eylem) });
  const boz = (n) => { if (z.sans(0.12)) n[z.sec(Object.keys(n).filter((a) => a !== 'id'))] = bozuk(); return n; };
  let kopruVar = z.sans(0.8), zorlaDevam = false, teslim = 1, parcaKalan = 0;
  const kopru = (istek) => {
    const ham = Buffer.from(istek), i = ham.indexOf('\r\n\r\n'), bas = ham.subarray(0, i).toString('latin1'), govde = ham.subarray(i + 4), [, yol] = bas.split(' ');
    if (/Content-Type: application\/json/.test(bas)) {
      try { JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(govde)); } catch (e) { sorun.push(`köprüye bozuk JSON gitti (${yol}): ${e.message} ${govde.toString('latin1').slice(0, 200)}`); }
    }
    if (/[^\t\x20-\x7e\r\n]/.test(bas)) sorun.push(`istek başlığında ASCII dışı bayt (${yol})`);
    const hiz = z.sans(0.15) ? z.sec([0.5, 8, 60]) : 0;
    const ms = z.sans(0.03) ? z.ara(3000, 26000) : z.ara(2, z.sans(0.1) ? 2500 : 120);
    if (!kopruVar || z.sans(0.02)) return z.sans(0.5) ? null : { govde: new Uint8Array(0), ms };
    let kod = 200, g, ek = '';
    if (yol === '/ping') g = boz({ ok: true, openai: z.sans(0.9), zaman: 1798300000 + z.ara(0, 86400), utc_fark_sn: z.sec([10800, 0, -3600]), surum: 'x', nabiz_baglami: '' });
    else if (yol.startsWith('/robot/nabiz')) {
      g = { ok: true, uygulama_aktif: z.sans(0.5), eylemler: z.sans(0.05) ? [eylem()] : [], komutlar: z.sans(0.05) ? Array.from({ length: z.ara(1, 6) }, () => z.sec([...SERI, `/soyle ${metin(300)}`, `/sor ${metin(300)}`])) : [] };
      if (z.sans(0.08)) g.teslim = { id: (teslim++).toString(16).padStart(16, '0'), ...(z.sans(0.5) ? { eylem: eylem() } : { komut: z.sec([...SERI, `/soyle ${metin(250)}`]) }) };
      if (z.sans(0.05)) g.alarm = { olay: z.sec(['a1b2c3d4e5f60718', metin(40), '']), sn: z.ara(-3, 40), gecerli_sn: z.ara(-3, 300), saat: z.sec(['08:00', '23:59', '']), metin: metin(300) };
      boz(g);
    } else if (yol.startsWith('/audio/')) {
      const b = ses(), kisa = z.sans(0.06) ? z.ara(0, b.length) : b.length;
      ek = `X-Devam: ${parcaKalan > 0 ? 1 : 0}\r\n`; parcaKalan--;
      if (z.sans(0.04)) return { govde: Buffer.from('HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n'), ms };
      return { govde: Buffer.concat([Buffer.from(`HTTP/1.1 200 OK\r\n${ek}${z.sans(0.03) ? '' : `Content-Length: ${b.length}\r\n`}\r\n`), b.subarray(0, kisa)]), ms, hiz };
    } else { g = boz(cevap()); if (zorlaDevam) Object.assign(g, { devam_dinle: true, sessiz: false }); parcaKalan = z.ara(0, 4); if (z.sans(0.05)) kod = z.sec([400, 401, 403, 429, 500, 503]); }
    let y = Buffer.from(JSON.stringify(g));
    if (z.sans(0.03)) y = y.subarray(0, z.ara(0, y.length));
    if (z.sans(0.02)) y = Buffer.from(metin(500));
    return { govde: Buffer.concat([Buffer.from(`HTTP/1.1 ${kod} X\r\nContent-Type: application/json\r\nContent-Length: ${y.length}\r\n\r\n`), y]), ms, hiz };
  };
  const k = await kartAc({ kopru, print: () => {}, printErr: (s) => izler.push(s) });
  const tercih = (a, b) => k.ccall('kart_tercih', null, ['string', 'string'], [a, String(b)]);
  const komut = (s) => JSON.parse(k.ccall('kart_komut', 'string', ['string'], [s]));
  if (z.sans(0.85)) { tercih('ssid', 'ev'); tercih('pass', 'x'); tercih('kopru_ip', '127.0.0.1'); }
  tercih('ses', z.ara(0, 100)); tercih('sohbet', z.ara(0, 1)); tercih('yazi', z.ara(0, 1)); tercih('hmm', z.ara(0, 1)); tercih('uyku_sn', z.sec([3, 10, 60, 60, 60]));
  k._kart_ac(tohum, z.sans(0.3) ? 2 ** 32 - z.ara(1000, 400000) : 0);
  let sure = 0;
  const ilerle = (ms) => { sure += ms; while (ms > 0) { k._kart_ilerle(Math.min(ms, 250)); ms -= 250; k._kart_ses_bosalt(); } };
  const durum = () => komut('durum');
  const bekle = (kosul, ms) => { for (let t = 0; t <= ms; t += 50) { if (kosul()) return true; ilerle(50); } return false; };
  const olay = {
    dokun() { for (let n = z.sec([1, 1, 2, 4, 9]); n--;) { komut('pin 47 1'); ilerle(z.ara(5, 160)); komut('pin 47 0'); ilerle(z.ara(5, 300)); } },
    d1() { komut('pin 40 0'); ilerle(z.sec([z.ara(5, 100), z.ara(300, 2500), z.ara(6000, 9000)])); if (z.sans(0.95)) komut('pin 40 1'); ilerle(z.ara(0, 800)); },
    d2() { for (let n = z.sec([1, 2, 2, 3]); n--;) { komut('pin 39 0'); ilerle(z.ara(5, 150)); komut('pin 39 1'); ilerle(z.ara(5, 450)); } },
    salla() { komut(`salla ${z.ara(100, 3000)} ${z.ara(1, 8)} ${(z.f() * 3).toFixed(2)} ${z.sec(['1 0 0', '0 1 0', '0 0 1'])}`); ilerle(z.ara(0, 2000)); },
    don() { komut(`don ${z.sec(['0 0 1', '1 0 0', '0 -1 0', '0 0 -1', '0.4 0 0.9', '0 0.3 0.95'])} ${z.ara(1, 2000)}`); ilerle(z.ara(0, 3000)); },
    mik() { const n = z.ara(160, 48000), p = k._malloc(n * 2), g = z.sec([300, 6000, 32000]); for (let i = 0; i < n; i++) k.HEAP16[(p >> 1) + i] = g * Math.sin(i / 9) * (z.sans(0.5) ? 1 : z.f()); k._kart_mik(p, n, z.ara(0, 500)); k._free(p); ilerle(z.ara(0, 1500)); },
    seri() { komut(`seri ${z.sans(0.75) ? z.sec(SERI) : z.sec(['/sor ', '/soyle ', '/ssid ', '/x']) + metin(600).replace(/[\n\r\0]/g, ' ')}`); ilerle(z.ara(0, 500)); },
    kopru() { kopruVar = !kopruVar; ilerle(z.ara(0, 4000)); },
    ag() { komut('ag 0'); ilerle(z.ara(10, 40000)); komut('ag 1'); ilerle(z.ara(0, 3000)); },
    kara() { komut('kara 1'); ilerle(z.ara(10, 12000)); komut('kara 0'); },
    alkis() { for (const g of [z.ara(200, 600), z.ara(700, 1300)]) { const n = 960, p = k._malloc(n * 2); for (let i = 0; i < n; i++) k.HEAP16[(p >> 1) + i] = 26000 * Math.exp(-i / 110) * (z.f() * 2 - 1); k._kart_mik(p, n, g); k._free(p); } ilerle(z.ara(500, 4000)); },
    sohbet() {                                        // cevap soruyla biter, robot butonsuz dinler: konuşulur, susulur ya da vazgeçilir
      komut('seri /sohbet ac'); kopruVar = zorlaDevam = true; komut('seri /sor nasılsın'); const v = bekle(() => durum().oto_dinle, 45000); zorlaDevam = false;
      if (!v) return;
      const ne = z.sec(['konus', 'konus', 'konus', 'sus', 'dokun', 'd2', 'd1']);
      if (ne === 'konus') { const n = 16 * z.ara(400, 6000), p = k._malloc(n * 2); for (let i = 0; i < n; i++) { const t = i / 16000, h = Math.max(0.25, Math.min(1, Math.sin(26.4 * t - 0.6) + 0.55)); let x = 0; for (let j = 1; j < 9; j++) x += Math.sin(911 * j * t + j) / j; k.HEAP16[(p >> 1) + i] = 2600 * x * h; } k._kart_mik(p, n, z.ara(0, 600)); k._free(p); ilerle(z.ara(1000, 9000)); }
      else if (ne !== 'sus') olay[ne]();
      ilerle(z.ara(0, 6000));
    },
    gorevHata() { komut(`gorev_hata ${z.ara(1, 3)}`); },
    sicaklik() { komut(`sicaklik ${z.ara(-30, 90)}`); ilerle(100); },
    saat() { komut(`saat_kaydir ${z.ara(-86400, 86400)}`); ilerle(100); },
    bekle() { ilerle(z.sec([500, 5000, 65000, 400000])); },
  };
  const agirlik = ['dokun', 'dokun', 'dokun', 'd1', 'd1', 'd1', 'd2', 'd2', 'salla', 'don', 'mik', 'seri', 'seri', 'seri', 'kopru', 'ag', 'kara', 'alkis', 'sohbet', 'sohbet', 'gorevHata', 'sicaklik', 'saat', 'bekle', 'bekle'];
  let adim = '';
  try {
    for (let t = 0; t < TUR && !sorun.length; t++) {
      for (let n = z.ara(5, 40); n--;) {
        adim = z.sec(agirlik);
        olay[adim]();
        const y = durum().yazi;
        if (/[^\n\x20-\x7e]/.test(y)) sorun.push(`ekrana yazı tipinde olmayan harf gitti: ${JSON.stringify(y.slice(0, 120))}`);
      }
      adim = 'sakinleşme';
      for (const s of ['pin 40 1', 'pin 39 1', 'pin 47 0', 'don 0 0 1 200', 'ag 1', 'kara 0', 'sicaklik 27', 'saat_kaydir 0', 'seri /cevrimici', 'seri /uyku 60', 'seri /hareket ac']) komut(s);
      kopruVar = false;                               // sakinken yeni iş gelmesin
      if (!bekle(() => ['IDLE', 'HAPPY', 'SLEEPY'].includes(durum().durum), 240000)) sorun.push(`tur ${t}: 4 dakikada boşa dönmedi (${durum().durum})`);
      ilerle(3000);
      const d = durum();
      if (![d.m, d.e].every((v) => v >= 0 && v <= 100)) sorun.push(`tur ${t}: ruh hâli aralık dışı m=${d.m} e=${d.e}`);
      komut('seri /sayac iptal'); komut('seri /yuz idle'); ilerle(1500);
      const kare = durum().kare; ilerle(1000);
      if (durum().kare - kare < 5) ilerle(12000);          // hatırlatma yazısı sabit durur
      { const s = durum(); if (s.kare - kare < 5) sorun.push(`tur ${t}: ekran görevi durdu (${s.kare - kare} kare, ${s.durum}, "${s.yazi.slice(0, 60)}", alarm=${s.alarm} sayac=${s.sayac} mod=${s.sayac_ekrani})`); }
      const mutlu = () => { komut('pin 47 1'); ilerle(80); komut('pin 47 0'); return bekle(() => durum().durum === 'HAPPY', 1500); };
      if (!mutlu() && !(ilerle(30000), mutlu())) sorun.push(`tur ${t}: dokununca sevinmedi (${durum().durum}, "${durum().yazi.slice(0, 40)}")`);
      ilerle(3000);
      const dinle = () => { komut('pin 40 0'); const v = bekle(() => durum().durum === 'LISTENING', 2500); komut('pin 40 1'); return v; };
      if (!dinle() && !(ilerle(30000), dinle())) sorun.push(`tur ${t}: düğmeye basınca dinlemedi (${durum().durum})`);
      kopruVar = z.sans(0.8);
    }
  } catch (e) { sorun.push(`${adim}: ${e.stack?.split('\n').slice(0, 14).join('\n') ?? e}`); }
  const satirlar = (() => { try { return komut('gunluk 0').satirlar; } catch { return []; } })();
  if (izler.length) sorun.push(izler.slice(0, 25).join('\n'));
  return { tohum, sorun, sure, bellek: k.HEAPU8.length / 1e6, satirlar };
}

let kotu = 0, toplam = 0;
for (let t = ilk; t <= son; t++) {
  const s = await kos(t);
  toplam += s.sure;
  if (s.sorun.length) { kotu++; console.log(`\n[FAIL] tohum ${t}\n${s.sorun.slice(0, 4).join('\n')}`); }
  if (s.sorun.length || GUNLUK) for (const [ms, m] of s.satirlar.slice(GUNLUK ? -5000 : -12)) console.log(`${(ms / 1000).toFixed(2).padStart(10)}  ${m.slice(0, 160)}`);
}
console.log(`\nSONUC: ${son - ilk + 1 - kotu}/${son - ilk + 1} PASS  (${(toplam / 3.6e6).toFixed(1)} saat robot ömrü)`);
process.exit(kotu ? 1 : 0);
