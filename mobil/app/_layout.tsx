import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useColorScheme } from 'react-native';
import { useEffect } from 'react';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';

import { BaglantiSaglayici, useBaglanti } from '@/src/baglanti/BaglantiContext';
import { useTema } from '@/src/tema/useTema';
import 'react-native-reanimated';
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
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="baglanti" />
          <Stack.Screen name="eslestir" options={{ presentation: 'modal' }} />
          <Stack.Screen name="beyin" options={{ animation: 'slide_from_right' }} />
          <Stack.Screen name="kumanda" options={{ animation: 'slide_from_right' }} />
          <Stack.Screen name="sunum" options={{ animation: 'slide_from_right' }} />
          <Stack.Screen name="teknik" options={{ animation: 'slide_from_right' }} />
        </Stack>
      </BaglantiSaglayici>
    </ThemeProvider>
  );
}
