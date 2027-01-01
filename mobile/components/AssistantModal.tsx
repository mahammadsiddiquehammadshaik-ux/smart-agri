import React, { useState } from 'react';
import {
  ActivityIndicator,
  Modal,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { Bot, Send, X } from 'lucide-react-native';
import { Colors } from '../theme/colors';
import { api } from '../services/api';
import { SimBadge } from './GlassCard';

interface Message {
  role: 'user' | 'assistant';
  text: string;
}

const QUICK_PROMPTS = [
  'What is the current condition of my farm?',
  'Is my soil dry?',
  'Why is irrigation running?',
  'How much water has been used?',
  'Is my battery charging?',
  'Are there any security alerts?',
  'What happened today?',
  'Generate my daily farm report.',
];

export const AssistantModal: React.FC<{ visible: boolean; onClose: () => void }> = ({
  visible,
  onClose,
}) => {
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      text: 'Hello! I am SMART AGRI AI ASSISTANT. Ask me about soil moisture, irrigation decisions, battery status, security alerts, or request a daily report.',
    },
  ]);

  const sendQuery = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setLoading(true);
    try {
      const res = await api.chatAssistant(trimmed);
      setMessages((prev) => [...prev, { role: 'assistant', text: res.reply }]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: `Error connecting to AI backend: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <View style={styles.sheet}>
          <View style={styles.header}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
              <Bot color={Colors.emeraldBright} size={22} />
              <View>
                <Text style={styles.title}>SMART AGRI AI ASSISTANT</Text>
                <SimBadge label="SIMULATED TELEMETRY" />
              </View>
            </View>
            <TouchableOpacity onPress={onClose} style={styles.closeBtn}>
              <X color={Colors.textSecondary} size={20} />
            </TouchableOpacity>
          </View>

          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.promptsBar}>
            {QUICK_PROMPTS.map((q) => (
              <TouchableOpacity key={q} style={styles.promptChip} onPress={() => sendQuery(q)}>
                <Text style={styles.promptText}>{q}</Text>
              </TouchableOpacity>
            ))}
          </ScrollView>

          <ScrollView style={styles.messagesList} contentContainerStyle={{ paddingBottom: 16 }}>
            {messages.map((m, idx) => (
              <View
                key={idx}
                style={[styles.bubble, m.role === 'user' ? styles.userBubble : styles.botBubble]}
              >
                <Text style={styles.bubbleText}>{m.text}</Text>
              </View>
            ))}
            {loading && <ActivityIndicator color={Colors.emeraldBright} style={{ marginTop: 8 }} />}
          </ScrollView>

          <View style={styles.inputRow}>
            <TextInput
              style={styles.input}
              placeholder="Ask about soil, irrigation, battery, reports..."
              placeholderTextColor={Colors.textMuted}
              value={input}
              onChangeText={setInput}
              onSubmitEditing={() => sendQuery(input)}
            />
            <TouchableOpacity style={styles.sendBtn} onPress={() => sendQuery(input)}>
              <Send color="#05110A" size={18} />
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.72)',
    justifyContent: 'flex-end',
  },
  sheet: {
    height: '84%',
    backgroundColor: Colors.bgForest,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    borderTopWidth: 1,
    borderColor: Colors.borderGlass,
    padding: 16,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  title: {
    color: Colors.textPrimary,
    fontWeight: '700',
    fontSize: 15,
    marginBottom: 4,
  },
  closeBtn: {
    padding: 6,
    backgroundColor: Colors.bgCardLight,
    borderRadius: 999,
  },
  promptsBar: {
    maxHeight: 42,
    marginBottom: 12,
  },
  promptChip: {
    backgroundColor: Colors.emeraldMuted,
    borderColor: Colors.borderGlass,
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 7,
    marginRight: 8,
    justifyContent: 'center',
  },
  promptText: {
    color: Colors.emeraldBright,
    fontSize: 12,
    fontWeight: '600',
  },
  messagesList: {
    flex: 1,
  },
  bubble: {
    borderRadius: 14,
    padding: 12,
    marginBottom: 10,
    maxWidth: '88%',
  },
  userBubble: {
    backgroundColor: Colors.emeraldMuted,
    alignSelf: 'flex-end',
    borderWidth: 1,
    borderColor: Colors.emerald,
  },
  botBubble: {
    backgroundColor: Colors.bgCard,
    alignSelf: 'flex-start',
    borderWidth: 1,
    borderColor: Colors.borderGlass,
  },
  bubbleText: {
    color: Colors.textPrimary,
    fontSize: 13.5,
    lineHeight: 20,
  },
  inputRow: {
    flexDirection: 'row',
    gap: 8,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: Colors.borderGlass,
  },
  input: {
    flex: 1,
    backgroundColor: Colors.bgDeep,
    color: Colors.textPrimary,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderWidth: 1,
    borderColor: Colors.borderGlass,
  },
  sendBtn: {
    backgroundColor: Colors.emeraldBright,
    borderRadius: 12,
    paddingHorizontal: 14,
    justifyContent: 'center',
    alignItems: 'center',
  },
});
