const API_BASE =
  (typeof process !== 'undefined' && process.env?.EXPO_PUBLIC_API_URL) || 'http://localhost:8000';

export const WS_URL =
  (typeof process !== 'undefined' && process.env?.EXPO_PUBLIC_WS_URL) || 'ws://localhost:8000/ws/live';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  getDashboard: () => request<any>('/api/dashboard'),
  runAiCycle: () => request<any>('/api/ai/run-cycle', { method: 'POST' }),
  getAiDecisions: () => request<any>('/api/ai/decisions'),
  toggleAutonomous: () => request<any>('/api/ai/toggle-autonomous', { method: 'POST' }),
  toggleEmergencyStop: () => request<any>('/api/ai/emergency-stop', { method: 'POST' }),
  getRules: () => request<any>('/api/ai/rules'),
  getSoil: () => request<any>('/api/soil'),
  getIrrigation: () => request<any>('/api/irrigation'),
  controlIrrigation: (zone_id: string, action: 'start' | 'stop', system_type?: 'drip' | 'sprinkler') =>
    request<any>('/api/irrigation/control', {
      method: 'POST',
      body: JSON.stringify({ zone_id, action, system_type }),
    }),
  getDrone: () => request<any>('/api/drone'),
  launchDroneMission: (mission_name: string, mission_type: 'field_mapping' | 'crop_inspection', authorized_by_human: boolean) =>
    request<any>('/api/drone/mission', {
      method: 'POST',
      body: JSON.stringify({ mission_name, mission_type, authorized_by_human }),
    }),
  getSecurity: () => request<any>('/api/security'),
  toggleDeterrent: () => request<any>('/api/security/deterrent', { method: 'POST' }),
  getEnergy: () => request<any>('/api/energy'),
  setPowerPolicy: (policy: 'balanced' | 'eco_conserve' | 'performance') =>
    request<any>('/api/energy/policy', { method: 'POST', body: JSON.stringify({ policy }) }),
  getWeather: () => request<any>('/api/weather'),
  chatAssistant: (message: string) =>
    request<any>('/api/assistant/chat', { method: 'POST', body: JSON.stringify({ message }) }),
  generateDailyReport: () => request<any>('/api/reports/daily', { method: 'POST' }),
  getCrops: () => request<any>('/api/crops'),
  addCrop: (payload: any) =>
    request<any>('/api/crops', { method: 'POST', body: JSON.stringify(payload) }),
  getNotifications: () => request<any>('/api/notifications'),
  markNotificationsRead: () => request<any>('/api/notifications/read-all', { method: 'POST' }),
  getAccount: () => request<any>('/api/account'),
  updateAccount: (payload: any) =>
    request<any>('/api/account', { method: 'PATCH', body: JSON.stringify(payload) }),
  getSimulatorStatus: () => request<any>('/api/simulator/status'),
  setSimulatorSpeed: (speed: number) =>
    request<any>('/api/simulator/speed', { method: 'POST', body: JSON.stringify({ speed }) }),
  triggerSimEvent: (event: string, zone_id?: string) =>
    request<any>('/api/simulator/trigger', { method: 'POST', body: JSON.stringify({ event, zone_id }) }),
  tickSimulator: () => request<any>('/api/simulator/tick', { method: 'POST' }),
};
