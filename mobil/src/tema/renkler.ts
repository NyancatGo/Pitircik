export const renkler = {
  koyu: {
    zemin: '#0B0B0F',
    yuzey: '#16161D',
    yuzZemin: '#050507',
    kenar: '#26262F',
    metin: '#F5F5F7',
    ikincilMetin: '#A1A1AA',
    vurgu: '#FFC94D',
    basari: '#4ADE80',
    uyari: '#F59E0B',
    hata: '#F87171',
    goz: '#F5F5F7',
  },
  acik: {
    zemin: '#F5F5F7',
    yuzey: '#FFFFFF',
    yuzZemin: '#0B0B0F',
    kenar: '#E0E0E6',
    metin: '#18181B',
    ikincilMetin: '#63636D',
    vurgu: '#B77900',
    basari: '#15803D',
    uyari: '#B45309',
    hata: '#DC2626',
    goz: '#F5F5F7',
  },
} as const;

export type Tema = (typeof renkler)[keyof typeof renkler];
