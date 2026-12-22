/** Köprünün ses yazma ucu 16 kHz, 16 bit, tek kanal ham ses ister. */
export const SES_HZ = 16_000;
/** 6 saniye. Köprüdeki MAX_ASK_BYTES ile aynı. */
export const SES_EN_COK_BAYT = 192_000;
/** 0,5 saniye. Robottaki butonla aynı alt sınır. */
export const SES_EN_AZ_BAYT = 16_000;

/** expo-audio'nun verdiği int16 parça. Cihaz istenen hızı veremezse sampleRate farklı gelir. */
export interface SesParcasi {
  data: ArrayBuffer;
  sampleRate: number;
  channels: number;
}

const ornekSayisi = (p: SesParcasi) => Math.floor(p.data.byteLength / 2 / Math.max(1, p.channels));

export function sesSuresi(parcalar: readonly SesParcasi[]): number {
  return parcalar.reduce((sn, p) => sn + ornekSayisi(p) / p.sampleRate, 0);
}

/** Parçaları köprünün istediği tek kayda çevirir; 6 saniyeden fazlasını keser. */
export function pcmBirlestir(parcalar: readonly SesParcasi[]): ArrayBuffer {
  if (!parcalar.length) return new ArrayBuffer(0);
  const hiz = parcalar[0].sampleRate;
  const kaynak = new Int16Array(parcalar.reduce((n, p) => n + ornekSayisi(p), 0));
  let yer = 0;
  for (const p of parcalar) {
    const ham = new Int16Array(p.data, 0, ornekSayisi(p) * p.channels);
    if (p.channels === 1) {
      kaynak.set(ham, yer);
      yer += ham.length;
    } else {
      for (let i = 0; i < ham.length; i += p.channels) kaynak[yer++] = (ham[i] + ham[i + 1]) / 2;
    }
  }
  const oran = hiz / SES_HZ;
  const boy = Math.min(Math.floor(kaynak.length / oran), SES_EN_COK_BAYT / 2);
  if (oran === 1) return kaynak.slice(0, boy).buffer;
  const cikti = new Int16Array(boy);
  for (let i = 0; i < boy; i++) {
    if (oran < 1) {
      const x = i * oran;
      const a = Math.floor(x);
      cikti[i] = kaynak[a] + ((kaynak[a + 1] ?? kaynak[a]) - kaynak[a]) * (x - a);
      continue;
    }
    // Yavaşlatırken aradaki örneklerin ortalaması alınır; tek tek seçmek tiz sesleri cızırtıya çevirir.
    const ilk = Math.floor(i * oran);
    const son = Math.max(ilk + 1, Math.floor((i + 1) * oran));
    let toplam = 0;
    for (let k = ilk; k < son; k++) toplam += kaynak[k];
    cikti[i] = toplam / (son - ilk);
  }
  return cikti.buffer;
}

/** Parçanın ses düzeyi, 0 (sessiz) ile 1 (yakından konuşma) arası. */
export function sesDuzeyi(data: ArrayBuffer): number {
  const ham = new Int16Array(data, 0, Math.floor(data.byteLength / 2));
  if (!ham.length) return 0;
  let toplam = 0;
  for (let i = 0; i < ham.length; i++) toplam += ham[i] * ham[i];
  const dbfs = 10 * Math.log10(toplam / ham.length / 32768 ** 2 + 1e-10);
  return Math.max(0, Math.min(1, (dbfs + 52) / 38));
}
