import React from 'react';
import { StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { ShieldCheck, Cpu, Sprout } from 'lucide-react-native';
import { SmartAgriLogo } from '../components/SmartAgriLogo';
import { Colors } from '../theme/colors';
import { GlassCard, SimBadge } from '../components/GlassCard';

export const OnboardingScreen: React.FC<{ onContinue: () => void }> = ({ onContinue }) => {
  return (
    <View style={styles.container}>
      <View style={styles.hero}>
        <SmartAgriLogo size={88} />
        <Text style={styles.brand}>SMART AGRI</Text>
        <Text style={styles.tagline}>Monitor. Think. Decide. Act.</Text>
        <Text style={styles.sub}>Autonomous Agriculture Intelligence System</Text>
        <View style={{ marginTop: 10 }}>
          <SimBadge label="VIRTUAL FARM SIMULATION READY" />
        </View>
      </View>

      <View style={styles.features}>
        <GlassCard style={styles.featureCard}>
          <Cpu color={Colors.emeraldBright} size={22} />
          <View style={{ flex: 1 }}>
            <Text style={styles.featTitle}>7-Step Autonomous AI Engine</Text>
            <Text style={styles.featDesc}>
              Observe, Analyse, Decide, Validate, Execute, Verify, and Report every field action.
            </Text>
          </View>
        </GlassCard>

        <GlassCard style={styles.featureCard}>
          <Sprout color={Colors.emeraldBright} size={22} />
          <View style={{ flex: 1 }}>
            <Text style={styles.featTitle}>Crop-Specific Precision</Text>
            <Text style={styles.featDesc}>
              Independent moisture targets for Paddy, Tomato, and Cotton with rainfall-aware irrigation.
            </Text>
          </View>
        </GlassCard>

        <GlassCard style={styles.featureCard}>
          <ShieldCheck color={Colors.emeraldBright} size={22} />
          <View style={{ flex: 1 }}>
            <Text style={styles.featTitle}>Non-Bypassable Safety Guardrails</Text>
            <Text style={styles.featDesc}>
              Sensor fault detection, battery & water-tank limits, and instant Emergency Stop.
            </Text>
          </View>
        </GlassCard>
      </View>

      <TouchableOpacity style={styles.cta} onPress={onContinue}>
        <Text style={styles.ctaText}>Enter Command Centre</Text>
      </TouchableOpacity>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.bgDeep,
    padding: 24,
    justifyContent: 'space-between',
  },
  hero: {
    alignItems: 'center',
    marginTop: 44,
  },
  brand: {
    color: Colors.textPrimary,
    fontSize: 30,
    fontWeight: '800',
    letterSpacing: 2,
    marginTop: 16,
  },
  tagline: {
    color: Colors.emeraldBright,
    fontSize: 15,
    fontWeight: '700',
    marginTop: 6,
  },
  sub: {
    color: Colors.textSecondary,
    fontSize: 13,
    marginTop: 4,
    textAlign: 'center',
  },
  features: {
    marginVertical: 16,
  },
  featureCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
  },
  featTitle: {
    color: Colors.textPrimary,
    fontSize: 14,
    fontWeight: '700',
  },
  featDesc: {
    color: Colors.textSecondary,
    fontSize: 12,
    marginTop: 2,
    lineHeight: 17,
  },
  cta: {
    backgroundColor: Colors.emerald,
    borderRadius: 16,
    paddingVertical: 16,
    alignItems: 'center',
    marginBottom: 16,
  },
  ctaText: {
    color: '#04120A',
    fontSize: 16,
    fontWeight: '800',
    letterSpacing: 0.4,
  },
});
