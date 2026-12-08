import { SymbolView } from 'expo-symbols';
import { Tabs } from 'expo-router';
import { Platform } from 'react-native';

import { useTema } from '@/src/tema/useTema';

export default function TabLayout() {
  const tema = useTema();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: tema.vurgu,
        tabBarInactiveTintColor: tema.ikincilMetin,
        tabBarStyle: { backgroundColor: tema.yuzey, borderTopColor: tema.kenar, height: Platform.OS === 'ios' ? 86 : 68, paddingBottom: Platform.OS === 'ios' ? 24 : 8, paddingTop: 6 },
        tabBarLabelStyle: { fontSize: 11 },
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
        name="sohbet"
        options={{
          title: 'Sohbet',
          tabBarIcon: ({ color }) => (
            <SymbolView name={{ ios: 'bubble.left.and.bubble.right', android: 'chat', web: 'chat' }} tintColor={color} size={25} />
          ),
        }}
      />
      <Tabs.Screen
        name="asistan"
        options={{
          title: 'Asistan',
          tabBarIcon: ({ color }) => (
            <SymbolView name={{ ios: 'checklist', android: 'checklist', web: 'checklist' }} tintColor={color} size={25} />
          ),
        }}
      />
      <Tabs.Screen
        name="ayarlar"
        options={{
          title: 'Ayarlar',
          tabBarIcon: ({ color }) => (
            <SymbolView name={{ ios: 'gearshape', android: 'settings', web: 'settings' }} tintColor={color} size={25} />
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
