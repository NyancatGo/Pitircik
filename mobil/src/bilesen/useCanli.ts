import { useIsFocused } from 'expo-router';
import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import {
  cancelAnimation, Easing, useReducedMotion, useSharedValue, withRepeat, withTiming, type SharedValue,
} from 'react-native-reanimated';

/** Sürekli hareket yalnız ekran görünürken çalışır; cihazda hareket azaltma açıksa hiç çalışmaz. */
export function useCanli(): boolean {
  const azalt = useReducedMotion();
  const odakta = useIsFocused();
  const [onPlan, setOnPlan] = useState(AppState.currentState === 'active');
  useEffect(() => {
    const abone = AppState.addEventListener('change', (yeni) => setOnPlan(yeni === 'active'));
    // Soğuk açılışta ilk çizim 'background' okuyup dinleyici kurulmadan 'active' olmuş olabilir; sahne donuk kalmasın.
    const esitle = setTimeout(() => setOnPlan(AppState.currentState === 'active'), 0);
    return () => {
      abone.remove();
      clearTimeout(esitle);
    };
  }, []);
  return odakta && onPlan && !azalt;
}

/**
 * Dakikada bir tur atan tek saat (0..1). Sürekli hareketlerin hepsi bundan türer:
 * robotun durumu değişince ya da nabız gelince hiçbiri baştan başlamaz.
 */
export function useSaat(canli: boolean): SharedValue<number> {
  const saat = useSharedValue(0);
  useEffect(() => {
    if (!canli) return;
    saat.set(0);
    saat.set(withRepeat(withTiming(1, { duration: 60_000, easing: Easing.linear }), -1, false));
    return () => cancelAnimation(saat);
  }, [canli, saat]);
  return saat;
}

/** Saatten dakikada `tur` kez salınan -1..1 değeri. `tur` tam sayı olmalı ki başa sararken atlamasın. */
export function salla(saat: number, tur: number, faz = 0): number {
  'worklet';
  return Math.sin((saat * tur + faz) * 2 * Math.PI);
}

/** Saatten dakikada `tur` kez 0'dan 1'e giden değer. */
export function dalga(saat: number, tur: number, faz = 0): number {
  'worklet';
  return (saat * tur + faz) % 1;
}
