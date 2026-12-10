import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useColorScheme } from 'react-native';
import { useEffect } from 'react';
import * as SplashScreen from 'expo-splash-screen';
import { StatusBar } from 'expo-status-bar';

import { BaglantiSaglayici } from '@/src/baglanti/BaglantiContext';
import { useTema } from '@/src/tema/useTema';
import 'react-native-reanimated';
export { ErrorBoundary } from 'expo-router';

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const koyu = useColorScheme() !== 'light';
  const tema = useTema();
  const gezinmeTemasi = koyu ? DarkTheme : DefaultTheme;
  useEffect(() => {
    SplashScreen.hideAsync();
  }, []);

  return (
    <ThemeProvider value={{ ...gezinmeTemasi, colors: {
      ...gezinmeTemasi.colors, background: tema.zemin, card: tema.yuzey, text: tema.metin,
      border: tema.kenar, primary: tema.vurgu, notification: tema.hata,
    } }}>
      <StatusBar style={koyu ? 'light' : 'dark'} />
      <BaglantiSaglayici>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="baglanti" />
          <Stack.Screen name="eslestir" options={{ presentation: 'modal' }} />
        </Stack>
      </BaglantiSaglayici>
    </ThemeProvider>
  );
}
