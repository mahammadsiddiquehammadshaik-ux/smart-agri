"""REST API routes for all SMART AGRI modules."""

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai_engine.assistant import answer_farmer_query, generate_daily_report
from app.ai_engine.engine import ai_engine
from app.api.auth import create_access_token, get_current_user, get_user_farm, pwd_context
from app.api.websocket import ws_manager
from app.database.db import get_db
from app.devices.mqtt_bridge import mqtt_bridge
from app.devices.weather_service import weather_service
from app.models import (
    AIDecision,
    AutomationRule,
    Crop,
    DailyReport,
    Device,
    DeviceCommand,
    DroneRecord,
    EnergyRecord,
    Farm,
    FarmZone,
    IrrigationRecord,
    Notification,
    SecurityEvent,
    Sensor,
    SensorReading,
    User,
)
from app.simulator.virtual_farm import simulator

router = APIRouter(prefix="/api")


# --- Request Schemas ---
class LoginRequest(BaseModel):
    email: str
    password: str


class IrrigationControlRequest(BaseModel):
    zone_id: str
    action: str = Field(..., pattern="^(start|stop)$")
    system_type: Optional[str] = Field(default=None, pattern="^(drip|sprinkler)$")


class DroneMissionRequest(BaseModel):
    mission_name: str
    mission_type: str = Field(..., pattern="^(field_mapping|crop_inspection)$")
    authorized_by_human: bool


class AssistantQueryRequest(BaseModel):
    message: str


class CropCreateRequest(BaseModel):
    zone_id: str
    name: str
    variety: str
    area_acres: float = Field(gt=0)
    planting_date: date
    growth_stage: str
    min_moisture_pct: float = Field(ge=10, le=90)
    target_moisture_pct: float = Field(ge=15, le=95)
    max_moisture_pct: float = Field(ge=20, le=100)
    preferred_irrigation: str = Field(default="drip", pattern="^(drip|sprinkler)$")


class AccountUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|te|hi)$")
    notification_prefs: Optional[Dict[str, bool]] = None
    farm_name: Optional[str] = None
    farm_location: Optional[str] = None


class SimulatorTriggerRequest(BaseModel):
    event: str
    zone_id: Optional[str] = None


class SpeedRequest(BaseModel):
    speed: float = Field(ge=0.5, le=10.0)


class PowerPolicyRequest(BaseModel):
    policy: str = Field(..., pattern="^(balanced|eco_conserve|performance)$")


# --- Auth ---
@router.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not pwd_context.verify(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "full_name": user.full_name, "language": user.preferred_language},
    }


# --- Home Dashboard ---
@router.get("/dashboard")
async def get_dashboard(
    user: User = Depends(get_current_user),
    farm: Farm = Depends(get_user_farm),
    db: Session = Depends(get_db),
):
    weather = await weather_service.get_current_weather(simulator.weather_state)
    zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
    zone_cards: List[Dict[str, Any]] = []
    valid_moistures: List[float] = []
    soil_temps: List[float] = []

    for z in zones:
        crop = db.query(Crop).filter(Crop.zone_id == z.id).first()
        m_reading = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_moisture")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        t_reading = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_temperature")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        ph_reading = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_ph")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        ec_reading = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_ec")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        device = (
            db.query(Device)
            .filter(Device.zone_id == z.id, Device.device_type.in_(["drip_valve", "sprinkler_pump"]))
            .first()
        )
        if m_reading and m_reading.is_valid:
            valid_moistures.append(m_reading.value)
        if t_reading and t_reading.is_valid:
            soil_temps.append(t_reading.value)

        zone_cards.append(
            {
                "id": z.id,
                "name": z.name,
                "area_acres": z.area_acres,
                "irrigation_enabled": z.irrigation_enabled,
                "crop": {
                    "id": crop.id,
                    "name": crop.name,
                    "variety": crop.variety,
                    "growth_stage": crop.growth_stage,
                    "min_moisture_pct": crop.min_moisture_pct,
                    "target_moisture_pct": crop.target_moisture_pct,
                    "preferred_irrigation": crop.preferred_irrigation,
                    "health_score": crop.health_score,
                }
                if crop
                else None,
                "soil_moisture": m_reading.value if m_reading else None,
                "moisture_valid": m_reading.is_valid if m_reading else False,
                "soil_temperature": t_reading.value if t_reading else None,
                "fertility_supported": bool(ph_reading or ec_reading),
                "soil_ph": ph_reading.value if ph_reading else None,
                "soil_ec": ec_reading.value if ec_reading else None,
                "device_name": device.name if device else None,
                "device_state": device.state if device else "unknown",
                "device_status": device.status if device else "offline",
                "is_simulated": True,
            }
        )

    energy = (
        db.query(EnergyRecord)
        .filter(EnergyRecord.farm_id == farm.id)
        .order_by(EnergyRecord.recorded_at.desc())
        .first()
    )
    drone = db.query(Device).filter(Device.farm_id == farm.id, Device.device_type == "drone").first()
    recent_decisions = (
        db.query(AIDecision)
        .filter(AIDecision.farm_id == farm.id)
        .order_by(AIDecision.created_at.desc())
        .limit(6)
        .all()
    )
    security_alerts = (
        db.query(SecurityEvent)
        .filter(SecurityEvent.farm_id == farm.id)
        .order_by(SecurityEvent.detected_at.desc())
        .limit(5)
        .all()
    )
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .count()
    )
    active_irrigations = (
        db.query(IrrigationRecord)
        .filter(IrrigationRecord.farm_id == farm.id, IrrigationRecord.status == "active")
        .count()
    )

    avg_moisture = round(sum(valid_moistures) / len(valid_moistures), 1) if valid_moistures else 0.0
    avg_temp = round(sum(soil_temps) / len(soil_temps), 1) if soil_temps else 26.5
    health_score = round(min(99.0, max(50.0, 84.0 + (avg_moisture - 45.0) * 0.2 - len(security_alerts) * 1.5)), 1)

    return {
        "is_simulated": True,
        "farm": {
            "id": farm.id,
            "name": farm.name,
            "location": farm.location,
            "autonomous_mode": farm.autonomous_mode,
            "emergency_stop": farm.emergency_stop,
            "power_policy": farm.power_policy,
            "water_tank_liters": farm.water_tank_liters,
            "water_tank_capacity_liters": farm.water_tank_capacity_liters,
        },
        "health_score": health_score,
        "avg_soil_moisture": avg_moisture,
        "avg_soil_temperature": avg_temp,
        "active_irrigations": active_irrigations,
        "energy": {
            "battery_pct": energy.battery_pct if energy else 82.0,
            "battery_voltage": energy.battery_voltage if energy else 13.4,
            "solar_charging": energy.solar_charging if energy else True,
            "solar_watts": energy.solar_watts if energy else 185.0,
            "consumption_watts": energy.consumption_watts if energy else 42.0,
            "is_simulated": True,
        },
        "weather": weather,
        "drone": {
            "name": drone.name if drone else "AgriScout Virtual Drone",
            "status": drone.status if drone else "online",
            "state": drone.state if drone else "standby",
            "is_simulated": True,
        },
        "zones": zone_cards,
        "recent_ai_activities": [
            {
                "id": d.id,
                "outcome": d.outcome,
                "step_observe": d.step_observe,
                "step_analyse": d.step_analyse,
                "step_decide": d.step_decide,
                "step_validate": d.step_validate,
                "step_execute": d.step_execute,
                "step_verify": d.step_verify,
                "step_report": d.step_report,
                "is_simulated": d.is_simulated,
                "created_at": d.created_at.isoformat(),
            }
            for d in recent_decisions
        ],
        "security_alerts": [
            {
                "id": s.id,
                "event_type": s.event_type,
                "confidence": s.confidence,
                "detection_source": s.detection_source,
                "alert_activated": s.alert_activated,
                "notes": s.notes,
                "is_simulated": s.is_simulated,
                "detected_at": s.detected_at.isoformat(),
            }
            for s in security_alerts
        ],
        "unread_notifications": unread_notifications,
        "hardware_bridge": mqtt_bridge.get_status(),
    }


# --- AI Engine & Control ---
@router.post("/ai/run-cycle")
async def run_ai_cycle(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    weather = await weather_service.get_current_weather(simulator.weather_state)
    decisions = ai_engine.run_cycle(db, farm.id, weather)
    await ws_manager.broadcast({"type": "ai_cycle", "decisions": decisions, "is_simulated": True})
    return {"status": "completed", "decisions": decisions, "is_simulated": True}


@router.get("/ai/decisions")
def list_ai_decisions(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    rows = db.query(AIDecision).filter(AIDecision.farm_id == farm.id).order_by(AIDecision.created_at.desc()).limit(30).all()
    return {
        "decisions": [
            {
                "id": d.id,
                "zone_id": d.zone_id,
                "outcome": d.outcome,
                "step_observe": d.step_observe,
                "step_analyse": d.step_analyse,
                "step_decide": d.step_decide,
                "step_validate": d.step_validate,
                "step_execute": d.step_execute,
                "step_verify": d.step_verify,
                "step_report": d.step_report,
                "is_simulated": d.is_simulated,
                "created_at": d.created_at.isoformat(),
            }
            for d in rows
        ]
    }


@router.post("/ai/toggle-autonomous")
def toggle_autonomous(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    farm.autonomous_mode = not farm.autonomous_mode
    db.commit()
    return {"autonomous_mode": farm.autonomous_mode}


@router.post("/ai/emergency-stop")
async def toggle_emergency_stop(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    farm.emergency_stop = not farm.emergency_stop
    if farm.emergency_stop:
        # Immediately halt all active irrigation & non-safety actuators
        for rec in db.query(IrrigationRecord).filter(IrrigationRecord.farm_id == farm.id, IrrigationRecord.status == "active").all():
            rec.status = "stopped_emergency"
            rec.ended_at = datetime.now(timezone.utc)
        for dev in db.query(Device).filter(Device.farm_id == farm.id, Device.device_type.in_(["drip_valve", "sprinkler_pump"])).all():
            if dev.status == "online":
                dev.state = "idle"
            db.add(
                DeviceCommand(
                    device_id=dev.id,
                    command="EMERGENCY_STOP",
                    issued_by="safety_interlock",
                    status="executed",
                    reason="Farmer activated Emergency Stop",
                    is_simulated=dev.is_simulated,
                )
            )
    db.commit()
    await ws_manager.broadcast({"type": "emergency_stop", "emergency_stop": farm.emergency_stop})
    return {"emergency_stop": farm.emergency_stop}


@router.get("/ai/rules")
def get_rules(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    rules = db.query(AutomationRule).filter(AutomationRule.farm_id == farm.id).all()
    return {
        "rules": [
            {
                "id": r.id,
                "name": r.name,
                "module": r.module,
                "enabled": r.enabled,
                "cooldown_seconds": r.cooldown_seconds,
                "hysteresis_pct": r.hysteresis_pct,
                "condition_json": r.condition_json,
            }
            for r in rules
        ]
    }


# --- Soil Intelligence ---
@router.get("/soil")
def get_soil_intelligence(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
    sensors = db.query(Sensor).filter(Sensor.farm_id == farm.id, Sensor.sensor_type.in_(["soil_moisture", "soil_ph_ec"])).all()
    result_zones: List[Dict[str, Any]] = []
    for z in zones:
        crop = db.query(Crop).filter(Crop.zone_id == z.id).first()
        history = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_moisture")
            .order_by(SensorReading.recorded_at.desc())
            .limit(12)
            .all()
        )
        ph = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_ph")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        ec = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_ec")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        fertility_sensor = db.query(Sensor).filter(Sensor.zone_id == z.id, Sensor.supports_fertility.is_(True)).first()
        result_zones.append(
            {
                "zone_id": z.id,
                "zone_name": z.name,
                "crop_name": crop.name if crop else "Unassigned",
                "target_moisture_pct": crop.target_moisture_pct if crop else 60.0,
                "min_moisture_pct": crop.min_moisture_pct if crop else 40.0,
                "current_moisture": history[0].value if history else None,
                "is_valid": history[0].is_valid if history else False,
                "fertility_supported": fertility_sensor is not None,
                "fertility_note": "Measured via dedicated pH/EC sensor" if fertility_sensor else "Ordinary moisture sensor installed — fertility requires pH/EC sensor",
                "soil_ph": ph.value if ph else None,
                "soil_ec": ec.value if ec else None,
                "moisture_history": [{"value": h.value, "recorded_at": h.recorded_at.isoformat(), "is_valid": h.is_valid} for h in reversed(history)],
            }
        )
    return {
        "is_simulated": True,
        "sensors": [
            {
                "id": s.id,
                "name": s.name,
                "status": s.status,
                "supports_fertility": s.supports_fertility,
                "is_simulated": s.is_simulated,
            }
            for s in sensors
        ],
        "zones": result_zones,
    }


# --- Irrigation ---
@router.get("/irrigation")
def get_irrigation(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    devices = db.query(Device).filter(Device.farm_id == farm.id, Device.device_type.in_(["drip_valve", "sprinkler_pump"])).all()
    history = db.query(IrrigationRecord).filter(IrrigationRecord.farm_id == farm.id).order_by(IrrigationRecord.started_at.desc()).limit(20).all()
    return {
        "is_simulated": True,
        "emergency_stop": farm.emergency_stop,
        "water_tank_liters": farm.water_tank_liters,
        "water_tank_capacity_liters": farm.water_tank_capacity_liters,
        "controllers": [
            {
                "id": d.id,
                "zone_id": d.zone_id,
                "name": d.name,
                "device_type": d.device_type,
                "state": d.state,
                "status": d.status,
                "max_run_seconds": d.max_run_seconds,
                "is_simulated": d.is_simulated,
            }
            for d in devices
        ],
        "history": [
            {
                "id": h.id,
                "zone_id": h.zone_id,
                "system_type": h.system_type,
                "duration_seconds": h.duration_seconds,
                "water_liters": h.water_liters,
                "trigger_source": h.trigger_source,
                "status": h.status,
                "is_simulated": h.is_simulated,
                "started_at": h.started_at.isoformat(),
            }
            for h in history
        ],
    }


@router.post("/irrigation/control")
def control_irrigation(req: IrrigationControlRequest, farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    if req.action == "start" and farm.emergency_stop:
        raise HTTPException(status_code=400, detail="Blocked by Emergency Stop safety interlock.")
    if req.action == "start" and farm.water_tank_liters < 200:
        raise HTTPException(status_code=400, detail="Blocked: Water tank level below safety minimum (200L).")

    device = db.query(Device).filter(Device.zone_id == req.zone_id, Device.device_type.in_(["drip_valve", "sprinkler_pump"])).first()
    if not device:
        raise HTTPException(status_code=404, detail="Irrigation controller not found for zone")
    if device.status != "online":
        raise HTTPException(status_code=400, detail=f"Blocked: {device.name} is offline")

    sys_type = req.system_type or ("sprinkler" if device.device_type == "sprinkler_pump" else "drip")
    if req.action == "start":
        device.state = "running"
        device.last_activated_at = datetime.now(timezone.utc)
        db.add(
            IrrigationRecord(
                farm_id=farm.id,
                zone_id=req.zone_id,
                system_type=sys_type,
                duration_seconds=0,
                water_liters=0.0,
                trigger_source="farmer_manual",
                status="active",
                is_simulated=True,
            )
        )
    else:
        device.state = "idle"
        for rec in db.query(IrrigationRecord).filter(IrrigationRecord.zone_id == req.zone_id, IrrigationRecord.status == "active").all():
            rec.status = "completed"
            rec.ended_at = datetime.now(timezone.utc)

    db.add(
        DeviceCommand(
            device_id=device.id,
            command=f"MANUAL_{req.action.upper()}",
            issued_by="farmer_manual",
            status="executed",
            reason="Manual control from mobile app",
            is_simulated=device.is_simulated,
        )
    )
    db.commit()
    return {"status": "ok", "device_state": device.state, "is_simulated": True}


# --- Drone Intelligence ---
@router.get("/drone")
def get_drone_status(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    drone = db.query(Device).filter(Device.farm_id == farm.id, Device.device_type == "drone").first()
    missions = db.query(DroneRecord).filter(DroneRecord.farm_id == farm.id).order_by(DroneRecord.created_at.desc()).limit(15).all()
    return {
        "is_simulated": True,
        "compliance_notice": "Virtual Drone Simulator. Real-world deployment requires human authorization and local aviation compliance.",
        "drone": {
            "name": drone.name if drone else "AgriScout Virtual Drone",
            "status": drone.status if drone else "online",
            "state": drone.state if drone else "standby",
            "battery_pct": missions[0].battery_pct if missions else 94.0,
        },
        "missions": [
            {
                "id": m.id,
                "mission_name": m.mission_name,
                "mission_type": m.mission_type,
                "authorized_by_human": m.authorized_by_human,
                "battery_pct": m.battery_pct,
                "status": m.status,
                "findings_summary": m.findings_summary,
                "is_simulated": m.is_simulated,
                "created_at": m.created_at.isoformat(),
            }
            for m in missions
        ],
    }


@router.post("/drone/mission")
def launch_drone_mission(req: DroneMissionRequest, farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    if not req.authorized_by_human:
        raise HTTPException(
            status_code=400,
            detail="Aviation Safety Rule: Human operator authorization is mandatory before initiating any drone mission.",
        )
    if farm.emergency_stop:
        raise HTTPException(status_code=400, detail="Blocked by Emergency Stop.")

    mission = DroneRecord(
        farm_id=farm.id,
        mission_name=req.mission_name,
        mission_type=req.mission_type,
        authorized_by_human=True,
        battery_pct=88.0,
        status="completed",
        findings_summary=f"[SIMULATED] {req.mission_type.replace('_', ' ').title()} completed safely under visual line-of-sight rules. Crop canopy uniform; irrigation uniformity 94%.",
        is_simulated=True,
    )
    db.add(mission)
    db.commit()
    db.refresh(mission)
    return {"status": "completed", "mission_id": mission.id, "findings_summary": mission.findings_summary, "is_simulated": True}


# --- Farm Security ---
@router.get("/security")
def get_security(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    events = db.query(SecurityEvent).filter(SecurityEvent.farm_id == farm.id).order_by(SecurityEvent.detected_at.desc()).limit(25).all()
    siren = db.query(Device).filter(Device.farm_id == farm.id, Device.device_type == "security_siren").first()
    return {
        "is_simulated": True,
        "camera_note": "Snake/rat classification uses simulated Edge AI Camera model; ordinary PIR motion sensors alone cannot reliably identify snakes.",
        "deterrent_device": {
            "name": siren.name if siren else "Non-Harmful Acoustic Deterrent",
            "state": siren.state if siren else "armed",
            "status": siren.status if siren else "online",
        },
        "events": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "confidence": e.confidence,
                "detection_source": e.detection_source,
                "alert_activated": e.alert_activated,
                "notes": e.notes,
                "is_simulated": e.is_simulated,
                "detected_at": e.detected_at.isoformat(),
            }
            for e in events
        ],
    }


@router.post("/security/deterrent")
def toggle_deterrent(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    siren = db.query(Device).filter(Device.farm_id == farm.id, Device.device_type == "security_siren").first()
    if not siren:
        raise HTTPException(status_code=404, detail="Deterrent device not found")
    siren.state = "armed" if siren.state == "alert_active" else "alert_active"
    db.commit()
    return {"state": siren.state, "is_simulated": True}


# --- Solar & Battery ---
@router.get("/energy")
def get_energy(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    records = db.query(EnergyRecord).filter(EnergyRecord.farm_id == farm.id).order_by(EnergyRecord.recorded_at.desc()).limit(20).all()
    latest = records[0] if records else None
    return {
        "is_simulated": True,
        "power_policy": farm.power_policy,
        "safety_note": "Critical safety interlocks and security alerts are never disabled to conserve power.",
        "current": {
            "battery_pct": latest.battery_pct if latest else 82.0,
            "battery_voltage": latest.battery_voltage if latest else 13.4,
            "solar_charging": latest.solar_charging if latest else True,
            "solar_watts": latest.solar_watts if latest else 185.0,
            "consumption_watts": latest.consumption_watts if latest else 42.0,
        },
        "history": [
            {
                "battery_pct": r.battery_pct,
                "solar_watts": r.solar_watts,
                "consumption_watts": r.consumption_watts,
                "recorded_at": r.recorded_at.isoformat(),
            }
            for r in reversed(records)
        ],
    }


@router.post("/energy/policy")
def set_power_policy(req: PowerPolicyRequest, farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    farm.power_policy = req.policy
    db.commit()
    return {"power_policy": farm.power_policy}


# --- Weather ---
@router.get("/weather")
async def get_weather():
    return await weather_service.get_current_weather(simulator.weather_state)


# --- AI Assistant & Daily Reports ---
@router.post("/assistant/chat")
async def chat_assistant(req: AssistantQueryRequest, farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    weather = await weather_service.get_current_weather(simulator.weather_state)
    return answer_farmer_query(db, farm, req.message, weather)


@router.post("/reports/daily")
async def create_daily_report(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    weather = await weather_service.get_current_weather(simulator.weather_state)
    rep = generate_daily_report(db, farm, weather)
    return {"id": rep.id, "summary_text": rep.summary_text, "health_score": rep.health_score, "is_simulated": True}


# --- Crops ---
@router.get("/crops")
def list_crops(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
    items = []
    for z in zones:
        for c in db.query(Crop).filter(Crop.zone_id == z.id).all():
            items.append(
                {
                    "id": c.id,
                    "zone_id": z.id,
                    "zone_name": z.name,
                    "name": c.name,
                    "variety": c.variety,
                    "area_acres": c.area_acres,
                    "planting_date": c.planting_date.isoformat(),
                    "growth_stage": c.growth_stage,
                    "min_moisture_pct": c.min_moisture_pct,
                    "target_moisture_pct": c.target_moisture_pct,
                    "max_moisture_pct": c.max_moisture_pct,
                    "preferred_irrigation": c.preferred_irrigation,
                    "health_score": c.health_score,
                }
            )
    return {"crops": items, "zones": [{"id": z.id, "name": z.name} for z in zones]}


@router.post("/crops")
def add_crop(req: CropCreateRequest, farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    zone = db.query(FarmZone).filter(FarmZone.id == req.zone_id, FarmZone.farm_id == farm.id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Farm zone not found")
    crop = Crop(**req.model_dump())
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return {"id": crop.id, "name": crop.name}


# --- Notifications ---
@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(30).all()
    return {
        "notifications": [
            {
                "id": n.id,
                "category": n.category,
                "severity": n.severity,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "is_simulated": n.is_simulated,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ]
    }


@router.post("/notifications/read-all")
def mark_notifications_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).update({"is_read": True})
    db.commit()
    return {"status": "ok"}


# --- Account & Settings ---
@router.get("/account")
def get_account(user: User = Depends(get_current_user), farm: Farm = Depends(get_user_farm)):
    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "phone": user.phone,
            "preferred_language": user.preferred_language,
            "notification_prefs": user.notification_prefs,
        },
        "farm": {
            "id": farm.id,
            "name": farm.name,
            "location": farm.location,
            "total_area_acres": farm.total_area_acres,
        },
        "hardware_bridge": mqtt_bridge.get_status(),
    }


@router.patch("/account")
def update_account(req: AccountUpdateRequest, user: User = Depends(get_current_user), farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    if req.full_name is not None:
        user.full_name = req.full_name
    if req.phone is not None:
        user.phone = req.phone
    if req.preferred_language is not None:
        user.preferred_language = req.preferred_language
    if req.notification_prefs is not None:
        user.notification_prefs = req.notification_prefs
    if req.farm_name is not None:
        farm.name = req.farm_name
    if req.farm_location is not None:
        farm.location = req.farm_location
    db.commit()
    return {"status": "updated", "preferred_language": user.preferred_language}


# --- Virtual Farm Simulator ---
@router.get("/simulator/status")
def get_simulator_status():
    return {
        "speed": simulator.speed_multiplier,
        "battery_pct": simulator.battery_pct,
        "solar_charging": simulator.solar_charging,
        "weather": simulator.weather_state,
        "sensor_fault_injected": simulator.sensor_fault_injected,
        "is_simulated": True,
    }


@router.post("/simulator/speed")
def set_simulator_speed(req: SpeedRequest):
    return {"speed": simulator.set_speed(req.speed)}


@router.post("/simulator/trigger")
async def trigger_sim_event(req: SimulatorTriggerRequest, farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    res = simulator.trigger_event(db, farm.id, req.event, req.zone_id)
    if "error" in res:
        raise HTTPException(status_code=400, detail=res["error"])
    weather = await weather_service.get_current_weather(simulator.weather_state)
    decisions = ai_engine.run_cycle(db, farm.id, weather)
    await ws_manager.broadcast({"type": "simulator_event", "result": res, "decisions": decisions})
    return {"simulation": res, "ai_decisions": decisions}


@router.post("/simulator/tick")
async def tick_simulator(farm: Farm = Depends(get_user_farm), db: Session = Depends(get_db)):
    tick_res = simulator.step(db, farm.id)
    weather = await weather_service.get_current_weather(simulator.weather_state)
    decisions = ai_engine.run_cycle(db, farm.id, weather)
    await ws_manager.broadcast({"type": "tick", "telemetry": tick_res, "decisions": decisions})
    return {"telemetry": tick_res, "decisions": decisions}
