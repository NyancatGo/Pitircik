import { useReducedMotion } from 'react-native-reanimated';
import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useColorScheme } from 'react-native';
import { useEffect } from 'react';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';

import { BaglantiSaglayici, useBaglanti } from '@/src/baglanti/BaglantiContext';
import { useTema } from '@/src/tema/useTema';
export { ErrorBoundary } from 'expo-router';

SplashScreen.preventAutoHideAsync();

// Kayıtlı eşleşme okunup ilk durum gelene kadar (en fazla 1,5 sn) açılış ekranı kalır;
// ana ekranda "Eşleştirme bekleniyor" / "Robot çevrimdışı" bir an yanıp sönmez.
function AcilisEkrani() {
  const { acilisHazir } = useBaglanti();
  useEffect(() => {
    if (acilisHazir) void SplashScreen.hideAsync().catch(() => undefined);
  }, [acilisHazir]);
  return null;
}

export default function RootLayout() {
  const azalt = useReducedMotion();
  const koyu = useColorScheme() !== 'light';
  const tema = useTema();
  const gezinmeTemasi = koyu ? DarkTheme : DefaultTheme;

  return (
    <ThemeProvider value={{ ...gezinmeTemasi, colors: {
      ...gezinmeTemasi.colors, background: tema.zemin, card: tema.yuzey, text: tema.metin,
      border: tema.kenar, primary: tema.vurgu, notification: tema.hata,
    } }}>
      <StatusBar style={koyu ? 'light' : 'dark'} />
      <BaglantiSaglayici>
        <AcilisEkrani />
        <Stack screenOptions={{ headerShown: false, animation: azalt ? 'none' : 'slide_from_right',
          contentStyle: { backgroundColor: tema.zemin } }}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="baglanti" />
          <Stack.Screen name="eslestir" options={{ presentation: 'modal', animation: azalt ? 'none' : 'slide_from_bottom' }} />
          <Stack.Screen name="beyin" />
          <Stack.Screen name="kumanda" />
          <Stack.Screen name="sunum" />
          <Stack.Screen name="teknik" />
          <Stack.Screen name="deney" />
          <Stack.Screen name="karakter" />
        </Stack>
      </BaglantiSaglayici>
    </ThemeProvider>
  );
}
