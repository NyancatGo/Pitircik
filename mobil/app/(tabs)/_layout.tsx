import { useReducedMotion } from 'react-native-reanimated';
import { Tabs } from 'expo-router';
import { Platform, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Isaret } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

const sekmeler = [
  ['index', 'Pıtırcık', 'yuz'],
  ['sohbet', 'Sohbet', 'sohbet'],
  ['asistan', 'Asistan', 'liste'],
  ['ayarlar', 'Ayarlar', 'ayar'],
] as const;

export default function TabLayout() {
  const azalt = useReducedMotion();
  const tema = useTema();
  const { bottom } = useSafeAreaInsets();
  return (
    <Tabs screenOptions={{
      headerShown: false,
      animation: azalt ? 'none' : 'fade',
      sceneStyle: { backgroundColor: tema.zemin },
      tabBarActiveTintColor: tema.vurgu,
      tabBarInactiveTintColor: tema.ikincilMetin,
      tabBarStyle: {
        backgroundColor: tema.yuzey, borderTopColor: tema.kenar,
        // iOS'ta ev çubuğu alanı (bottom) zaten boşluk bırakır; Android'deki ek pay sekmeyi gereksiz uzatır.
        height: (Platform.OS === 'ios' ? 56 : 65) + bottom, paddingTop: 7,
        paddingBottom: Platform.OS === 'ios' ? bottom : Math.max(6, bottom),
      },
      tabBarItemStyle: { paddingHorizontal: 3 },
      tabBarLabelStyle: { fontSize: 12, fontWeight: '700', paddingBottom: 3 },
      tabBarHideOnKeyboard: true,
    }}>
      {sekmeler.map(([name, title, simge]) => (
        <Tabs.Screen key={name} name={name} options={{
          title,
          tabBarIcon: ({ focused }) => (
            <View style={[styles.simge, { backgroundColor: focused ? tema.vurguYumusak : 'transparent' }]}>
              <Isaret ad={simge} renk={focused ? tema.vurgu : tema.ikincilMetin} boyut={21} />
            </View>
          ),
        }} />
      ))}
    </Tabs>
  );
}

const styles = StyleSheet.create({
  simge: { width: 54, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
});
