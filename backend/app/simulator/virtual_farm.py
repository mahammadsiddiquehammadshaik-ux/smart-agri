"""Virtual Farm Simulator for SMART AGRI.

Generates realistic simulated telemetry for soil, weather, solar/battery,
irrigation, security, and drone modules. All outputs are explicitly marked
as simulated (`is_simulated=True`) and never represented as real hardware.
"""

from datetime import datetime, timezone
import random
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import (
    Crop,
    Device,
    EnergyRecord,
    Farm,
    FarmZone,
    IrrigationRecord,
    Notification,
    SecurityEvent,
    Sensor,
    SensorReading,
)


class VirtualFarmSimulator:
    """In-memory + DB-persisted virtual farm simulation engine."""

    def __init__(self) -> None:
        self.speed_multiplier: float = 1.0
        self.weather_state: Dict[str, Any] = {
            "temperature_c": 29.4,
            "humidity_pct": 58.0,
            "rain_probability_pct": 18.0,
            "rainfall_mm": 0.0,
            "condition": "Partly Cloudy",
            "wind_kmh": 9.5,
        }
        self.battery_pct: float = 82.0
        self.battery_voltage: float = 13.4
        self.solar_charging: bool = True
        self.solar_watts: float = 185.0
        self.consumption_watts: float = 42.0
        self.sensor_fault_injected: bool = False

    def set_speed(self, speed: float) -> float:
        self.speed_multiplier = max(0.5, min(10.0, float(speed)))
        return self.speed_multiplier

    def _latest_zone_moisture(self, db: Session, zone_id: str) -> float:
        reading = (
            db.query(SensorReading)
            .filter(
                SensorReading.zone_id == zone_id,
                SensorReading.metric_name == "soil_moisture",
                SensorReading.is_valid.is_(True),
            )
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        return float(reading.value) if reading else 55.0

    def step(self, db: Session, farm_id: str) -> Dict[str, Any]:
        """Advance the virtual farm by one simulation tick and persist telemetry."""
        farm = db.query(Farm).filter(Farm.id == farm_id).first()
        if not farm:
            return {"error": "Farm not found"}

        zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
        active_irrigations = (
            db.query(IrrigationRecord)
            .filter(IrrigationRecord.farm_id == farm.id, IrrigationRecord.status == "active")
            .all()
        )
        active_zone_ids = {rec.zone_id for rec in active_irrigations}

        # 1. Update soil moisture & temperature per zone
        zone_updates: List[Dict[str, Any]] = []
        for zone in zones:
            moisture_sensor = (
                db.query(Sensor)
                .filter(Sensor.zone_id == zone.id, Sensor.sensor_type == "soil_moisture")
                .first()
            )
            if not moisture_sensor or moisture_sensor.status != "online":
                continue

            current_moisture = self._latest_zone_moisture(db, zone.id)
            if zone.id in active_zone_ids:
                delta = 2.4 * self.speed_multiplier
            elif self.weather_state["rainfall_mm"] > 0:
                delta = 1.1 * self.speed_multiplier
            else:
                delta = -0.35 * self.speed_multiplier + random.uniform(-0.15, 0.1)

            new_moisture = round(max(12.0, min(95.0, current_moisture + delta)), 2)
            temp_val = round(self.weather_state["temperature_c"] - 2.3 + random.uniform(-0.3, 0.3), 1)

            if self.sensor_fault_injected and zone == zones[0]:
                # Invalid out-of-range reading to test AI sensor failure detection
                db.add(
                    SensorReading(
                        sensor_id=moisture_sensor.id,
                        zone_id=zone.id,
                        metric_name="soil_moisture",
                        value=-99.0,
                        unit="%",
                        is_valid=False,
                        is_simulated=True,
                    )
                )
            else:
                db.add(
                    SensorReading(
                        sensor_id=moisture_sensor.id,
                        zone_id=zone.id,
                        metric_name="soil_moisture",
                        value=new_moisture,
                        unit="%",
                        is_valid=True,
                        is_simulated=True,
                    )
                )
                db.add(
                    SensorReading(
                        sensor_id=moisture_sensor.id,
                        zone_id=zone.id,
                        metric_name="soil_temperature",
                        value=temp_val,
                        unit="°C",
                        is_valid=True,
                        is_simulated=True,
                    )
                )
            moisture_sensor.last_seen_at = datetime.now(timezone.utc)
            zone_updates.append({"zone_id": zone.id, "moisture": new_moisture, "temp": temp_val})

        # 2. Update active irrigations (water consumption & max-run safety check)
        for rec in active_irrigations:
            step_seconds = int(15 * self.speed_multiplier)
            liters_used = round((2.8 if rec.system_type == "drip" else 5.2) * (step_seconds / 15.0), 2)
            rec.duration_seconds += step_seconds
            rec.water_liters = round(rec.water_liters + liters_used, 2)
            farm.water_tank_liters = round(max(0.0, farm.water_tank_liters - liters_used), 2)

            device = (
                db.query(Device)
                .filter(Device.zone_id == rec.zone_id, Device.device_type.in_(["drip_valve", "sprinkler_pump"]))
                .first()
            )
            crop = db.query(Crop).filter(Crop.zone_id == rec.zone_id).first()
            current_m = self._latest_zone_moisture(db, rec.zone_id)

            # Auto-shutoff if target moisture reached, water tank low, or max duration exceeded
            max_dur = device.max_run_seconds if device else 1800
            if (
                (crop and current_m >= crop.target_moisture_pct)
                or farm.water_tank_liters <= 150.0
                or rec.duration_seconds >= max_dur
            ):
                rec.status = "completed"
                rec.ended_at = datetime.now(timezone.utc)
                if device:
                    device.state = "idle"
                db.add(
                    Notification(
                        user_id=farm.user_id,
                        farm_id=farm.id,
                        category="irrigation_completed",
                        severity="info",
                        title="Simulated Irrigation Completed",
                        message=f"[SIMULATED] {rec.system_type.title()} irrigation stopped after {rec.duration_seconds}s ({rec.water_liters}L used).",
                        is_simulated=True,
                    )
                )

        # 3. Update solar & battery
        active_pumps = len(active_irrigations)
        self.consumption_watts = round(38.0 + active_pumps * 65.0, 1)
        if self.solar_charging and self.weather_state["rainfall_mm"] == 0:
            self.solar_watts = round(max(60.0, min(260.0, self.solar_watts + random.uniform(-8.0, 8.0))), 1)
            net_charge = (self.solar_watts - self.consumption_watts) * 0.008 * self.speed_multiplier
        else:
            self.solar_watts = 15.0 if self.solar_charging else 0.0
            net_charge = -self.consumption_watts * 0.012 * self.speed_multiplier

        self.battery_pct = round(max(8.0, min(100.0, self.battery_pct + net_charge)), 1)
        self.battery_voltage = round(11.4 + (self.battery_pct / 100.0) * 2.4, 2)

        db.add(
            EnergyRecord(
                farm_id=farm.id,
                battery_pct=self.battery_pct,
                battery_voltage=self.battery_voltage,
                solar_charging=self.solar_charging and self.solar_watts > 20,
                solar_watts=self.solar_watts,
                consumption_watts=self.consumption_watts,
                power_policy=farm.power_policy,
                is_simulated=True,
            )
        )

        # 4. Gentle weather drift
        self.weather_state["temperature_c"] = round(
            max(18.0, min(42.0, self.weather_state["temperature_c"] + random.uniform(-0.2, 0.2))), 1
        )
        self.weather_state["humidity_pct"] = round(
            max(25.0, min(95.0, self.weather_state["humidity_pct"] + random.uniform(-0.5, 0.5))), 1
        )

        db.commit()
        return {
            "is_simulated": True,
            "speed": self.speed_multiplier,
            "zones": zone_updates,
            "battery_pct": self.battery_pct,
            "weather": self.weather_state,
        }

    def trigger_event(
        self, db: Session, farm_id: str, event: str, zone_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a user-triggered simulation scenario."""
        farm = db.query(Farm).filter(Farm.id == farm_id).first()
        if not farm:
            return {"error": "Farm not found"}

        zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
        target_zone = next((z for z in zones if z.id == zone_id), zones[1] if len(zones) > 1 else zones[0])

        if event == "dry_soil":
            sensor = db.query(Sensor).filter(Sensor.zone_id == target_zone.id, Sensor.sensor_type == "soil_moisture").first()
            if sensor:
                sensor.status = "online"
                self.sensor_fault_injected = False
                db.add(
                    SensorReading(
                        sensor_id=sensor.id,
                        zone_id=target_zone.id,
                        metric_name="soil_moisture",
                        value=24.0,
                        unit="%",
                        is_valid=True,
                        is_simulated=True,
                    )
                )
            self.weather_state["rainfall_mm"] = 0.0
            self.weather_state["rain_probability_pct"] = 12.0
            self.weather_state["condition"] = "Clear & Dry"
            db.commit()
            return {"event": event, "zone_id": target_zone.id, "message": f"[SIMULATED] {target_zone.name} soil moisture dropped to 24.0%."}

        if event == "normal_soil":
            for z in zones:
                sensor = db.query(Sensor).filter(Sensor.zone_id == z.id, Sensor.sensor_type == "soil_moisture").first()
                crop = db.query(Crop).filter(Crop.zone_id == z.id).first()
                optimal = crop.target_moisture_pct if crop else 60.0
                if sensor:
                    sensor.status = "online"
                    db.add(
                        SensorReading(
                            sensor_id=sensor.id,
                            zone_id=z.id,
                            metric_name="soil_moisture",
                            value=optimal,
                            unit="%",
                            is_valid=True,
                            is_simulated=True,
                        )
                    )
            self.sensor_fault_injected = False
            db.commit()
            return {"event": event, "message": "[SIMULATED] All zones restored to optimal crop moisture."}

        if event == "low_battery":
            self.battery_pct = 16.0
            self.battery_voltage = 11.78
            self.solar_charging = False
            self.solar_watts = 0.0
            db.add(
                EnergyRecord(
                    farm_id=farm.id,
                    battery_pct=self.battery_pct,
                    battery_voltage=self.battery_voltage,
                    solar_charging=False,
                    solar_watts=0.0,
                    consumption_watts=self.consumption_watts,
                    power_policy=farm.power_policy,
                    is_simulated=True,
                )
            )
            db.commit()
            return {"event": event, "message": "[SIMULATED] Battery dropped to 16.0% (11.78V), solar charging paused."}

        if event == "restore_solar":
            self.battery_pct = 84.0
            self.battery_voltage = 13.42
            self.solar_charging = True
            self.solar_watts = 210.0
            db.commit()
            return {"event": event, "message": "[SIMULATED] Solar charging restored (210W, 84% battery)."}

        if event == "rainfall":
            self.weather_state["rainfall_mm"] = 18.5
            self.weather_state["rain_probability_pct"] = 92.0
            self.weather_state["humidity_pct"] = 89.0
            self.weather_state["condition"] = "Heavy Rain"
            db.add(
                Notification(
                    user_id=farm.user_id,
                    farm_id=farm.id,
                    category="heavy_rainfall",
                    severity="warning",
                    title="Simulated Heavy Rainfall Alert",
                    message="[SIMULATED] Rainfall 18.5mm detected (92% probability). AI will pause unnecessary irrigation.",
                    is_simulated=True,
                )
            )
            db.commit()
            return {"event": event, "message": "[SIMULATED] Heavy rainfall (18.5mm, 92% prob) activated."}

        if event == "clear_weather":
            self.weather_state["rainfall_mm"] = 0.0
            self.weather_state["rain_probability_pct"] = 15.0
            self.weather_state["humidity_pct"] = 56.0
            self.weather_state["condition"] = "Partly Cloudy"
            db.commit()
            return {"event": event, "message": "[SIMULATED] Weather cleared."}

        if event == "device_disconnection":
            device = db.query(Device).filter(Device.zone_id == target_zone.id).first()
            if device:
                device.status = "offline"
                device.state = "offline"
            db.commit()
            return {"event": event, "message": f"[SIMULATED] Device '{device.name if device else 'Controller'}' disconnected."}

        if event == "device_reconnection":
            for d in db.query(Device).filter(Device.farm_id == farm.id).all():
                d.status = "online"
                if d.state == "offline":
                    d.state = "idle"
            for s in db.query(Sensor).filter(Sensor.farm_id == farm.id).all():
                s.status = "online"
            self.sensor_fault_injected = False
            db.commit()
            return {"event": event, "message": "[SIMULATED] All devices and sensors reconnected."}

        if event == "sensor_fault":
            self.sensor_fault_injected = True
            sensor = db.query(Sensor).filter(Sensor.zone_id == zones[0].id, Sensor.sensor_type == "soil_moisture").first()
            if sensor:
                db.add(
                    SensorReading(
                        sensor_id=sensor.id,
                        zone_id=zones[0].id,
                        metric_name="soil_moisture",
                        value=-99.0,
                        unit="%",
                        is_valid=False,
                        is_simulated=True,
                    )
                )
            db.commit()
            return {"event": event, "message": "[SIMULATED] Invalid sensor reading (-99.0%) injected in Zone A."}

        if event in ("rat_detection", "snake_detection"):
            cam = db.query(Sensor).filter(Sensor.farm_id == farm.id, Sensor.sensor_type == "camera_ai").first()
            siren = db.query(Device).filter(Device.farm_id == farm.id, Device.device_type == "security_siren").first()
            is_snake = event == "snake_detection"
            confidence = 0.89 if not is_snake else 0.84
            alert_on = siren is not None and siren.status == "online" and not farm.emergency_stop
            if alert_on and siren:
                siren.state = "alert_active"
            sec = SecurityEvent(
                farm_id=farm.id,
                sensor_id=cam.id if cam else None,
                event_type="snake_detected" if is_snake else "rat_detected",
                confidence=confidence,
                detection_source="camera_ai_vision_sim",
                alert_activated=alert_on,
                notes="[SIMULATED] Classified via simulated Edge AI Camera model (not PIR motion alone). Non-harmful acoustic/light deterrent triggered."
                if alert_on
                else "[SIMULATED] Detection logged.",
                is_simulated=True,
            )
            db.add(sec)
            db.add(
                Notification(
                    user_id=farm.user_id,
                    farm_id=farm.id,
                    category="animal_detection",
                    severity="critical" if is_snake else "warning",
                    title=f"Simulated {'Snake' if is_snake else 'Rat'} Detection",
                    message=f"[SIMULATED] Camera AI detected {'snake' if is_snake else 'rat'} ({int(confidence*100)}% confidence). Non-harmful deterrent {'activated' if alert_on else 'standby'}.",
                    is_simulated=True,
                )
            )
            db.commit()
            return {"event": event, "message": f"[SIMULATED] {'Snake' if is_snake else 'Rat'} detected by Camera AI ({int(confidence*100)}% conf)."}

        if event == "irrigation_activation":
            device = (
                db.query(Device)
                .filter(Device.zone_id == target_zone.id, Device.device_type.in_(["drip_valve", "sprinkler_pump"]))
                .first()
            )
            if farm.emergency_stop:
                return {"error": "Blocked: Emergency Stop is active"}
            if device and device.status != "online":
                return {"error": f"Blocked: {device.name} is offline"}
            if device:
                device.state = "running"
                device.last_activated_at = datetime.now(timezone.utc)
            sys_type = "sprinkler" if device and device.device_type == "sprinkler_pump" else "drip"
            db.add(
                IrrigationRecord(
                    farm_id=farm.id,
                    zone_id=target_zone.id,
                    system_type=sys_type,
                    duration_seconds=15,
                    water_liters=3.5,
                    trigger_source="simulator_manual",
                    status="active",
                    is_simulated=True,
                )
            )
            db.commit()
            return {"event": event, "message": f"[SIMULATED] {sys_type.title()} irrigation activated for {target_zone.name}."}

        if event == "irrigation_completion":
            active = (
                db.query(IrrigationRecord)
                .filter(IrrigationRecord.farm_id == farm.id, IrrigationRecord.status == "active")
                .all()
            )
            for rec in active:
                rec.status = "completed"
                rec.ended_at = datetime.now(timezone.utc)
            for d in db.query(Device).filter(Device.farm_id == farm.id, Device.device_type.in_(["drip_valve", "sprinkler_pump"])).all():
                if d.status == "online":
                    d.state = "idle"
            db.commit()
            return {"event": event, "message": f"[SIMULATED] Completed {len(active)} active irrigation session(s)."}

        return {"error": f"Unknown simulation event: {event}"}


simulator = VirtualFarmSimulator()
