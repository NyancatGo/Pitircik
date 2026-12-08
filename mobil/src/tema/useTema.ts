import { useColorScheme } from 'react-native';
import { renkler } from './renkler';

export function useTema() {
  return useColorScheme() === 'light' ? renkler.acik : renkler.koyu;
}
