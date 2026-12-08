import { SymbolView } from 'expo-symbols';
import { Tabs } from 'expo-router';

import { renkler } from '@/src/tema/renkler';

export default function TabLayout() {
  const tema = renkler.koyu;
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: tema.vurgu,
        tabBarInactiveTintColor: tema.ikincilMetin,
        tabBarStyle: { backgroundColor: tema.yuzey, borderTopColor: tema.kenar },
      }}>
      <Tabs.Screen
        name="index"
        options={{
          title: 'Pıtırcık',
          tabBarIcon: ({ color }) => (
            <SymbolView name={{ ios: 'face.smiling', android: 'sentiment_satisfied', web: 'sentiment_satisfied' }} tintColor={color} size={26} />
          ),
        }}
      />
      <Tabs.Screen
        name="baglanti"
        options={{
          title: 'Bağlantı',
          tabBarIcon: ({ color }) => (
            <SymbolView name={{ ios: 'link', android: 'link', web: 'link' }} tintColor={color} size={25} />
          ),
        }}
      />
    </Tabs>
  );
}
