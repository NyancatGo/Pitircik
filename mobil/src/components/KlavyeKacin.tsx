import { KeyboardAvoidingView, StyleSheet, type StyleProp, type ViewStyle } from 'react-native';

/**
 * Klavye açılınca içeriği klavyenin üstüne iter.
 * Android 15+ (ve Expo'nun zorunlu kenardan kenara çizimi) pencereyi klavye için küçültmez;
 * eskiden Android'de davranış verilmediği için sohbet kutusu klavyenin altında kalabiliyordu.
 * Bu yüzden iki platformda da 'padding' kullanılır.
 */
export function KlavyeKacin({ style, children }: { style?: StyleProp<ViewStyle>; children: React.ReactNode }) {
  return (
    <KeyboardAvoidingView style={[styles.esnek, style]} behavior="padding">
      {children}
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({ esnek: { flex: 1 } });
