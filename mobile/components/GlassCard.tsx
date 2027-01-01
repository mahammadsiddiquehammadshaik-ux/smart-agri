import React from 'react';
import { StyleSheet, Text, View, ViewStyle } from 'react-native';
import { Colors } from '../theme/colors';

export const GlassCard: React.FC<{ children: React.ReactNode; style?: ViewStyle }> = ({
  children,
  style,
}) => <View style={[styles.card, style]}>{children}</View>;

export const SimBadge: React.FC<{ label?: string }> = ({ label = 'SIMULATED' }) => (
  <View style={styles.simBadge}>
    <Text style={styles.simText}>{label}</Text>
  </View>
);

export const StatusPill: React.FC<{
  label: string;
  tone?: 'emerald' | 'amber' | 'red' | 'sky';
}> = ({ label, tone = 'emerald' }) => {
  const palette = {
    emerald: { bg: Colors.emeraldMuted, fg: Colors.emeraldBright },
    amber: { bg: Colors.amberMuted, fg: Colors.amber },
    red: { bg: Colors.redMuted, fg: Colors.red },
    sky: { bg: Colors.skyMuted, fg: Colors.sky },
  }[tone];

  return (
    <View style={[styles.pill, { backgroundColor: palette.bg }]}>
      <Text style={[styles.pillText, { color: palette.fg }]}>{label}</Text>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: Colors.bgCard,
    borderRadius: 18,
    borderWidth: 1,
    borderColor: Colors.borderGlass,
    padding: 16,
    marginBottom: 12,
  },
  simBadge: {
    backgroundColor: Colors.amberMuted,
    borderColor: 'rgba(245, 158, 11, 0.35)',
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 7,
    paddingVertical: 2,
    alignSelf: 'flex-start',
  },
  simText: {
    color: Colors.amber,
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.6,
  },
  pill: {
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 4,
    alignSelf: 'flex-start',
  },
  pillText: {
    fontSize: 11,
    fontWeight: '700',
  },
});
