import React, { useState } from 'react';
import { StyleSheet, TouchableOpacity, View } from 'react-native';
import { NavigationContainer, DarkTheme } from '@react-navigation/native';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import { Bot, Cpu, Home, Shield, Sprout, User } from 'lucide-react-native';

import { Colors } from './theme/colors';
import { LanguageCode, Translations } from './theme/i18n';
import { OnboardingScreen } from './screens/OnboardingScreen';
import { HomeScreen } from './screens/HomeScreen';
import { AIControlScreen } from './screens/AIControlScreen';
import { FarmModulesScreen } from './screens/FarmModulesScreen';
import { SecurityScreen } from './screens/SecurityScreen';
import { AccountScreen } from './screens/AccountScreen';
import { AssistantModal } from './components/AssistantModal';

const Tab = createBottomTabNavigator();

const SmartAgriNavTheme = {
  ...DarkTheme,
  colors: {
    ...DarkTheme.colors,
    background: Colors.bgDeep,
    card: Colors.bgForest,
    text: Colors.textPrimary,
    border: Colors.borderGlass,
    primary: Colors.emeraldBright,
  },
};

export default function App() {
  const [onboarded, setOnboarded] = useState(false);
  const [language, setLanguage] = useState<LanguageCode>('en');
  const [assistantOpen, setAssistantOpen] = useState(false);
  const t = Translations[language];

  if (!onboarded) {
    return (
      <SafeAreaProvider>
        <SafeAreaView style={{ flex: 1, backgroundColor: Colors.bgDeep }}>
          <StatusBar style="light" />
          <OnboardingScreen onContinue={() => setOnboarded(true)} />
        </SafeAreaView>
      </SafeAreaProvider>
    );
  }

  return (
    <SafeAreaProvider>
      <SafeAreaView style={{ flex: 1, backgroundColor: Colors.bgDeep }} edges={['top']}>
        <StatusBar style="light" />
        <NavigationContainer theme={SmartAgriNavTheme}>
          <Tab.Navigator
            screenOptions={{
              headerShown: false,
              tabBarStyle: {
                backgroundColor: Colors.bgForest,
                borderTopColor: Colors.borderGlass,
                height: 64,
                paddingBottom: 8,
                paddingTop: 6,
              },
              tabBarActiveTintColor: Colors.emeraldBright,
              tabBarInactiveTintColor: Colors.textMuted,
              tabBarLabelStyle: { fontSize: 10, fontWeight: '700' },
            }}
          >
            <Tab.Screen
              name="HOME"
              options={{
                title: t.navHome,
                tabBarIcon: ({ color, size }) => <Home color={color} size={size} />,
              }}
            >
              {() => <HomeScreen language={language} />}
            </Tab.Screen>
            <Tab.Screen
              name="AI CONTROL"
              component={AIControlScreen}
              options={{
                title: t.navAi,
                tabBarIcon: ({ color, size }) => <Cpu color={color} size={size} />,
              }}
            />
            <Tab.Screen
              name="FARM"
              component={FarmModulesScreen}
              options={{
                title: t.navFarm,
                tabBarIcon: ({ color, size }) => <Sprout color={color} size={size} />,
              }}
            />
            <Tab.Screen
              name="SECURITY"
              component={SecurityScreen}
              options={{
                title: t.navSecurity,
                tabBarIcon: ({ color, size }) => <Shield color={color} size={size} />,
              }}
            />
            <Tab.Screen
              name="ACCOUNT"
              options={{
                title: t.navAccount,
                tabBarIcon: ({ color, size }) => <User color={color} size={size} />,
              }}
            >
              {() => <AccountScreen language={language} onChangeLanguage={setLanguage} />}
            </Tab.Screen>
          </Tab.Navigator>
        </NavigationContainer>

        {/* Floating AI Assistant Button */}
        <View style={styles.fabWrap} pointerEvents="box-none">
          <TouchableOpacity
            style={styles.fab}
            onPress={() => setAssistantOpen(true)}
            accessibilityLabel="Open SMART AGRI AI Assistant"
          >
            <Bot color="#04120A" size={26} />
          </TouchableOpacity>
        </View>

        <AssistantModal visible={assistantOpen} onClose={() => setAssistantOpen(false)} />
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  fabWrap: {
    position: 'absolute',
    right: 18,
    bottom: 78,
  },
  fab: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: Colors.emeraldBright,
    justifyContent: 'center',
    alignItems: 'center',
    shadowColor: Colors.emerald,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.45,
    shadowRadius: 8,
    elevation: 8,
  },
});
