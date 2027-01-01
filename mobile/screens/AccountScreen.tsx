import React, { useCallback, useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, TouchableOpacity, View } from 'react-native';
import { Cpu, Globe, Info, User } from 'lucide-react-native';
import { Colors } from '../theme/colors';
import { LanguageCode } from '../theme/i18n';
import { api } from '../services/api';
import { GlassCard, StatusPill } from '../components/GlassCard';
import { SmartAgriLogo } from '../components/SmartAgriLogo';

interface Props {
  language: LanguageCode;
  onChangeLanguage: (lang: LanguageCode) => void;
}

export const AccountScreen: React.FC<Props> = ({ language, onChangeLanguage }) => {
  const [account, setAccount] = useState<any>(null);

  const load = useCallback(async () => {
    try {
      const res = await api.getAccount();
      setAccount(res);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const setLang = async (lang: LanguageCode) => {
    onChangeLanguage(lang);
    try {
      await api.updateAccount({ preferred_language: lang });
    } catch {
      // ignore
    }
  };

  const togglePref = async (key: string, val: boolean) => {
    const nextPrefs = { ...(account?.user?.notification_prefs || {}), [key]: val };
    setAccount((prev: any) => ({ ...prev, user: { ...prev.user, notification_prefs: nextPrefs } }));
    try {
      await api.updateAccount({ notification_prefs: nextPrefs });
    } catch (e: any) {
      Alert.alert('Error', e.message);
    }
  };

  const prefs = account?.user?.notification_prefs || {};

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.title}>Account & Settings</Text>

      <GlassCard>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <User color={Colors.emeraldBright} size={28} />
          <View>
            <Text style={styles.cardTitle}>{account?.user?.full_name || 'Farmer Profile'}</Text>
            <Text style={styles.muted}>{account?.user?.email} • {account?.user?.phone}</Text>
            <Text style={styles.muted}>
              Farm: {account?.farm?.name} ({account?.farm?.total_area_acres} acres)
            </Text>
          </View>
        </View>
      </GlassCard>

      <GlassCard>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <Globe color={Colors.emeraldBright} size={18} />
          <Text style={styles.cardTitle}>Language Selection</Text>
        </View>
        <View style={styles.langRow}>
          {(
            [
              ['en', 'English'],
              ['te', 'తెలుగు (Telugu)'],
              ['hi', 'हिन्दी (Hindi)'],
            ] as [LanguageCode, string][]
          ).map(([code, label]) => (
            <TouchableOpacity
              key={code}
              style={[styles.langChip, language === code && styles.langChipActive]}
              onPress={() => setLang(code)}
            >
              <Text style={styles.langText}>{label}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </GlassCard>

      <GlassCard>
        <Text style={[styles.cardTitle, { marginBottom: 8 }]}>Notification Preferences</Text>
        {[
          ['low_moisture', 'Low Soil Moisture Alerts'],
          ['irrigation_completed', 'Irrigation Completed'],
          ['low_battery', 'Low Battery Warnings'],
          ['device_offline', 'Device Offline & Sensor Faults'],
          ['animal_detection', 'Rat & Snake Security Alerts'],
          ['heavy_rainfall', 'Heavy Rainfall Warnings'],
        ].map(([key, label]) => (
          <View key={key} style={styles.prefRow}>
            <Text style={styles.prefLabel}>{label}</Text>
            <Switch
              value={Boolean(prefs[key])}
              onValueChange={(v) => togglePref(key, v)}
              trackColor={{ false: '#1E3A2B', true: Colors.emerald }}
              thumbColor={Colors.textPrimary}
            />
          </View>
        ))}
      </GlassCard>

      <GlassCard>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 8 }}>
          <Cpu color={Colors.sky} size={18} />
          <Text style={styles.cardTitle}>Hardware & ESP32 MQTT Bridge</Text>
        </View>
        <StatusPill
          label={account?.hardware_bridge?.mode === 'mqtt_hardware_ready' ? 'MQTT HARDWARE READY' : 'VIRTUAL SIMULATOR MODE'}
          tone={account?.hardware_bridge?.mode === 'mqtt_hardware_ready' ? 'emerald' : 'amber'}
        />
        <Text style={[styles.muted, { marginTop: 6 }]}>
          Broker: {account?.hardware_bridge?.broker_host} • Topic: {account?.hardware_bridge?.topic_prefix}/#
        </Text>
      </GlassCard>

      <GlassCard>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <SmartAgriLogo size={36} />
          <View style={{ flex: 1 }}>
            <Text style={styles.cardTitle}>About SMART AGRI v1.0</Text>
            <Text style={styles.muted}>
              Autonomous Agriculture Intelligence System — Monitor. Think. Decide. Act.
            </Text>
          </View>
          <Info color={Colors.textMuted} size={18} />
        </View>
      </GlassCard>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgDeep },
  content: { padding: 16, paddingBottom: 100 },
  title: { color: Colors.textPrimary, fontSize: 22, fontWeight: '800', marginBottom: 12, marginTop: 6 },
  cardTitle: { color: Colors.textPrimary, fontSize: 15, fontWeight: '700' },
  muted: { color: Colors.textSecondary, fontSize: 12, marginTop: 3 },
  langRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  langChip: { backgroundColor: Colors.bgCardLight, paddingHorizontal: 12, paddingVertical: 8, borderRadius: 10, borderWidth: 1, borderColor: Colors.borderGlass },
  langChipActive: { backgroundColor: Colors.emeraldMuted, borderColor: Colors.emeraldBright },
  langText: { color: Colors.textPrimary, fontSize: 12, fontWeight: '700' },
  prefRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 6 },
  prefLabel: { color: Colors.textPrimary, fontSize: 13 },
});
