import React, { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import {
  BatteryCharging,
  CloudRain,
  Cpu,
  Droplets,
  Plane,
  ShieldAlert,
  Sprout,
  Thermometer,
} from 'lucide-react-native';
import { Colors } from '../theme/colors';
import { LanguageCode, Translations } from '../theme/i18n';
import { api, WS_URL } from '../services/api';
import { GlassCard, SimBadge, StatusPill } from '../components/GlassCard';
import { SmartAgriLogo } from '../components/SmartAgriLogo';
import { MiniLineChart } from '../components/MiniLineChart';

export const HomeScreen: React.FC<{ language: LanguageCode }> = ({ language }) => {
  const t = Translations[language];
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setError(null);
      const res = await api.getDashboard();
      setData(res);
    } catch (e: any) {
      setError(e.message || 'Unable to reach SMART AGRI backend');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
    const timer = setInterval(load, 10000);
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(WS_URL);
      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg?.type === 'live_update') {
            load();
          }
        } catch {
          // ignore malformed WS frames
        }
      };
    } catch {
      // fallback to interval polling when WebSocket is unavailable
    }
    return () => {
      clearInterval(timer);
      if (ws) ws.close();
    };
  }, [load]);

  if (loading && !data) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={Colors.emeraldBright} size="large" />
        <Text style={styles.mutedText}>Connecting to SMART AGRI Command Centre...</Text>
      </View>
    );
  }

  if (error && !data) {
    return (
      <View style={styles.center}>
        <Text style={[styles.mutedText, { color: Colors.red, marginBottom: 12 }]}>{error}</Text>
        <TouchableOpacity style={styles.retryBtn} onPress={load}>
          <Text style={styles.retryText}>Retry Connection</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const farm = data?.farm;
  const energy = data?.energy;
  const weather = data?.weather;
  const zones = data?.zones || [];
  const zoneMoistures = zones.map((z: any) => Number(z.soil_moisture || 0));

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} tintColor={Colors.emeraldBright} />}
    >
      {/* Top Header */}
      <View style={styles.topBar}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <SmartAgriLogo size={38} />
          <View>
            <Text style={styles.brandTitle}>{t.appName}</Text>
            <Text style={styles.farmSubtitle}>{farm?.name} • {farm?.location}</Text>
          </View>
        </View>
        <SimBadge label={t.simulatedBadge} />
      </View>

      {/* Health & AI Status Hero Card */}
      <GlassCard>
        <View style={styles.rowBetween}>
          <View>
            <Text style={styles.cardLabel}>{t.healthScore}</Text>
            <Text style={styles.heroScore}>{data?.health_score ?? '--'}<Text style={styles.heroUnit}> / 100</Text></Text>
          </View>
          <View style={{ alignItems: 'flex-end', gap: 6 }}>
            <StatusPill
              label={farm?.emergency_stop ? 'EMERGENCY STOP' : farm?.autonomous_mode ? 'AI AUTONOMOUS' : 'AI PAUSED'}
              tone={farm?.emergency_stop ? 'red' : farm?.autonomous_mode ? 'emerald' : 'amber'}
            />
            <Text style={styles.mutedSmall}>
              Water Tank: {farm?.water_tank_liters}L / {farm?.water_tank_capacity_liters}L
            </Text>
          </View>
        </View>
      </GlassCard>

      {/* KPI Grid */}
      <View style={styles.grid}>
        <GlassCard style={styles.gridCard}>
          <View style={styles.kpiHead}>
            <Droplets color={Colors.emeraldBright} size={18} />
            <Text style={styles.kpiLabel}>{t.soilMoisture}</Text>
          </View>
          <Text style={styles.kpiValue}>{data?.avg_soil_moisture}%</Text>
          <Text style={styles.mutedSmall}>Active Irrigations: {data?.active_irrigations}</Text>
        </GlassCard>

        <GlassCard style={styles.gridCard}>
          <View style={styles.kpiHead}>
            <Thermometer color={Colors.amber} size={18} />
            <Text style={styles.kpiLabel}>Soil Temp</Text>
          </View>
          <Text style={styles.kpiValue}>{data?.avg_soil_temperature}°C</Text>
          <Text style={styles.mutedSmall}>pH/EC: {zones.find((z: any) => z.fertility_supported)?.soil_ph ?? 'N/A'} pH</Text>
        </GlassCard>

        <GlassCard style={styles.gridCard}>
          <View style={styles.kpiHead}>
            <BatteryCharging color={Colors.emeraldBright} size={18} />
            <Text style={styles.kpiLabel}>{t.battery}</Text>
          </View>
          <Text style={styles.kpiValue}>{energy?.battery_pct}%</Text>
          <Text style={styles.mutedSmall}>
            {energy?.solar_charging ? `Solar +${energy?.solar_watts}W` : 'Solar Paused'}
          </Text>
        </GlassCard>

        <GlassCard style={styles.gridCard}>
          <View style={styles.kpiHead}>
            <CloudRain color={Colors.sky} size={18} />
            <Text style={styles.kpiLabel}>{t.weather}</Text>
          </View>
          <Text style={styles.kpiValue}>{weather?.temperature_c}°C</Text>
          <Text style={styles.mutedSmall}>
            {weather?.condition} ({weather?.rain_probability_pct}% rain)
          </Text>
        </GlassCard>
      </View>

      {/* Drone & Security Quick Status */}
      <View style={styles.grid}>
        <GlassCard style={styles.gridCard}>
          <View style={styles.kpiHead}>
            <Plane color={Colors.sky} size={18} />
            <Text style={styles.kpiLabel}>Drone</Text>
          </View>
          <Text style={styles.kpiSubVal}>{data?.drone?.status?.toUpperCase()}</Text>
          <Text style={styles.mutedSmall}>{data?.drone?.state} (Sim)</Text>
        </GlassCard>

        <GlassCard style={styles.gridCard}>
          <View style={styles.kpiHead}>
            <ShieldAlert color={(data?.security_alerts?.length || 0) > 0 ? Colors.amber : Colors.emeraldBright} size={18} />
            <Text style={styles.kpiLabel}>Security</Text>
          </View>
          <Text style={styles.kpiSubVal}>{data?.security_alerts?.length || 0} Alerts</Text>
          <Text style={styles.mutedSmall}>Unread Notifs: {data?.unread_notifications}</Text>
        </GlassCard>
      </View>

      {/* Zone Moisture Snapshot Chart */}
      <GlassCard>
        <View style={[styles.rowBetween, { marginBottom: 8 }]}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Sprout color={Colors.emeraldBright} size={18} />
            <Text style={styles.sectionTitle}>Crop Zones & Moisture</Text>
          </View>
          <SimBadge />
        </View>
        <MiniLineChart values={zoneMoistures} unit="%" />
        <View style={{ marginTop: 10, gap: 8 }}>
          {zones.map((z: any) => (
            <View key={z.id} style={styles.zoneRow}>
              <View>
                <Text style={styles.zoneName}>{z.name}</Text>
                <Text style={styles.mutedSmall}>
                  {z.crop?.name} ({z.crop?.growth_stage}) • {z.device_state}
                </Text>
              </View>
              <StatusPill
                label={z.moisture_valid ? `${z.soil_moisture}%` : 'FAULT'}
                tone={!z.moisture_valid ? 'red' : z.soil_moisture < (z.crop?.min_moisture_pct || 40) ? 'amber' : 'emerald'}
              />
            </View>
          ))}
        </View>
      </GlassCard>

      {/* Live AI Activity Timeline */}
      <GlassCard>
        <View style={[styles.rowBetween, { marginBottom: 10 }]}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Cpu color={Colors.emeraldBright} size={18} />
            <Text style={styles.sectionTitle}>{t.recentAi}</Text>
          </View>
          <SimBadge />
        </View>
        {(data?.recent_ai_activities || []).length === 0 ? (
          <Text style={styles.mutedText}>No AI decisions logged yet. Trigger an AI cycle in AI Control.</Text>
        ) : (
          (data?.recent_ai_activities || []).slice(0, 4).map((item: any) => (
            <View key={item.id} style={styles.timelineItem}>
              <View style={styles.rowBetween}>
                <StatusPill
                  label={item.outcome.toUpperCase()}
                  tone={item.outcome === 'executed' ? 'emerald' : item.outcome === 'blocked_safety' ? 'red' : 'sky'}
                />
                <Text style={styles.mutedSmall}>{new Date(item.created_at).toLocaleTimeString()}</Text>
              </View>
              <Text style={styles.timelineText}>1. {item.step_observe}</Text>
              <Text style={styles.timelineText}>2. {item.step_analyse}</Text>
              <Text style={styles.timelineText}>3. {item.step_decide}</Text>
              <Text style={styles.timelineText}>4. {item.step_validate}</Text>
              <Text style={styles.timelineText}>5. {item.step_execute}</Text>
            </View>
          ))
        )}
      </GlassCard>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgDeep },
  content: { padding: 16, paddingBottom: 100 },
  center: { flex: 1, backgroundColor: Colors.bgDeep, justifyContent: 'center', alignItems: 'center', padding: 24 },
  topBar: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, marginTop: 6 },
  brandTitle: { color: Colors.textPrimary, fontSize: 18, fontWeight: '800', letterSpacing: 1 },
  farmSubtitle: { color: Colors.textSecondary, fontSize: 12 },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  cardLabel: { color: Colors.textSecondary, fontSize: 12, fontWeight: '600' },
  heroScore: { color: Colors.emeraldBright, fontSize: 34, fontWeight: '800', marginTop: 2 },
  heroUnit: { color: Colors.textMuted, fontSize: 16, fontWeight: '600' },
  grid: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between' },
  gridCard: { width: '48.5%' },
  kpiHead: { flexDirection: 'row', alignItems: 'center', gap: 6, marginBottom: 6 },
  kpiLabel: { color: Colors.textSecondary, fontSize: 12, fontWeight: '600' },
  kpiValue: { color: Colors.textPrimary, fontSize: 24, fontWeight: '800' },
  kpiSubVal: { color: Colors.textPrimary, fontSize: 17, fontWeight: '700' },
  mutedText: { color: Colors.textSecondary, fontSize: 13 },
  mutedSmall: { color: Colors.textMuted, fontSize: 11, marginTop: 2 },
  sectionTitle: { color: Colors.textPrimary, fontSize: 15, fontWeight: '700' },
  zoneRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: Colors.bgCardLight,
    padding: 10,
    borderRadius: 12,
  },
  zoneName: { color: Colors.textPrimary, fontSize: 13, fontWeight: '700' },
  timelineItem: {
    borderLeftWidth: 2,
    borderLeftColor: Colors.emerald,
    paddingLeft: 10,
    marginBottom: 12,
  },
  timelineText: { color: Colors.textSecondary, fontSize: 12, marginTop: 3, lineHeight: 17 },
  retryBtn: { backgroundColor: Colors.emerald, paddingHorizontal: 18, paddingVertical: 10, borderRadius: 10 },
  retryText: { color: '#04120A', fontWeight: '700' },
});
