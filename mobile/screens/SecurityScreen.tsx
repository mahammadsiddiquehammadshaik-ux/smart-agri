import React, { useCallback, useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { Bell, Camera, ShieldAlert, Volume2 } from 'lucide-react-native';
import { Colors } from '../theme/colors';
import { api } from '../services/api';
import { GlassCard, SimBadge, StatusPill } from '../components/GlassCard';

export const SecurityScreen: React.FC = () => {
  const [sec, setSec] = useState<any>(null);
  const [notifs, setNotifs] = useState<any[]>([]);

  const load = useCallback(async () => {
    try {
      const [s, n] = await Promise.all([api.getSecurity(), api.getNotifications()]);
      setSec(s);
      setNotifs(n.notifications || []);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleDeterrent = async () => {
    try {
      const res = await api.toggleDeterrent();
      await load();
      Alert.alert('Non-Harmful Deterrent', `State: ${res.state} (Simulated)`);
    } catch (e: any) {
      Alert.alert('Error', e.message);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.headerRow}>
        <Text style={styles.title}>Farm Security</Text>
        <SimBadge />
      </View>

      <GlassCard>
        <View style={styles.rowBetween}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Camera color={Colors.emeraldBright} size={20} />
            <Text style={styles.cardTitle}>Wildlife & Perimeter Intelligence</Text>
          </View>
          <StatusPill
            label={sec?.deterrent_device?.state?.toUpperCase() || 'ARMED'}
            tone={sec?.deterrent_device?.state === 'alert_active' ? 'amber' : 'emerald'}
          />
        </View>
        <Text style={styles.note}>{sec?.camera_note}</Text>

        <View style={styles.btnRow}>
          <TouchableOpacity style={styles.actionBtn} onPress={handleDeterrent}>
            <Volume2 color="#04120A" size={16} />
            <Text style={styles.actionText}>Toggle Non-Harmful Alert</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.simBtn}
            onPress={async () => {
              await api.triggerSimEvent('snake_detection');
              load();
            }}
          >
            <Text style={styles.simText}>Sim Snake</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.simBtn}
            onPress={async () => {
              await api.triggerSimEvent('rat_detection');
              load();
            }}
          >
            <Text style={styles.simText}>Sim Rat</Text>
          </TouchableOpacity>
        </View>
      </GlassCard>

      <GlassCard>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <ShieldAlert color={Colors.amber} size={18} />
          <Text style={styles.cardTitle}>Security Detection History</Text>
        </View>
        {(sec?.events || []).length === 0 ? (
          <Text style={styles.muted}>No wildlife or perimeter intrusion events detected.</Text>
        ) : (
          (sec?.events || []).map((ev: any) => (
            <View key={ev.id} style={styles.eventItem}>
              <View style={styles.rowBetween}>
                <StatusPill
                  label={ev.event_type.replace('_', ' ').toUpperCase()}
                  tone={ev.event_type.includes('snake') ? 'red' : 'amber'}
                />
                <Text style={styles.muted}>{new Date(ev.detected_at).toLocaleTimeString()}</Text>
              </View>
              <Text style={styles.eventMeta}>
                Confidence: {Math.round(ev.confidence * 100)}% • Source: {ev.detection_source}
              </Text>
              <Text style={styles.muted}>{ev.notes}</Text>
            </View>
          ))
        )}
      </GlassCard>

      <GlassCard>
        <View style={styles.rowBetween}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Bell color={Colors.sky} size={18} />
            <Text style={styles.cardTitle}>Farm Notifications</Text>
          </View>
          <TouchableOpacity
            onPress={async () => {
              await api.markNotificationsRead();
              load();
            }}
          >
            <Text style={{ color: Colors.emeraldBright, fontSize: 12, fontWeight: '700' }}>Mark All Read</Text>
          </TouchableOpacity>
        </View>
        <View style={{ marginTop: 10 }}>
          {notifs.length === 0 ? (
            <Text style={styles.muted}>No notifications yet.</Text>
          ) : (
            notifs.slice(0, 10).map((n) => (
              <View key={n.id} style={[styles.notifItem, !n.is_read && styles.notifUnread]}>
                <Text style={styles.notifTitle}>{n.title}</Text>
                <Text style={styles.muted}>{n.message}</Text>
              </View>
            ))
          )}
        </View>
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
  note: { color: Colors.textSecondary, fontSize: 12, marginTop: 8, lineHeight: 17 },
  muted: { color: Colors.textSecondary, fontSize: 12, marginTop: 2 },
  btnRow: { flexDirection: 'row', gap: 8, marginTop: 12 },
  actionBtn: {
    flex: 1,
    backgroundColor: Colors.emeraldBright,
    borderRadius: 10,
    paddingVertical: 10,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    gap: 6,
  },
  actionText: { color: '#04120A', fontWeight: '800', fontSize: 12 },
  simBtn: { backgroundColor: Colors.bgCardLight, borderRadius: 10, paddingHorizontal: 12, justifyContent: 'center', borderWidth: 1, borderColor: Colors.borderGlass },
  simText: { color: Colors.textPrimary, fontSize: 12, fontWeight: '700' },
  eventItem: { backgroundColor: Colors.bgCardLight, borderRadius: 12, padding: 10, marginBottom: 8 },
  eventMeta: { color: Colors.textPrimary, fontSize: 12, fontWeight: '600', marginTop: 6 },
  notifItem: { padding: 10, borderRadius: 10, backgroundColor: Colors.bgCardLight, marginBottom: 8 },
  notifUnread: { borderLeftWidth: 3, borderLeftColor: Colors.emeraldBright },
  notifTitle: { color: Colors.textPrimary, fontSize: 13, fontWeight: '700' },
});
