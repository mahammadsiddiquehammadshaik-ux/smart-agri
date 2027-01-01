# SMART AGRI v1.0 — Hardware & IoT Integration Guide

> **Monitor. Think. Decide. Act.**

SMART AGRI ships with a **Virtual Farm Simulator** (`backend/app/simulator/virtual_farm.py`) so all workflows can be tested safely without hardware. All simulated telemetry is marked `is_simulated = true` and never represented as physical sensor readings.

---

## 1. ESP32 Sensor & Controller Integration (MQTT)

Configure the MQTT broker in `.env`:
```env
MQTT_BROKER_HOST=your-broker-host
MQTT_BROKER_PORT=1883
MQTT_TOPIC_PREFIX=smart_agri
```

### Telemetry Topics (ESP32 -> Backend)
- `smart_agri/{farm_id}/sensors/{sensor_id}/telemetry`
  ```json
  {
    "metric": "soil_moisture",
    "value": 48.2,
    "unit": "%",
    "is_simulated": false
  }
  ```

### Command Topics (Backend -> ESP32)
- `smart_agri/{farm_id}/devices/{device_id}/cmd`
  ```json
  {
    "command": "START_IRRIGATION",
    "payload": { "zone_id": "...", "max_run_seconds": 1800 }
  }
  ```

### Sensor Capabilities Note
- **Ordinary capacitive soil moisture sensors** only report `soil_moisture` (`supports_fertility = false`).
- **Fertility / pH / EC** readings require a dedicated RS485/Modbus soil pH & EC probe (`supports_fertility = true`).

---

## 2. Irrigation Safety Interlocks
Hardware relays on ESP32 controllers must enforce a local watchdog timer (`max_run_seconds`) so valves automatically close if Wi-Fi/MQTT communication is lost.

---

## 3. Drone Integration & Aviation Compliance
- Virtual drone missions are simulated in `DroneRecord`.
- Physical drone APIs (e.g., MAVLink / DJI Cloud API) must enforce `authorized_by_human = true`, pre-flight battery checks, geofencing, and local civil aviation regulations (VLOS).

---

## 4. Wildlife Security (Rat & Snake Detection)
- Ordinary PIR motion sensors **cannot** reliably distinguish snakes from other motion.
- Snake/rat classification requires an Edge AI Camera model (e.g., YOLOv8/TFLite on ESP32-CAM or Raspberry Pi) sending classified events with confidence scores.
- Only **non-harmful** acoustic/light deterrents are supported.
