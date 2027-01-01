import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { AlertOctagon, Cpu, Play, Power, Sliders } from 'lucide-react-native';
import { Colors } from '../theme/colors';
import { api } from '../services/api';
import { GlassCard, SimBadge, StatusPill } from '../components/GlassCard';

const SIM_EVENTS = [
  { key: 'dry_soil', label: 'Dry Soil (24%)' },
  { key: 'normal_soil', label: 'Normal Soil' },
  { key: 'rainfall', label: 'Heavy Rain' },
  { key: 'clear_weather', label: 'Clear Weather' },
  { key: 'low_battery', label: 'Low Battery (16%)' },
  { key: 'restore_solar', label: 'Restore Solar' },
  { key: 'rat_detection', label: 'Rat Detected' },
  { key: 'snake_detection', label: 'Snake Detected' },
  { key: 'sensor_fault', label: 'Sensor Fault' },
  { key: 'device_disconnection', label: 'Device Offline' },
  { key: 'device_reconnection', label: 'Reconnect All' },
  { key: 'irrigation_activation', label: 'Start Irrigation' },
  { key: 'irrigation_completion', label: 'Stop Irrigation' },
];

export const AIControlScreen: React.FC = () => {
  const [dash, setDash] = useState<any>(null);
  const [decisions, setDecisions] = useState<any[]>([]);
  const [rules, setRules] = useState<any[]>([]);
  const [simStatus, setSimStatus] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [d, dec, r, s] = await Promise.all([
        api.getDashboard(),
        api.getAiDecisions(),
        api.getRules(),
        api.getSimulatorStatus(),
      ]);
      setDash(d);
      setDecisions(dec.decisions || []);
      setRules(r.rules || []);
      setSimStatus(s);
    } catch {
      // handled gracefully
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const runAction = async (fn: () => Promise<any>, successMsg?: string) => {
    setBusy(true);
    try {
      const res = await fn();
      await load();
      if (successMsg) Alert.alert('SMART AGRI', successMsg);
      else if (res?.simulation?.message) Alert.alert('Simulator', res.simulation.message);
    } catch (e: any) {
      Alert.alert('Safety / Action Notice', e.message);
    } finally {
      setBusy(false);
    }
  };

  const farm = dash?.farm;

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.headerRow}>
        <Text style={styles.title}>Central AI Control</Text>
        <SimBadge />
      </View>

      {/* Master Controls */}
      <GlassCard>
        <View style={styles.rowBetween}>
          <View>
            <Text style={styles.cardTitle}>Autonomous Decision Engine</Text>
            <Text style={styles.muted}>7-Step Loop: Observe → Analyse → Decide → Validate → Execute → Verify → Report</Text>
          </View>
        </View>

        <View style={styles.btnRow}>
          <TouchableOpacity
            style={[styles.btn, styles.btnPrimary]}
            disabled={busy}
            onPress={() => runAction(() => api.runAiCycle(), 'AI 7-Step Evaluation Cycle Completed.')}
          >
            <Play color="#04120A" size={16} />
            <Text style={styles.btnPrimaryText}>Run AI Cycle</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={[styles.btn, farm?.autonomous_mode ? styles.btnOutline : styles.btnAmber]}
            disabled={busy}
            onPress={() => runAction(() => api.toggleAutonomous())}
          >
            <Power color={Colors.textPrimary} size={16} />
            <Text style={styles.btnText}>{farm?.autonomous_mode ? 'Pause AI' : 'Resume AI'}</Text>
          </TouchableOpacity>
        </View>

        <TouchableOpacity
          style={[styles.emergencyBtn, farm?.emergency_stop && styles.emergencyActive]}
          disabled={busy}
          onPress={() => runAction(() => api.toggleEmergencyStop())}
        >
          <AlertOctagon color="#FFFFFF" size={18} />
          <Text style={styles.emergencyText}>
            {farm?.emergency_stop ? 'RELEASE EMERGENCY STOP' : 'ACTIVATE EMERGENCY STOP'}
          </Text>
        </TouchableOpacity>
      </GlassCard>

      {/* Virtual Farm Simulator Panel */}
      <GlassCard>
        <View style={[styles.rowBetween, { marginBottom: 8 }]}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Sliders color={Colors.amber} size={18} />
            <Text style={styles.cardTitle}>Virtual Farm Simulator</Text>
          </View>
          <Text style={styles.muted}>Speed: {simStatus?.speed ?? 1}x</Text>
        </View>

        <View style={styles.speedRow}>
          {[1, 2, 5, 10].map((spd) => (
            <TouchableOpacity
              key={spd}
              style={[styles.speedChip, simStatus?.speed === spd && styles.speedChipActive]}
              onPress={() => runAction(() => api.setSimulatorSpeed(spd))}
            >
              <Text style={styles.speedText}>{spd}x</Text>
            </TouchableOpacity>
          ))}
        </View>

        <View style={styles.simGrid}>
          {SIM_EVENTS.map((ev) => (
            <TouchableOpacity
              key={ev.key}
              style={styles.simBtn}
              disabled={busy}
              onPress={() => runAction(() => api.triggerSimEvent(ev.key))}
            >
              <Text style={styles.simBtnText}>{ev.label}</Text>
            </TouchableOpacity>
          ))}
        </View>
        {busy && <ActivityIndicator color={Colors.emeraldBright} style={{ marginTop: 8 }} />}
      </GlassCard>

      {/* Automation Rules */}
      <GlassCard>
        <Text style={[styles.cardTitle, { marginBottom: 8 }]}>Active Automation Rules</Text>
        {rules.map((r) => (
          <View key={r.id} style={styles.ruleItem}>
            <View style={styles.rowBetween}>
              <Text style={styles.ruleName}>{r.name}</Text>
              <StatusPill label={r.enabled ? 'ENABLED' : 'OFF'} tone={r.enabled ? 'emerald' : 'amber'} />
            </View>
            <Text style={styles.muted}>
              Module: {r.module} • Cooldown: {r.cooldown_seconds}s • Hysteresis: {r.hysteresis_pct}%
            </Text>
          </View>
        ))}
      </GlassCard>

      {/* Full 7-Step Decision Log */}
      <GlassCard>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <Cpu color={Colors.emeraldBright} size={18} />
          <Text style={styles.cardTitle}>AI Decision History (7-Step Trace)</Text>
        </View>
        {decisions.slice(0, 6).map((d) => (
          <View key={d.id} style={styles.decisionBox}>
            <View style={styles.rowBetween}>
              <StatusPill
                label={d.outcome.toUpperCase()}
                tone={d.outcome === 'executed' ? 'emerald' : d.outcome === 'blocked_safety' ? 'red' : 'sky'}
              />
              <Text style={styles.muted}>{new Date(d.created_at).toLocaleTimeString()}</Text>
            </View>
            <Text style={styles.step}>1. OBSERVE: {d.step_observe}</Text>
            <Text style={styles.step}>2. ANALYSE: {d.step_analyse}</Text>
            <Text style={styles.step}>3. DECIDE: {d.step_decide}</Text>
            <Text style={styles.step}>4. VALIDATE: {d.step_validate}</Text>
            <Text style={styles.step}>5. EXECUTE: {d.step_execute}</Text>
            <Text style={styles.step}>6. VERIFY: {d.step_verify}</Text>
            <Text style={styles.step}>7. REPORT: {d.step_report}</Text>
          </View>
        ))}
      </GlassCard>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgDeep },
  content: { padding: 16, paddingBottom: 100 },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, marginTop: 6 },
  title: { color: Colors.textPrimary, fontSize: 22, fontWeight: '800' },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  cardTitle: { color: Colors.textPrimary, fontSize: 15, fontWeight: '700' },
  muted: { color: Colors.textSecondary, fontSize: 12, marginTop: 2 },
  btnRow: { flexDirection: 'row', gap: 10, marginTop: 12 },
  btn: { flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6, paddingVertical: 12, borderRadius: 12 },
  btnPrimary: { backgroundColor: Colors.emeraldBright },
  btnPrimaryText: { color: '#04120A', fontWeight: '800', fontSize: 13 },
  btnOutline: { backgroundColor: Colors.bgCardLight, borderWidth: 1, borderColor: Colors.borderGlass },
  btnAmber: { backgroundColor: Colors.amberMuted, borderWidth: 1, borderColor: Colors.amber },
  btnText: { color: Colors.textPrimary, fontWeight: '700', fontSize: 13 },
  emergencyBtn: {
    marginTop: 10,
    backgroundColor: '#991B1B',
    borderRadius: 12,
    paddingVertical: 13,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    gap: 8,
  },
  emergencyActive: { backgroundColor: Colors.red },
  emergencyText: { color: '#FFFFFF', fontWeight: '800', fontSize: 13, letterSpacing: 0.6 },
  speedRow: { flexDirection: 'row', gap: 8, marginBottom: 10 },
  speedChip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 8, backgroundColor: Colors.bgCardLight },
  speedChipActive: { backgroundColor: Colors.emeraldMuted, borderWidth: 1, borderColor: Colors.emeraldBright },
  speedText: { color: Colors.textPrimary, fontSize: 12, fontWeight: '700' },
  simGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  simBtn: {
    backgroundColor: Colors.bgCardLight,
    borderWidth: 1,
    borderColor: Colors.borderGlass,
    borderRadius: 10,
    paddingHorizontal: 10,
    paddingVertical: 8,
  },
  simBtnText: { color: Colors.textPrimary, fontSize: 12, fontWeight: '600' },
  ruleItem: { backgroundColor: Colors.bgCardLight, borderRadius: 10, padding: 10, marginBottom: 8 },
  ruleName: { color: Colors.textPrimary, fontSize: 13, fontWeight: '700' },
  decisionBox: { borderLeftWidth: 2, borderLeftColor: Colors.emerald, paddingLeft: 10, marginBottom: 14 },
  step: { color: Colors.textSecondary, fontSize: 11.5, marginTop: 3, lineHeight: 16 },
});
