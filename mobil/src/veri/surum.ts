/** Ayarlar ekranının altındaki sürüm satırı: "1.3.0 (6) · 24bc779". */
export function surumYazisi(ayar: {
  version?: string;
  android?: { versionCode?: number };
  extra?: { commit?: unknown };
} | null | undefined): string {
  const surum = ayar?.version ?? '?';
  const kod = ayar?.android?.versionCode;
  const commit = typeof ayar?.extra?.commit === 'string' && /^[0-9a-f]{4,40}\+?$/.test(ayar.extra.commit)
    ? ayar.extra.commit : null;
  return surum + (kod ? ` (${kod})` : '') + (commit ? ` · ${commit}` : '');
}
