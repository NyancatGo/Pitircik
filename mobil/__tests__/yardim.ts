/** test-renderer çıktısında gezinme. */
export interface Dugum {
  type: string;
  props: Record<string, unknown> & { jestAnimatedStyle?: { value?: Record<string, unknown> } };
  children?: (Dugum | string)[] | null;
}
type Agac = Dugum | string | (Dugum | string)[] | null | undefined;

export function hepsi(d: Agac, kosul: (x: Dugum) => boolean, c: Dugum[] = []): Dugum[] {
  if (!d || typeof d === 'string') return c;
  if (Array.isArray(d)) {
    d.forEach((x) => hepsi(x, kosul, c));
    return c;
  }
  if (kosul(d)) c.push(d);
  return hepsi(d.children, kosul, c);
}
export const kimlikli = (d: Agac, id: string) => hepsi(d, (x) => x.props.testID === id);

export function yazi(d: Agac): string {
  if (d == null) return '';
  if (typeof d === 'string') return d;
  if (Array.isArray(d)) return d.map(yazi).join('');
  return yazi(d.children) + (/text/i.test(d.type) ? ' | ' : '');
}

/** Düz stil ile animasyonun o anki değeri birlikte. */
export function stil(d: Dugum): Record<string, unknown> {
  const duz = (s: unknown): object => (Array.isArray(s) ? Object.assign({}, ...s.map(duz)) : (s as object) ?? {});
  return { ...duz(d.props.style), ...(d.props.jestAnimatedStyle?.value ?? {}) };
}
export function donusum(d: Dugum, ad: 'scale' | 'scaleX' | 'scaleY'): number {
  const t = ((stil(d).transform as Record<string, unknown>[]) ?? []).filter((x) => ad in x);
  return t.reduce((n, x) => n * Number(x[ad]), 1);
}

/** Yazısı ya da etiketi `ad` olan, basılabilen en içteki öğe. */
export function tus(d: Agac, ad: string): Dugum {
  const l = hepsi(d, (x) => typeof x.props.onClick === 'function' && (x.props.accessibilityLabel === ad || yazi(x).replace(/ \| /g, '') === ad));
  if (!l.length) throw new Error('tuş yok: ' + ad);
  return l[l.length - 1];
}
