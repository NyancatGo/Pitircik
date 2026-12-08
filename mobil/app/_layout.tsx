import { DarkTheme, DefaultTheme, Stack, ThemeProvider } from 'expo-router';
import { useColorScheme } from 'react-native';
import { useEffect } from 'react';
import * as SplashScreen from 'expo-splash-screen';

import { BaglantiSaglayici } from '@/src/baglanti/BaglantiContext';
import 'react-native-reanimated';
export { ErrorBoundary } from 'expo-router';

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const koyu = useColorScheme() !== 'light';
  useEffect(() => {
    SplashScreen.hideAsync();
  }, []);

  return (
    <ThemeProvider value={koyu ? DarkTheme : DefaultTheme}>
      <BaglantiSaglayici>
        <Stack screenOptions={{ headerShown: false }}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="eslestir" options={{ presentation: 'modal' }} />
        </Stack>
      </BaglantiSaglayici>
    </ThemeProvider>
  );
}
