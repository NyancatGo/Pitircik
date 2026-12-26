// Tarayıcıdaki robotun denemesi: gerçek yazılım WebAssembly olarak, sanal saatte.
//   python araclar/web_robot.py && node araclar/test_web_robot.mjs
// Saat sanal olduğundan sonuç her koşuda aynıdır ve saatlik beklemeler saniyeler içinde geçer.
import { createHash } from 'node:crypto';

const { default: kartAc } = await import('../web/cikti/kart.mjs');
let gecen = 0, toplam = 0;
function kontrol(ad, kosul, ayrinti = '') {
  toplam++;
  if (kosul) gecen++;
  console.log(`  [${kosul ? 'PASS' : 'FAIL'}] ${ad}${kosul || ayrinti === '' ? '' : `  (${ayrinti})`}`);
}

async function robot({ tohum = 7, basMs = 0, ses = 85, kopru } = {}) {
  const k = await kartAc(kopru ? { kopru } : {});
  const tercih = { ses, ...(kopru ? { ssid: 'ev', pass: 'x', kopru_ip: '127.0.0.1' } : {}) };
  for (const [a, v] of Object.entries(tercih)) k.ccall('kart_tercih', null, ['string', 'string'], [a, String(v)]);
  k._kart_ac(tohum, basMs);
  const r = {
    k, ornek: 0, enYuksek: 0,
    komut: (s) => JSON.parse(k.ccall('kart_komut', 'string', ['string'], [s])),
    get d() { return r.komut('durum'); },
    ilerle(ms) {
      for (let i = 0; i < ms; i += 20) {
        k._kart_ilerle(Math.min(20, ms - i));
        const n = k._kart_ses_adet(), b = k._kart_ses() >> 1;
        for (let j = 0; j < n; j++) r.enYuksek = Math.max(r.enYuksek, Math.abs(k.HEAP16[b + j]));
        r.ornek += n;
        k._kart_ses_bosalt();
      }
      return r;
    },
    bekle(kosul, ms = 10000) {
      for (let i = 0; i <= ms; i += 20) { if (kosul()) return true; r.ilerle(20); }
      return false;
    },
    bas(pin, ms = 80, bos = 1) { r.komut(`pin ${pin} ${1 - bos}`); r.ilerle(ms); r.komut(`pin ${pin} ${bos}`); return r; },
    sev(kez = 1) { for (let i = 0; i < kez; i++) r.bas(47, 80, 0).ilerle(420); return r; },
    gunluk: () => r.komut('gunluk 0').satirlar.map((s) => s[1]).join('\n'),
    ekran: () => createHash('sha256').update(k.HEAPU8.slice(k._kart_ekran(), k._kart_ekran() + 1024)).digest('hex'),
    kurallar: () => { const m = r.d.kurallar; return Array.from({ length: 12 }, (_, i) => ((m >> (i + 1)) & 1 ? `R${i + 1}` : '')).filter(Boolean).join(' '); },
  };
  return r;
}
const acik = async (a) => { const r = await robot(a); r.bekle(() => r.gunluk().includes('Pitircik hazir')); r.bekle(() => r.d.durum === 'IDLE', 15000); return r; };

{
  const r = await robot();
  kontrol('açılır ve hazır olduğunu yazar', r.bekle(() => r.gunluk().includes('Pitircik hazir')), r.gunluk());
  r.bekle(() => r.d.durum === 'TALKING');
  kontrol('açılış cümlesini duyulur sesle söyler', r.bekle(() => r.d.durum === 'IDLE', 15000) && r.ornek > 16000 && r.enYuksek > 3000, `${r.ornek} örnek, tepe ${r.enYuksek}`);
  r.sev();
  kontrol('sevilince sevinir', r.d.durum === 'HAPPY' && r.bekle(() => r.d.s === 1, 1500), JSON.stringify(r.d));
  r.sev(3).ilerle(1200);
  kontrol('dört kez sevilince R2 çalışır, mutluluk artar', r.kurallar().split(' ').includes('R2') && r.d.m > 65, `${r.kurallar()} m=${r.d.m}`);
  r.ilerle(3000).bas(39).ilerle(700);
  kontrol('2. düğme ruh hâli ekranını açar', r.d.yazi.includes('Kurallar') && r.d.yazi.includes('R2'), r.d.yazi);
  r.ilerle(5000).komut('salla 1100 3 1.3 1 0 0');
  kontrol('sallanınca başı döner', r.bekle(() => r.d.durum === 'DIZZY', 1500), r.d.durum);
  r.ilerle(6000).komut('don 0 0.05 -1 400');
  kontrol('ters çevrilince şaşırır', r.bekle(() => r.d.durum === 'SURPRISED', 3000), r.d.durum);
  r.komut('don 0 0 1 400');
  r.ilerle(5000).bas(40, 1800);
  const t = r.ornek;
  kontrol('köprü yokken hazır cümleyle cevap verir', r.bekle(() => r.d.durum === 'TALKING', 3000) && r.bekle(() => r.d.durum === 'IDLE', 15000) && r.ornek - t > 12000, r.d.durum);
  kontrol('bir dakika ilgilenilmeyince uyur', r.bekle(() => r.d.durum === 'SLEEPY', 70000), r.d.durum);
}
{
  const r = await acik();
  r.komut('seri /bulanik 4 0.2 20');
  r.ilerle(300);
  kontrol('README örneği karttaki motorda da 73,3 verir', (r.gunluk().match(/73\.3/g) || []).length >= 2, r.gunluk().slice(-300));
}
{
  const iz = async (tohum) => { const r = await acik({ tohum }); r.sev(2).ilerle(20000); return r.ekran() + r.gunluk() + r.ornek; };
  const [a, b, c] = [await iz(7), await iz(7), await iz(8)];
  kontrol('aynı tohum aynı sonucu verir, başka tohum başka', a === b && a !== c);
}
{
  const r = await acik({ basMs: 2 ** 32 - 30000 });
  r.ilerle(40000).sev();
  kontrol('49,7. günde saat başa sarınca robot takılmaz', r.d.durum === 'HAPPY', r.d.durum);
}
{
  const bas = Date.now(), r = await acik(), bellek = r.k.HEAPU8.length;
  for (let saat = 0; saat < 6; saat++) { r.k._kart_ilerle(3.59e6); r.k._kart_ses_bosalt(); r.sev(2).ilerle(3000); }
  kontrol('altı saat boyunca yaşar, bellek şişmez', r.d.durum === 'HAPPY' || r.d.durum === 'IDLE', r.d.durum);
  kontrol('altı saatte bellek büyümesi 4 MB altında', r.k.HEAPU8.length - bellek < 4e6, `${(r.k.HEAPU8.length - bellek) / 1e6} MB`);
  console.log(`        (6 sanal saat, ${((Date.now() - bas) / 1000).toFixed(1)} sn sürdü)`);
}

{
  // Sesi 200 saniyede inecek kadar yavaş bir ağ. Robot cevaptan vazgeçince (40 sn sınırı) düğme hemen çalışmalı:
  // 2.5.2'den önce ağ görevi eski sesi sonuna kadar indiriyor, bu sırada Buton 1 dinleme açamıyordu.
  const yanit = (govde, ek = '') => new TextEncoder().encode(`HTTP/1.1 200 OK\r\n${ek}Content-Length: ${govde.length}\r\n\r\n${govde}`);
  const kopru = (istek) => {
    const yol = new TextDecoder().decode(istek.slice(0, 60)).split(' ')[1];
    if (yol.startsWith('/audio/')) return { govde: yanit('\0'.repeat(100000), 'X-Devam: 1\r\n'), ms: 50, hiz: 0.5 };
    if (yol === '/ask_text') return { govde: yanit(JSON.stringify({ id: 'abc', cevap: 'Merhaba', ekran: 'Merhaba', duygu: 'notr', pcm_bytes: -1 })), ms: 200 };
    return { govde: yanit(JSON.stringify({ ok: true, openai: true })), ms: 20 };
  };
  const r = await acik({ kopru });
  r.bekle(() => r.d.kopru === 1, 5000);
  r.komut('seri /sor nasılsın');
  const vazgecti = r.bekle(() => r.d.durum === 'THINKING', 3000) && r.bekle(() => r.d.durum === 'IDLE', 45000);
  r.ilerle(1000).komut('pin 40 0');
  kontrol('yavaş ağda vazgeçilen cevap düğmeyi kilitlemez', vazgecti && r.bekle(() => r.d.durum === 'LISTENING', 1500), `vazgeçti=${vazgecti} ${r.d.durum}`);
}

console.log(`\nSONUC: ${gecen}/${toplam} PASS`);
process.exit(gecen === toplam ? 0 : 1);
