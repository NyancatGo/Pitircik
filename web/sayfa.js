// Pıtırcık tarayıcıda: robotun gerçek yazılımı (kart.mjs + kart.wasm) ile sayfa arasındaki bağ.
// Yazılım zamanı, ekranı, sesi ve pinleri buradan alır; ruh hâli hesabı burada YAPILMAZ, yalnız gösterilir.
const $ = (s) => document.querySelector(s);
const DOKUNMA = 47, DUGME = { d1: 40, d2: 39 };

// ---------------------------------------------------------------- metinler
const METIN = {
  en: {
    digerDil: 'Türkçe',
    baslik: 'Pet it, shake it, ignore it',
    alt: 'This is Pıtırcık, a desk robot from Türkiye. Its real ESP32-S3 firmware is running in this tab, so it reacts here the way it does on a desk.',
    yukleniyor: 'Loading…', uyandir: 'Wake it up', hata: 'This browser could not start the robot.',
    ekran: 'Robot’s face. Press to pet it, drag to shake it.',
    d1: 'Hold and talk', d2: 'Show the mood',
    salla: 'Shake', yatir: 'Lay on its side', ters: 'Turn upside down', alkis: 'Clap twice', bekle: 'Ignore for a minute',
    sesAcik: 'Sound', telefon: 'Shake my phone',
    neden: 'Why it feels that way', girdi: 'What it senses', sonuc: 'What it feels',
    sevilme: 'Affection', sallanma: 'Shaking', ilgisizlik: 'Neglect', mutluluk: 'Happiness', enerji: 'Energy',
    kurallar: 'The 12 fuzzy rules. Lit ones are firing now.',
    dene: 'Things to try', seri: 'Serial monitor', gonder: 'Send',
    nasil: 'What is running here',
    nasil1: 'The same file we flash to the board, compiled to WebAssembly without a single change. A thin layer stands in for the screen, the motion sensor, the buttons, the microphone and the speaker. Nothing leaves your browser.',
    nasil2: 'On a desk the robot also answers questions in Turkish, through a program on a computer. That part is missing here, so when you talk to it you hear one of the phrases it keeps for when the internet is down.',
    lisans: 'The voice is AI-generated. The project is MIT licensed. This page also contains FluxGarage RoboEyes, which is GPL-3.0, so the compiled program is distributed under GPL-3.0. <a href="https://github.com/NyancatGo/Pitircik">Source code</a> · <a href="https://github.com/NyancatGo/Pitircik/blob/main/THIRD_PARTY.md">Libraries and licenses</a> · <a href="https://github.com/NyancatGo/Pitircik/tree/main/araclar/sanal_kart">How the virtual board works</a>',
    durum: { IDLE: 'It is awake and looking around.', LISTENING: 'It is listening.', THINKING: 'It is thinking.', TALKING: 'It is talking.', HAPPY: 'It is happy!',
      SAD: 'It is sad.', SURPRISED: 'It is surprised!', DIZZY: 'It is dizzy.', SLEEPY: 'It fell asleep. Pet it to wake it up.' },
    beklerken: 'A minute goes by…', uyuyor: 'It is waiting for you.', once: 'Wake it up first. Then watch the rules light up as you play with it.',
    cunku: (v, k) => (k.length > 1 ? `Happiness is ${v}, ${k.map((x) => `partly because ${x}`).join(', ')}.` : `Happiness is ${v} because ${k[0]}.`),
  },
  tr: {
    digerDil: 'English',
    baslik: 'Sev, salla, boş ver',
    alt: 'Bu Pıtırcık, bir masa robotu. ESP32-S3 kartındaki gerçek yazılımı bu sekmede çalışıyor; yani masada nasıl davranıyorsa burada da öyle davranır.',
    yukleniyor: 'Yükleniyor…', uyandir: 'Uyandır', hata: 'Bu tarayıcı robotu başlatamadı.',
    ekran: 'Robotun yüzü. Basınca sevilir, sürükleyince sallanır.',
    d1: 'Basılı tut, konuş', d2: 'Ruh hâlini göster',
    salla: 'Salla', yatir: 'Yan yatır', ters: 'Ters çevir', alkis: 'İki kez alkışla', bekle: 'Bir dakika ilgilenme',
    sesAcik: 'Ses', telefon: 'Telefonumu salla',
    neden: 'Neden böyle hissediyor?', girdi: 'Algıladıkları', sonuc: 'Hissettikleri',
    sevilme: 'Sevilme', sallanma: 'Sallanma', ilgisizlik: 'İlgisizlik', mutluluk: 'Mutluluk', enerji: 'Enerji',
    kurallar: '12 bulanık mantık kuralı. Yananlar şu an çalışıyor.',
    dene: 'Şunları dene', seri: 'Seri monitör', gonder: 'Gönder',
    nasil: 'Burada ne çalışıyor?',
    nasil1: 'Karta yüklediğimiz dosyanın kendisi, tek satırı değişmeden WebAssembly’ye derlendi. Ekranın, hareket algılayıcısının, düğmelerin, mikrofonun ve hoparlörün yerini ince bir katman tutuyor. Tarayıcından dışarı hiçbir şey gitmez.',
    nasil2: 'Robot masada Türkçe sorulara da cevap verir, bunu bilgisayardaki bir programla yapar. O bölüm burada yok. Konuşursan internet kesildiğinde söylediği hazır cümlelerden birini duyarsın.',
    lisans: 'Ses yapay zekâyla üretildi. Proje MIT lisanslı. Bu sayfada GPL-3.0 lisanslı FluxGarage RoboEyes da var, o yüzden derlenmiş program GPL-3.0 ile dağıtılıyor. <a href="https://github.com/NyancatGo/Pitircik">Kaynak kod</a> · <a href="https://github.com/NyancatGo/Pitircik/blob/main/THIRD_PARTY.md">Kütüphaneler ve lisanslar</a> · <a href="https://github.com/NyancatGo/Pitircik/tree/main/araclar/sanal_kart">Sanal kart nasıl çalışıyor?</a>',
    durum: { IDLE: 'Uyanık, etrafa bakıyor.', LISTENING: 'Dinliyor.', THINKING: 'Düşünüyor.', TALKING: 'Konuşuyor.', HAPPY: 'Mutlu!',
      SAD: 'Üzgün.', SURPRISED: 'Şaşırdı!', DIZZY: 'Başı döndü.', SLEEPY: 'Uyudu. Uyandırmak için sev.' },
    beklerken: 'Bir dakika geçiyor…', uyuyor: 'Seni bekliyor.', once: 'Önce uyandır. Sonra onunla oynadıkça hangi kuralların yandığına bak.',
    cunku: (v, k) => (k.length > 1 ? `Mutluluk ${v}: ${k.map((x) => `kısmen ${x} diye`).join(', ')}.` : `Mutluluk ${v}, çünkü ${k[0]}.`),
  },
};
// Kuralların yalnız sözleri; hesabı yazılım yapar, hangisinin çalıştığını o söyler.
const KURAL = [
  { m: 1, en: ['it is petted a lot', 'happy'], tr: ['çok seviliyor', 'mutlu'] },
  { m: 1, en: ['it is petted a bit and you were just here', 'happy'], tr: ['orta seviliyor ve az önce buradaydın', 'mutlu'] },
  { m: 1, en: ['it is petted a bit but you have been away', 'normal'], tr: ['orta seviliyor ama bir süredir yoksun', 'normal'] },
  { m: 1, en: ['it is rarely petted but you were here not long ago', 'normal'], tr: ['az seviliyor ama yakın zamanda buradaydın', 'normal'] },
  { m: 1, en: ['it is rarely petted and you have been gone a long time', 'sad'], tr: ['az seviliyor ve uzun süredir yoksun', 'üzgün'] },
  { m: 1, en: ['it is shaken hard', 'sad'], tr: ['sert sallanıyor', 'üzgün'] },
  { en: ['you were just here', 'lively'], tr: ['az önce buradaydın', 'canlı'] },
  { en: ['you have been away for a bit', 'normal'], tr: ['biraz ilgilenmedin', 'orta'] },
  { en: ['you have been gone a long time', 'tired'], tr: ['uzun süredir ilgilenmedin', 'yorgun'] },
  { en: ['it is petted a lot', 'lively'], tr: ['çok seviliyor', 'canlı'] },
  { en: ['it is shaken gently', 'lively'], tr: ['hafif sallanıyor', 'canlı'] },
  { en: ['it is shaken hard', 'tired'], tr: ['sert sallanıyor', 'yorgun'] },
];
const KESIF = [
  { ad: 'sev', en: 'Press its face. That is a pat.', tr: 'Yüzüne bas. Bu bir okşama.', oldu: (d) => d.durum === 'HAPPY' },
  { ad: 'kalp', en: 'Pat it four times. Its eyes turn into hearts.', tr: 'Dört kez okşa. Gözleri kalp olur.', oldu: (d) => d.durum === 'HAPPY' && d.s >= 3 && d.m >= 60 },
  { ad: 'mod', en: 'Press button 2. The robot shows its own rules.', tr: '2. düğmeye bas. Robot kurallarını kendisi gösterir.', oldu: (d) => d.yazi.includes('Kurallar') },
  { ad: 'salla', en: 'Drag it left and right, fast.', tr: 'Sağa sola hızlıca sürükle.', oldu: (d) => d.durum === 'DIZZY' },
  { ad: 'ters', en: 'Turn it upside down.', tr: 'Ters çevir.', oldu: (d) => d.durum === 'SURPRISED' },
  { ad: 'konus', en: 'Hold button 1 for two seconds and let go.', tr: '1. düğmeyi iki saniye basılı tut, bırak.', oldu: (d, g) => g.konustu },
  { ad: 'uyku', en: 'Ignore it for a minute. It yawns, then sleeps.', tr: 'Bir dakika ilgilenme. Önce esner, sonra uyur.', oldu: (d) => d.durum === 'SLEEPY' && d.i > 45 },
  { ad: 'nefes', en: 'Press button 2 twice. It breathes with you.', tr: '2. düğmeye iki kez bas. Seninle nefes alır.', oldu: (d, g) => g.gunluk.includes('[Nefes] 3 tur') },
];

let dil = (new URLSearchParams(location.search).get('lang') || navigator.language || 'en').startsWith('tr') ? 'tr' : 'en';
const gorulen = new Set();
const gozlem = { gunluk: '', konustu: false };
let kart = null, sonD = null, calisiyor = false;

function dilYaz() {
  const m = METIN[dil];
  document.documentElement.lang = dil;
  document.title = dil === 'tr' ? 'Pıtırcık tarayıcında' : 'Pıtırcık in your browser';
  for (const e of document.querySelectorAll('[data-m]')) {
    if (e.dataset.m === 'lisans') e.innerHTML = m.lisans; else e.textContent = m[e.dataset.m];
  }
  $('#dil').textContent = m.digerDil;
  $('#dil').lang = dil === 'tr' ? 'en' : 'tr';
  $('#ekran-kutu').setAttribute('aria-label', m.ekran);
  $('#kurallar').replaceChildren(...KURAL.map((k, i) => {
    const li = document.createElement('li'), b = document.createElement('b'), s = document.createElement('span');
    b.textContent = `R${i + 1}`;
    s.textContent = `${k[dil][0][0].toLocaleUpperCase(dil)}${k[dil][0].slice(1)} → ${k[dil][1]}`;
    li.append(b, s);
    return li;
  }));
  $('#kesif').replaceChildren(...KESIF.map((k) => {
    const li = document.createElement('li');
    li.id = `k-${k.ad}`;
    li.textContent = k[dil];
    li.classList.toggle('oldu', gorulen.has(k.ad));
    return li;
  }));
  if (sonD) goster(sonD); else $('#cumle').textContent = m.once;
}
$('#dil').onclick = () => { dil = dil === 'tr' ? 'en' : 'tr'; dilYaz(); };

// ---------------------------------------------------------------- yazılıma komut
const komut = (s) => JSON.parse(kart.ccall('kart_komut', 'string', ['string'], [s]));
const pin = (no, v) => komut(`pin ${no} ${v}`);

// ---------------------------------------------------------------- ekran
const tuval = $('#ekran'), cizim = tuval.getContext('2d'), resim = cizim.createImageData(128, 64);
let sonKare = -1;
function ekranCiz() {
  const kare = kart._kart_kare();
  if (kare === sonKare) return;
  sonKare = kare;
  const p = kart._kart_ekran(), b = kart.HEAPU8, r = resim.data;
  for (let y = 0, o = 0; y < 64; y++) {
    for (let x = 0; x < 128; x++, o += 4) {
      const v = (b[p + x + (y >> 3) * 128] >> (y & 7)) & 1;
      r[o] = 191; r[o + 1] = 230; r[o + 2] = 255; r[o + 3] = v ? 255 : 0;
    }
  }
  cizim.putImageData(resim, 0, 0);
}

// ---------------------------------------------------------------- ses: 16 kHz mono parçalar uç uca çalınır
let sesOrtami = null, sesSonu = 0, sesAcik = true;
function sesAc() {
  try { sesOrtami = new AudioContext({ sampleRate: 16000 }); } catch { try { sesOrtami = new AudioContext(); } catch { sesOrtami = null; } }
}
// Telefon aranınca ya da sekme değişince tarayıcı sesi durdurabilir: sonraki dokunuşta sürdür.
addEventListener('pointerdown', () => { if (sesAcik && sesOrtami && sesOrtami.state !== 'running') sesOrtami.resume().catch(() => {}); }, true);
function sesCal() {
  const n = kart._kart_ses_adet();
  if (!n) return;
  if (sesOrtami && sesAcik && sesOrtami.state === 'running') {
    const bas = kart._kart_ses() >> 1, veri = kart.HEAP16.subarray(bas, bas + n);
    const t = sesOrtami.createBuffer(1, n, 16000), k = t.getChannelData(0);
    for (let i = 0; i < n; i++) k[i] = veri[i] / 32768;
    const simdi = sesOrtami.currentTime;
    if (sesSonu < simdi + 0.01 || sesSonu > simdi + 1) sesSonu = simdi + 0.08;
    const c = sesOrtami.createBufferSource();
    c.buffer = t;
    c.connect(sesOrtami.destination);
    c.start(sesSonu);
    sesSonu += n / 16000;
  }
  kart._kart_ses_bosalt();
}

// ---------------------------------------------------------------- durum
const yuvarla = (v) => Math.round(v);
function goster(d) {
  sonD = d;
  const m = METIN[dil];
  $('#durum').textContent = ileri > 0 ? m.beklerken : m.durum[d.durum] || '';
  const sayi = { s: d.s, h: d.h, i: Math.min(120, d.i), m: d.m, e: d.e };
  for (const [k, v] of Object.entries(sayi)) $(`#g-${k}`).value = v;
  $('#y-s').textContent = `${yuvarla(d.s)}×`;
  $('#y-h').textContent = `${d.h.toFixed(1)} g`;
  $('#y-i').textContent = `${yuvarla(sayi.i)} ${dil === 'tr' ? 'sn' : 's'}`;
  $('#y-m').textContent = yuvarla(d.m);
  $('#y-e').textContent = yuvarla(d.e);
  [...$('#kurallar').children].forEach((li, i) => li.classList.toggle('etkin', !!((d.kurallar >> (i + 1)) & 1)));      // bit 1: R1
  const sebep = KURAL.filter((k, i) => k.m && (d.kurallar >> (i + 1)) & 1).map((k) => k[dil][0]);
  $('#cumle').textContent = sebep.length ? m.cunku(yuvarla(d.m), sebep) : m.uyuyor;
  tuval.classList.toggle('kisik', d.kisik);
  if (d.durum === 'TALKING' && gozlem.dinledi) gozlem.konustu = true;
  if (d.durum === 'LISTENING') gozlem.dinledi = true;
  for (const k of KESIF) {
    if (gorulen.has(k.ad) || !k.oldu(d, gozlem)) continue;
    gorulen.add(k.ad);
    $(`#k-${k.ad}`)?.classList.add('oldu');
  }
}
let satirNo = 0;
function gunlukOku() {
  const y = komut(`gunluk ${satirNo}`);
  if (!y.satirlar.length) return;
  satirNo = y.son;
  const kutu = $('#gunluk'), dip = kutu.scrollHeight - kutu.scrollTop - kutu.clientHeight < 30;
  const yeni = y.satirlar.map(([t, s]) => `${(t / 1000).toFixed(2).padStart(8)}  ${s}\n`).join('');
  gozlem.gunluk = (gozlem.gunluk + yeni).slice(-40000);
  kutu.textContent = gozlem.gunluk;
  if (dip) kutu.scrollTop = kutu.scrollHeight;
}

// ---------------------------------------------------------------- hareket: sürükleme ivmeye çevrilir
const govde = $('#robot'), yuz = $('#ekran-kutu');
let konum = 0, hiz = 0, hedef = 0, surukleniyor = false, durus = 'duz';
const PIKSEL_G = 9000;                 // bu kadar piksel/sn² robota 1 g gelir
function fizik(dt) {
  const eski = hiz, k = surukleniyor ? 900 : 260, s = surukleniyor ? 42 : 16;
  hiz += ((hedef - konum) * k - hiz * s) * dt;
  konum += hiz * dt;
  if (Math.abs(konum) < 0.05 && Math.abs(hiz) < 0.5 && !surukleniyor) konum = hiz = 0;
  const a = (hiz - eski) / dt / PIKSEL_G;
  const donus = durus === 'yan' ? 90 : durus === 'ters' ? 180 : 0;
  const olcek = durus === 'yan' ? ' scale(.72)' : '';       // yan yatınca yerine sığsın
  govde.style.transform = konum || donus ? `translateX(${konum.toFixed(1)}px) rotate(${(donus + konum * 0.05).toFixed(2)}deg)${olcek}` : '';
  return Math.abs(a) < 0.02 ? 0 : Math.max(-3, Math.min(3, a));
}

// Yüze basmak dokunmadır; sürüklemek sallamadır. Hangisi olduğu ilk 120 ms'de ya da 10 pikselde belli olur.
let basis = null;
yuz.addEventListener('pointerdown', (o) => {
  if (!calisiyor || o.button || basis) return;      // ikinci parmak sayılmaz
  yuz.setPointerCapture(o.pointerId);
  basis = { no: o.pointerId, x: o.clientX, y: o.clientY, dokundu: false };
  basis.sayac = setTimeout(() => { if (basis && !surukleniyor) { basis.dokundu = true; pinBas(DOKUNMA, 1); } }, 120);
});
yuz.addEventListener('pointermove', (o) => {
  if (!basis || o.pointerId !== basis.no) return;
  const dx = o.clientX - basis.x;
  if (!surukleniyor && !basis.dokundu && Math.hypot(dx, o.clientY - basis.y) > 10) { surukleniyor = true; clearTimeout(basis.sayac); govde.classList.remove('don'); }
  if (surukleniyor) hedef = Math.max(-140, Math.min(140, dx));
});
function birak(o) {
  if (!basis || (o && o.pointerId !== basis.no)) return;
  clearTimeout(basis.sayac);
  if (basis.dokundu) pinBirak(DOKUNMA, 0, 0);
  else if (!surukleniyor) dokun();
  surukleniyor = false;
  hedef = 0;
  basis = null;
}
for (const ad of ['pointerup', 'pointercancel', 'lostpointercapture']) yuz.addEventListener(ad, birak);
yuz.addEventListener('contextmenu', (o) => o.preventDefault());
// Hızlı okşamalar üst üste binerse kart tek dokunuş sanır: sıraya konur.
let dokunSonu = 0;
function dokun() {
  const bekle = Math.max(0, dokunSonu - saat);
  if (bekle > 600) return;
  dokunSonu = saat + bekle + 140;
  sonra(bekle, () => pin(DOKUNMA, 1));
  sonra(bekle + 70, () => pin(DOKUNMA, 0));
}
yuz.addEventListener('keydown', (o) => { if (o.target === yuz && calisiyor && !o.repeat && (o.key === 'Enter' || o.key === ' ')) { o.preventDefault(); dokun(); } });

// Yazılımın saatiyle çalışan küçük zamanlayıcı: sekme gizlenince robotla birlikte durur.
let saat = 0;
const bekleyen = [];
const sonra = (ms, is) => bekleyen.push({ an: saat + ms, is });
// Pini ms sonra bırakır. Aynı pine yeniden basılırsa eski bırakma geçersizdir.
const basisNo = {};
const pinBas = (no, v) => { basisNo[no] = (basisNo[no] || 0) + 1; pin(no, v); };
const pinBirak = (no, v, ms) => { const n = basisNo[no]; sonra(ms, () => { if (basisNo[no] === n) pin(no, v); }); };

for (const [id, no] of Object.entries(DUGME)) {
  const d = document.getElementById(id);
  const bas = (o) => { if (!calisiyor || d.classList.contains('basili')) return; o.preventDefault(); d.classList.add('basili'); d.basildi = saat; pinBas(no, 0); };
  const cek = () => { if (!d.classList.contains('basili')) return; d.classList.remove('basili'); pinBirak(no, 1, Math.max(0, 60 - (saat - d.basildi))); };
  d.addEventListener('pointerdown', (o) => { if (o.button) return; d.setPointerCapture(o.pointerId); bas(o); });
  for (const ad of ['pointerup', 'pointercancel', 'lostpointercapture']) d.addEventListener(ad, cek);
  d.addEventListener('contextmenu', (o) => o.preventDefault());
  d.addEventListener('keydown', (o) => { if (!o.repeat && (o.key === 'Enter' || o.key === ' ')) bas(o); });
  d.addEventListener('keyup', (o) => { if (o.key === 'Enter' || o.key === ' ') cek(); });
  d.addEventListener('blur', cek);
}

let ileri = 0;                          // hızlı geçirilecek süre (ms)
const YON = { duz: '0 0 1', yan: '1 0 0.05', ters: '0 0.05 -1' };
function yatir(yeni) {
  durus = durus === yeni ? 'duz' : yeni;
  govde.classList.add('don');
  komut(`don ${YON[durus]} 500`);
  $('[data-e=yatir]').setAttribute('aria-pressed', durus === 'yan');
  $('[data-e=ters]').setAttribute('aria-pressed', durus === 'ters');
}
function alkisla() {
  const el = (gecikme) => {              // el çırpma: ani başlayıp ~40 ms'de sönen gürültü
    const n = 960, p = kart._malloc(n * 2);
    for (let i = 0; i < n; i++) kart.HEAP16[(p >> 1) + i] = 26000 * Math.exp(-i / 110) * (Math.random() * 2 - 1);
    kart._kart_mik(p, n, gecikme);
    kart._free(p);
  };
  el(400); el(750);
}
const EYLEM = {
  salla() { govde.classList.remove('don'); komut('salla 1100 3 1.3 1 0 0'); sallaBit = saat + 1100; },
  yatir: () => yatir('yan'),
  ters: () => yatir('ters'),
  alkis: alkisla,
  bekle() { ileri = 62000; },
  ses(d) { sesAcik = !sesAcik; d.setAttribute('aria-pressed', sesAcik); },
  async telefon(d) {
    if (telefonIzle) { removeEventListener('devicemotion', telefonIzle); telefonIzle = null; telefonG = [0, 0, 0]; d.setAttribute('aria-pressed', 'false'); return; }
    d.disabled = true;
    const izin = typeof DeviceMotionEvent.requestPermission === 'function' ? await DeviceMotionEvent.requestPermission().catch(() => '') : 'granted';
    d.disabled = false;
    if (izin !== 'granted') return;
    let ort = null;
    telefonIzle = (o) => {               // yerçekimini ağır bir ortalamayla ayır, kalan sallamadır
      const a = o.accelerationIncludingGravity;
      if (!a || a.x === null) return;
      const g = [a.x, a.y, a.z].map((v) => v / 9.81);
      ort = ort ? ort.map((o1, i) => o1 + (g[i] - o1) * 0.05) : g;
      telefonG = g.map((v, i) => v - ort[i]);
    };
    addEventListener('devicemotion', telefonIzle);
    d.setAttribute('aria-pressed', 'true');
  },
};
let telefonIzle = null, telefonG = [0, 0, 0], sallaBit = 0;
$('#eylemler').addEventListener('click', (o) => { const d = o.target.closest('button'); if (d && calisiyor) EYLEM[d.dataset.e](d); });
if (window.DeviceMotionEvent && matchMedia('(pointer: coarse)').matches) $('[data-e=telefon]').hidden = false;
$('#komut').addEventListener('submit', (o) => { o.preventDefault(); const s = $('#satir').value.trim(); if (s && calisiyor) { komut(`seri ${s}`); $('#satir').value = ''; } });

// ---------------------------------------------------------------- döngü
let onceki = 0, sonDurum = 0;
function adim(simdi) {
  requestAnimationFrame(adim);
  let dt = Math.min(100, simdi - onceki);
  onceki = simdi;
  if (dt <= 0) return;
  if (ileri > 0) {                       // ~20 kat hızlı, sessiz
    const n = Math.min(ileri, dt * 20);
    ileri -= n;
    for (let k = 0; k < n; k += 100) kart._kart_ilerle(Math.min(100, n - k));
    saat += n;
    kart._kart_ses_bosalt();
  } else {
    const a = fizik(dt / 1000);
    kart._kart_ivme(a + telefonG[0], telefonG[1], telefonG[2]);
    if (saat < sallaBit) govde.style.transform = `translateX(${(Math.sin((sallaBit - saat) / 1000 * 18.8) * 26).toFixed(1)}px)`;
    kart._kart_ilerle(dt);
    saat += dt;
    sesCal();
  }
  for (const b of bekleyen.filter((x) => x.an <= saat).sort((x, y) => x.an - y.an)) { bekleyen.splice(bekleyen.indexOf(b), 1); b.is(); }
  ekranCiz();
  if (simdi - sonDurum > 100) { sonDurum = simdi; goster(komut('durum')); gunlukOku(); }
}

const uyandir = $('#uyandir');
uyandir.onclick = () => {
  const klavye = uyandir.matches(':focus-visible');
  sesAc();
  uyandir.remove();
  govde.classList.remove('kapali');
  for (const d of document.querySelectorAll('button:disabled')) d.disabled = false;
  for (const [k, v] of [['ses', '85'], ['sohbet', '0']]) kart.ccall('kart_tercih', null, ['string', 'string'], [k, v]);
  kart._kart_ac(crypto.getRandomValues(new Uint32Array(1))[0], 0);
  calisiyor = true;
  yuz.tabIndex = 0;
  if (klavye) yuz.focus({ preventScroll: true });
  onceki = performance.now();
  requestAnimationFrame(adim);
};

dilYaz();
try {
  kart = await (await import('./kart.mjs')).default();
  uyandir.disabled = false;
  uyandir.firstElementChild.dataset.m = 'uyandir';
  uyandir.firstElementChild.textContent = METIN[dil].uyandir;
} catch (e) {
  console.error(e);
  uyandir.firstElementChild.dataset.m = 'hata';
  uyandir.firstElementChild.textContent = METIN[dil].hata;
}
// Denemeler ve meraklılar için: konsoldan pitircik.komut('durum')
globalThis.pitircik = { komut: (s) => komut(s), get kart() { return kart; }, ileri: (ms) => { ileri = ms; } };
