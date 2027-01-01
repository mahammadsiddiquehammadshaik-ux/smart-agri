import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import {
  BatteryCharging,
  CloudRain,
  Droplets,
  Plane,
  Plus,
  Sprout,
  Sun,
} from 'lucide-react-native';
import { Colors } from '../theme/colors';
import { api } from '../services/api';
import { GlassCard, SimBadge, StatusPill } from '../components/GlassCard';
import { MiniLineChart } from '../components/MiniLineChart';

type SubTab = 'soil' | 'irrigation' | 'drone' | 'energy' | 'weather' | 'crops';

export const FarmModulesScreen: React.FC = () => {
  const [tab, setTab] = useState<SubTab>('soil');
  const [soil, setSoil] = useState<any>(null);
  const [irrigation, setIrrigation] = useState<any>(null);
  const [drone, setDrone] = useState<any>(null);
  const [energy, setEnergy] = useState<any>(null);
  const [weather, setWeather] = useState<any>(null);
  const [crops, setCrops] = useState<any>(null);
  const [humanAuth, setHumanAuth] = useState(true);
  const [cropModal, setCropModal] = useState(false);
  const [newCropName, setNewCropName] = useState('');
  const [newCropVariety, setNewCropVariety] = useState('');

  const load = useCallback(async () => {
    try {
      const [s, i, d, e, w, c] = await Promise.all([
        api.getSoil(),
        api.getIrrigation(),
        api.getDrone(),
        api.getEnergy(),
        api.getWeather(),
        api.getCrops(),
      ]);
      setSoil(s);
      setIrrigation(i);
      setDrone(d);
      setEnergy(e);
      setWeather(w);
      setCrops(c);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleIrrigation = async (zoneId: string, action: 'start' | 'stop', sysType: 'drip' | 'sprinkler') => {
    try {
      await api.controlIrrigation(zoneId, action, sysType);
      await load();
    } catch (e: any) {
      Alert.alert('Irrigation Safety Interlock', e.message);
    }
  };

  const handleLaunchDrone = async (missionType: 'field_mapping' | 'crop_inspection') => {
    try {
      const res = await api.launchDroneMission(
        missionType === 'field_mapping' ? 'Field Mapping Survey' : 'Crop Health Inspection',
        missionType,
        humanAuth
      );
      await load();
      Alert.alert('Drone Mission Complete (Simulated)', res.findings_summary);
    } catch (e: any) {
      Alert.alert('Aviation Compliance Block', e.message);
    }
  };

  const handleAddCrop = async () => {
    if (!newCropName.trim() || !crops?.zones?.[0]) return;
    try {
      await api.addCrop({
        zone_id: crops.zones[0].id,
        name: newCropName.trim(),
        variety: newCropVariety.trim() || 'Standard Hybrid',
        area_acres: 1.0,
        planting_date: new Date().toISOString().slice(0, 10),
        growth_stage: 'Seedling',
        min_moisture_pct: 40,
        target_moisture_pct: 60,
        max_moisture_pct: 80,
        preferred_irrigation: 'drip',
      });
      setNewCropName('');
      setNewCropVariety('');
      setCropModal(false);
      await load();
    } catch (e: any) {
      Alert.alert('Error', e.message);
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.headerRow}>
        <Text style={styles.title}>Farm Modules</Text>
        <SimBadge />
      </View>

      {/* Sub-navigation pills */}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginBottom: 14 }}>
        {(
          [
            ['soil', 'Soil'],
            ['irrigation', 'Irrigation'],
            ['drone', 'Drone'],
            ['energy', 'Solar & Battery'],
            ['weather', 'Weather'],
            ['crops', 'Crops'],
          ] as [SubTab, string][]
        ).map(([k, label]) => (
          <TouchableOpacity
            key={k}
            style={[styles.tabPill, tab === k && styles.tabPillActive]}
            onPress={() => setTab(k)}
          >
            <Text style={[styles.tabText, tab === k && styles.tabTextActive]}>{label}</Text>
          </TouchableOpacity>
        ))}
      </ScrollView>

      {tab === 'soil' && (
        <View>
          {(soil?.zones || []).map((z: any) => (
            <GlassCard key={z.zone_id}>
              <View style={styles.rowBetween}>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
                  <Droplets color={Colors.emeraldBright} size={18} />
                  <Text style={styles.cardTitle}>{z.zone_name}</Text>
                </View>
                <StatusPill
                  label={z.is_valid ? `${z.current_moisture}%` : 'SENSOR FAULT'}
                  tone={!z.is_valid ? 'red' : z.current_moisture < z.min_moisture_pct ? 'amber' : 'emerald'}
                />
              </View>
              <Text style={styles.muted}>
                Crop: {z.crop_name} • Target: {z.target_moisture_pct}% (Min {z.min_moisture_pct}%)
              </Text>
              <Text style={styles.muted}>{z.fertility_note}</Text>
              {z.fertility_supported && (
                <Text style={styles.highlight}>
                  Soil pH: {z.soil_ph} pH • EC: {z.soil_ec} dS/m
                </Text>
              )}
              <View style={{ marginTop: 10 }}>
                <MiniLineChart values={(z.moisture_history || []).map((h: any) => h.value)} unit="%" />
              </View>
            </GlassCard>
          ))}
        </View>
      )}

      {tab === 'irrigation' && (
        <View>
          <GlassCard>
            <Text style={styles.cardTitle}>Water Tank & Safety Status</Text>
            <Text style={styles.bigNum}>
              {irrigation?.water_tank_liters} L <Text style={styles.muted}>/ {irrigation?.water_tank_capacity_liters} L</Text>
            </Text>
            {irrigation?.emergency_stop && (
              <StatusPill label="EMERGENCY STOP ACTIVE — ALL VALVES LOCKED" tone="red" />
            )}
          </GlassCard>

          {(irrigation?.controllers || []).map((c: any) => {
            const sysType = c.device_type === 'sprinkler_pump' ? 'sprinkler' : 'drip';
            const running = c.state === 'running';
            return (
              <GlassCard key={c.id}>
                <View style={styles.rowBetween}>
                  <View>
                    <Text style={styles.cardTitle}>{c.name}</Text>
                    <Text style={styles.muted}>
                      Type: {sysType.toUpperCase()} • Max Run: {c.max_run_seconds}s • Status: {c.status}
                    </Text>
                  </View>
                  <StatusPill
                    label={c.state.toUpperCase()}
                    tone={c.status !== 'online' ? 'red' : running ? 'emerald' : 'sky'}
                  />
                </View>
                <View style={styles.btnRow}>
                  <TouchableOpacity
                    style={[styles.btn, styles.btnPrimary]}
                    onPress={() => handleIrrigation(c.zone_id, 'start', sysType)}
                  >
                    <Text style={styles.btnPrimaryText}>Start {sysType}</Text>
                  </TouchableOpacity>
                  <TouchableOpacity
                    style={[styles.btn, styles.btnOutline]}
                    onPress={() => handleIrrigation(c.zone_id, 'stop', sysType)}
                  >
                    <Text style={styles.btnText}>Stop</Text>
                  </TouchableOpacity>
                </View>
              </GlassCard>
            );
          })}
        </View>
      )}

      {tab === 'drone' && (
        <View>
          <GlassCard>
            <View style={styles.rowBetween}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
                <Plane color={Colors.sky} size={20} />
                <Text style={styles.cardTitle}>{drone?.drone?.name}</Text>
              </View>
              <StatusPill label={`Battery ${drone?.drone?.battery_pct}%`} tone="emerald" />
            </View>
            <Text style={styles.muted}>{drone?.compliance_notice}</Text>

            <TouchableOpacity
              style={styles.authToggle}
              onPress={() => setHumanAuth(!humanAuth)}
            >
              <Text style={styles.authText}>
                Human Operator Authorization: {humanAuth ? 'GRANTED ✓' : 'REQUIRED ✗'}
              </Text>
            </TouchableOpacity>

            <View style={styles.btnRow}>
              <TouchableOpacity style={[styles.btn, styles.btnPrimary]} onPress={() => handleLaunchDrone('field_mapping')}>
                <Text style={styles.btnPrimaryText}>Field Mapping</Text>
              </TouchableOpacity>
              <TouchableOpacity style={[styles.btn, styles.btnOutline]} onPress={() => handleLaunchDrone('crop_inspection')}>
                <Text style={styles.btnText}>Crop Inspection</Text>
              </TouchableOpacity>
            </View>
          </GlassCard>

          <GlassCard>
            <Text style={[styles.cardTitle, { marginBottom: 8 }]}>Flight Mission History</Text>
            {(drone?.missions || []).map((m: any) => (
              <View key={m.id} style={styles.listItem}>
                <Text style={styles.itemTitle}>{m.mission_name}</Text>
                <Text style={styles.muted}>{m.findings_summary}</Text>
              </View>
            ))}
          </GlassCard>
        </View>
      )}

      {tab === 'energy' && (
        <View>
          <GlassCard>
            <View style={styles.rowBetween}>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
                <BatteryCharging color={Colors.emeraldBright} size={20} />
                <Text style={styles.cardTitle}>Solar & Battery Intelligence</Text>
              </View>
              <StatusPill
                label={energy?.current?.solar_charging ? 'SOLAR CHARGING' : 'BATTERY ONLY'}
                tone={energy?.current?.solar_charging ? 'emerald' : 'amber'}
              />
            </View>
            <Text style={styles.bigNum}>
              {energy?.current?.battery_pct}% <Text style={styles.muted}>({energy?.current?.battery_voltage}V)</Text>
            </Text>
            <Text style={styles.muted}>
              Solar Input: {energy?.current?.solar_watts}W • Load: {energy?.current?.consumption_watts}W
            </Text>
            <Text style={[styles.muted, { marginTop: 6 }]}>{energy?.safety_note}</Text>

            <View style={styles.btnRow}>
              {(['balanced', 'eco_conserve', 'performance'] as const).map((p) => (
                <TouchableOpacity
                  key={p}
                  style={[styles.btn, energy?.power_policy === p ? styles.btnPrimary : styles.btnOutline]}
                  onPress={async () => {
                    await api.setPowerPolicy(p);
                    load();
                  }}
                >
                  <Text style={energy?.power_policy === p ? styles.btnPrimaryText : styles.btnText}>
                    {p.replace('_', ' ')}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
          </GlassCard>
        </View>
      )}

      {tab === 'weather' && (
        <GlassCard>
          <View style={styles.rowBetween}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
              <CloudRain color={Colors.sky} size={20} />
              <Text style={styles.cardTitle}>Weather Intelligence</Text>
            </View>
            <SimBadge label={weather?.is_simulated ? 'SIMULATED WEATHER' : 'LIVE API'} />
          </View>
          <Text style={styles.bigNum}>{weather?.temperature_c}°C</Text>
          <Text style={styles.highlight}>{weather?.condition}</Text>
          <Text style={styles.muted}>Humidity: {weather?.humidity_pct}% • Wind: {weather?.wind_kmh} km/h</Text>
          <Text style={styles.muted}>
            Rain Probability: {weather?.rain_probability_pct}% • Rainfall: {weather?.rainfall_mm} mm
          </Text>
          {weather?.heavy_rain_warning && (
            <View style={{ marginTop: 8 }}>
              <StatusPill label="HEAVY RAINFALL WARNING — IRRIGATION DEFERRED" tone="amber" />
            </View>
          )}
        </GlassCard>
      )}

      {tab === 'crops' && (
        <View>
          <TouchableOpacity style={styles.addBtn} onPress={() => setCropModal(true)}>
            <Plus color="#04120A" size={18} />
            <Text style={styles.btnPrimaryText}>Add Crop to Farm</Text>
          </TouchableOpacity>

          {(crops?.crops || []).map((c: any) => (
            <GlassCard key={c.id}>
              <View style={styles.rowBetween}>
                <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
                  <Sprout color={Colors.emeraldBright} size={18} />
                  <Text style={styles.cardTitle}>{c.name} ({c.variety})</Text>
                </View>
                <StatusPill label={`Health ${c.health_score}%`} tone="emerald" />
              </View>
              <Text style={styles.muted}>
                Zone: {c.zone_name} • Stage: {c.growth_stage} • Area: {c.area_acres} ac
              </Text>
              <Text style={styles.muted}>
                Moisture Range: {c.min_moisture_pct}% – {c.max_moisture_pct}% (Target {c.target_moisture_pct}%) • {c.preferred_irrigation.toUpperCase()}
              </Text>
            </GlassCard>
          ))}
        </View>
      )}

      <Modal visible={cropModal} transparent animationType="fade" onRequestClose={() => setCropModal(false)}>
        <View style={styles.modalBg}>
          <View style={styles.modalCard}>
            <Text style={styles.cardTitle}>Add New Crop</Text>
            <TextInput
              style={styles.input}
              placeholder="Crop Name (e.g. Chilli)"
              placeholderTextColor={Colors.textMuted}
              value={newCropName}
              onChangeText={setNewCropName}
            />
            <TextInput
              style={styles.input}
              placeholder="Variety (e.g. Guntur Teja)"
              placeholderTextColor={Colors.textMuted}
              value={newCropVariety}
              onChangeText={setNewCropVariety}
            />
            <View style={styles.btnRow}>
              <TouchableOpacity style={[styles.btn, styles.btnPrimary]} onPress={handleAddCrop}>
                <Text style={styles.btnPrimaryText}>Save Crop</Text>
              </TouchableOpacity>
              <TouchableOpacity style={[styles.btn, styles.btnOutline]} onPress={() => setCropModal(false)}>
                <Text style={styles.btnText}>Cancel</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgDeep },
  content: { padding: 16, paddingBottom: 100 },
  headerRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, marginTop: 6 },
  title: { color: Colors.textPrimary, fontSize: 22, fontWeight: '800' },
  tabPill: { backgroundColor: Colors.bgCard, paddingHorizontal: 14, paddingVertical: 8, borderRadius: 999, marginRight: 8, borderWidth: 1, borderColor: Colors.borderGlass },
  tabPillActive: { backgroundColor: Colors.emeraldMuted, borderColor: Colors.emeraldBright },
  tabText: { color: Colors.textSecondary, fontSize: 12, fontWeight: '700' },
  tabTextActive: { color: Colors.emeraldBright },
  rowBetween: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  cardTitle: { color: Colors.textPrimary, fontSize: 15, fontWeight: '700' },
  muted: { color: Colors.textSecondary, fontSize: 12, marginTop: 4 },
  highlight: { color: Colors.emeraldBright, fontSize: 13, fontWeight: '700', marginTop: 4 },
  bigNum: { color: Colors.textPrimary, fontSize: 28, fontWeight: '800', marginTop: 6 },
  btnRow: { flexDirection: 'row', gap: 8, marginTop: 12 },
  btn: { flex: 1, paddingVertical: 10, borderRadius: 10, alignItems: 'center' },
  btnPrimary: { backgroundColor: Colors.emeraldBright },
  btnPrimaryText: { color: '#04120A', fontWeight: '800', fontSize: 12 },
  btnOutline: { backgroundColor: Colors.bgCardLight, borderWidth: 1, borderColor: Colors.borderGlass },
  btnText: { color: Colors.textPrimary, fontWeight: '700', fontSize: 12 },
  authToggle: { marginTop: 10, padding: 10, borderRadius: 10, backgroundColor: Colors.bgCardLight, borderWidth: 1, borderColor: Colors.borderGlass },
  authText: { color: Colors.emeraldBright, fontSize: 12, fontWeight: '700' },
  listItem: { backgroundColor: Colors.bgCardLight, borderRadius: 10, padding: 10, marginBottom: 8 },
  itemTitle: { color: Colors.textPrimary, fontSize: 13, fontWeight: '700' },
  addBtn: { backgroundColor: Colors.emeraldBright, borderRadius: 12, paddingVertical: 12, flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 6, marginBottom: 12 },
  modalBg: { flex: 1, backgroundColor: 'rgba(0,0,0,0.7)', justifyContent: 'center', padding: 24 },
  modalCard: { backgroundColor: Colors.bgForest, borderRadius: 18, padding: 18, borderWidth: 1, borderColor: Colors.borderGlass },
  input: { backgroundColor: Colors.bgDeep, color: Colors.textPrimary, borderRadius: 10, padding: 12, marginTop: 10, borderWidth: 1, borderColor: Colors.borderGlass },
});
