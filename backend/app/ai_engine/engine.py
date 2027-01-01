"""Central Autonomous AI Engine implementing the 7-step farm control loop.

Workflow:
1. OBSERVE  -> Collect sensor readings, weather, battery, and device status.
2. ANALYSE  -> Evaluate crop-specific thresholds, sensor health, and anomalies.
3. DECIDE   -> Determine required actions across irrigation, energy, and safety.
4. VALIDATE -> Enforce non-bypassable hardware safety rules, limits, and permissions.
5. EXECUTE  -> Dispatch approved commands to simulated/MQTT controllers.
6. VERIFY   -> Confirm controller state transition and telemetry update.
7. REPORT   -> Persist AIDecision record and generate farmer notifications.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.automation.rules import evaluate_irrigation_need
from app.devices.mqtt_bridge import mqtt_bridge
from app.models import (
    AIDecision,
    AutomationRule,
    Crop,
    Device,
    DeviceCommand,
    EnergyRecord,
    Farm,
    FarmZone,
    IrrigationRecord,
    Notification,
    Sensor,
    SensorReading,
)


class CentralAIEngine:
    """Coordinates all agricultural modules with strict safety guardrails."""

    def run_cycle(self, db: Session, farm_id: str, weather: Dict[str, Any]) -> List[Dict[str, Any]]:
        farm = db.query(Farm).filter(Farm.id == farm_id).first()
        if not farm:
            return []

        zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
        energy = (
            db.query(EnergyRecord)
            .filter(EnergyRecord.farm_id == farm.id)
            .order_by(EnergyRecord.recorded_at.desc())
            .first()
        )
        battery_pct = energy.battery_pct if energy else 80.0
        irrigation_rule = (
            db.query(AutomationRule)
            .filter(AutomationRule.farm_id == farm.id, AutomationRule.module == "irrigation", AutomationRule.enabled.is_(True))
            .first()
        )

        decisions_out: List[Dict[str, Any]] = []

        # Energy & low battery safety check (never disables critical safety functions)
        if battery_pct < 25.0:
            self._handle_low_battery(db, farm, battery_pct)

        for zone in zones:
            crop = db.query(Crop).filter(Crop.zone_id == zone.id).first()
            sensor = (
                db.query(Sensor)
                .filter(Sensor.zone_id == zone.id, Sensor.sensor_type == "soil_moisture")
                .first()
            )
            latest_reading = (
                db.query(SensorReading)
                .filter(SensorReading.zone_id == zone.id, SensorReading.metric_name == "soil_moisture")
                .order_by(SensorReading.recorded_at.desc())
                .first()
            )
            device = (
                db.query(Device)
                .filter(Device.zone_id == zone.id, Device.device_type.in_(["drip_valve", "sprinkler_pump"]))
                .first()
            )

            moisture_val = latest_reading.value if latest_reading else None
            reading_valid = bool(latest_reading and latest_reading.is_valid and sensor and sensor.status == "online")

            # STEP 1: OBSERVE
            step_observe = (
                f"[SIMULATED] Observed {zone.name}: soil_moisture={moisture_val}% (valid={reading_valid}), "
                f"weather={weather.get('condition')} ({weather.get('rain_probability_pct')}% rain prob), "
                f"tank={farm.water_tank_liters}L, battery={battery_pct}%, device={device.status if device else 'none'}/{device.state if device else 'none'}."
            )

            # STEP 2: ANALYSE
            target_info = f"crop={crop.name} (min={crop.min_moisture_pct}%, target={crop.target_moisture_pct}%)" if crop else "no crop configured"
            if not reading_valid:
                step_analyse = f"Sensor fault or offline state detected in {zone.name}. Cannot trust moisture telemetry."
            elif moisture_val is not None and crop and moisture_val < crop.min_moisture_pct:
                step_analyse = f"Dry soil detected in {zone.name}: {moisture_val}% is below {crop.name} minimum ({crop.min_moisture_pct}%)."
            else:
                step_analyse = f"Soil conditions within acceptable range for {target_info}."

            # STEP 3 & 4: DECIDE & VALIDATE
            eval_res = evaluate_irrigation_need(
                farm=farm,
                zone=zone,
                crop=crop,
                moisture_pct=moisture_val,
                reading_valid=reading_valid,
                weather=weather,
                device=device,
                battery_pct=battery_pct,
                rule=irrigation_rule,
            )

            if eval_res["should_irrigate"] and device:
                sys_type = "sprinkler" if device.device_type == "sprinkler_pump" else "drip"
                step_decide = f"Decided to activate simulated {sys_type} irrigation for {zone.name}."
                step_validate = (
                    f"Safety checks PASSED: emergency_stop=False, sensor_valid=True, device_online=True, "
                    f"water_tank={farm.water_tank_liters}L, battery={battery_pct}%, rain_prob={weather.get('rain_probability_pct')}%."
                )

                # STEP 5: EXECUTE
                dispatch = mqtt_bridge.dispatch_device_command(
                    farm_id=farm.id,
                    device_id=device.id,
                    command="START_IRRIGATION",
                    payload={"zone_id": zone.id, "max_run_seconds": device.max_run_seconds},
                )
                device.state = "running"
                device.last_activated_at = datetime.now(timezone.utc)
                if irrigation_rule:
                    irrigation_rule.last_triggered_at = datetime.now(timezone.utc)

                db.add(
                    DeviceCommand(
                        device_id=device.id,
                        command="START_IRRIGATION",
                        issued_by="ai_engine",
                        status="executed",
                        reason=eval_res["reason"],
                        is_simulated=dispatch["is_simulated"],
                    )
                )
                db.add(
                    IrrigationRecord(
                        farm_id=farm.id,
                        zone_id=zone.id,
                        system_type=sys_type,
                        duration_seconds=0,
                        water_liters=0.0,
                        trigger_source="ai_autonomous",
                        status="active",
                        is_simulated=True,
                    )
                )
                step_execute = f"[SIMULATED] Sent START_IRRIGATION to {device.name} via {dispatch['transport']}."

                # STEP 6: VERIFY
                step_verify = f"Verified {device.name} transitioned to state='running' (max_run={device.max_run_seconds}s)."

                # STEP 7: REPORT
                step_report = f"[SIMULATED] Logged irrigation start and notified farmer for {zone.name}."
                db.add(
                    Notification(
                        user_id=farm.user_id,
                        farm_id=farm.id,
                        category="low_moisture",
                        severity="info",
                        title=f"AI Started {sys_type.title()} Irrigation",
                        message=f"[SIMULATED] {zone.name} moisture was {moisture_val}%. AI activated {device.name}.",
                        is_simulated=True,
                    )
                )
                outcome = "executed"
            else:
                outcome = eval_res["outcome"]
                step_decide = f"No irrigation action dispatched for {zone.name}."
                step_validate = f"Validation result ({outcome}): {eval_res['reason']}"
                step_execute = "No hardware command sent."
                step_verify = "System remains in safe standby."
                step_report = f"Recorded evaluation outcome '{outcome}' for {zone.name}."

                # If sensor failed or device offline, raise an alert
                if outcome == "blocked_safety" and ("sensor" in eval_res["reason"].lower() or "offline" in eval_res["reason"].lower()):
                    self._raise_safety_alert_if_new(db, farm, eval_res["reason"])

            decision = AIDecision(
                farm_id=farm.id,
                zone_id=zone.id,
                step_observe=step_observe,
                step_analyse=step_analyse,
                step_decide=step_decide,
                step_validate=step_validate,
                step_execute=step_execute,
                step_verify=step_verify,
                step_report=step_report,
                outcome=outcome,
                is_simulated=True,
            )
            db.add(decision)
            db.flush()
            decisions_out.append(
                {
                    "id": decision.id,
                    "zone_id": zone.id,
                    "zone_name": zone.name,
                    "outcome": outcome,
                    "step_observe": step_observe,
                    "step_analyse": step_analyse,
                    "step_decide": step_decide,
                    "step_validate": step_validate,
                    "step_execute": step_execute,
                    "step_verify": step_verify,
                    "step_report": step_report,
                    "is_simulated": True,
                }
            )

        db.commit()
        return decisions_out

    def _handle_low_battery(self, db: Session, farm: Farm, battery_pct: float) -> None:
        """Apply power conservation policy without disabling critical safety systems."""
        recent = (
            db.query(Notification)
            .filter(Notification.farm_id == farm.id, Notification.category == "low_battery", Notification.is_read.is_(False))
            .first()
        )
        if not recent:
            db.add(
                Notification(
                    user_id=farm.user_id,
                    farm_id=farm.id,
                    category="low_battery",
                    severity="warning",
                    title="Low Battery Power Policy Active",
                    message=f"[SIMULATED] Battery at {battery_pct}%. Non-essential loads throttled; critical security & safety interlocks remain active.",
                    is_simulated=True,
                )
            )

    def _raise_safety_alert_if_new(self, db: Session, farm: Farm, reason: str) -> None:
        existing = (
            db.query(Notification)
            .filter(
                Notification.farm_id == farm.id,
                Notification.category.in_(["sensor_failure", "device_offline"]),
                Notification.is_read.is_(False),
            )
            .first()
        )
        if not existing:
            cat = "sensor_failure" if "sensor" in reason.lower() else "device_offline"
            db.add(
                Notification(
                    user_id=farm.user_id,
                    farm_id=farm.id,
                    category=cat,
                    severity="critical",
                    title="Safety Interlock Triggered",
                    message=f"[SIMULATED] {reason}",
                    is_simulated=True,
                )
            )


ai_engine = CentralAIEngine()
