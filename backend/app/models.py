"""SQLAlchemy ORM models for SMART AGRI."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    preferred_language = Column(String(10), nullable=False, default="en")
    password_hash = Column(String(255), nullable=False)
    notification_prefs = Column(
        JSON,
        nullable=False,
        default=lambda: {
            "low_moisture": True,
            "irrigation_completed": True,
            "low_battery": True,
            "device_offline": True,
            "animal_detection": True,
            "heavy_rainfall": True,
            "sensor_failure": True,
            "ai_errors": True,
        },
    )
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)

    farms = relationship("Farm", back_populates="owner", cascade="all, delete-orphan")


class Farm(Base):
    __tablename__ = "farms"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    location = Column(String(255), nullable=False)
    total_area_acres = Column(Float, nullable=False, default=5.0)
    autonomous_mode = Column(Boolean, nullable=False, default=True)
    emergency_stop = Column(Boolean, nullable=False, default=False)
    power_policy = Column(String(50), nullable=False, default="balanced")
    water_tank_liters = Column(Float, nullable=False, default=6500.0)
    water_tank_capacity_liters = Column(Float, nullable=False, default=10000.0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)

    owner = relationship("User", back_populates="farms")
    zones = relationship("FarmZone", back_populates="farm", cascade="all, delete-orphan")


class FarmZone(Base):
    __tablename__ = "farm_zones"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    area_acres = Column(Float, nullable=False, default=1.5)
    irrigation_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)

    farm = relationship("Farm", back_populates="zones")
    crops = relationship("Crop", back_populates="zone", cascade="all, delete-orphan")


class Crop(Base):
    __tablename__ = "crops"

    id = Column(String(36), primary_key=True, default=_uuid)
    zone_id = Column(String(36), ForeignKey("farm_zones.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(120), nullable=False)
    variety = Column(String(120), nullable=False)
    area_acres = Column(Float, nullable=False)
    planting_date = Column(Date, nullable=False)
    growth_stage = Column(String(80), nullable=False)
    min_moisture_pct = Column(Float, nullable=False, default=40.0)
    target_moisture_pct = Column(Float, nullable=False, default=60.0)
    max_moisture_pct = Column(Float, nullable=False, default=80.0)
    preferred_irrigation = Column(String(20), nullable=False, default="drip")
    health_score = Column(Float, nullable=False, default=92.0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)

    zone = relationship("FarmZone", back_populates="crops")


class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    zone_id = Column(String(36), ForeignKey("farm_zones.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(120), nullable=False)
    sensor_type = Column(String(50), nullable=False)
    hardware_id = Column(String(120), nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    status = Column(String(20), nullable=False, default="online")
    supports_fertility = Column(Boolean, nullable=False, default=False)
    last_seen_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(String(36), primary_key=True, default=_uuid)
    sensor_id = Column(String(36), ForeignKey("sensors.id", ondelete="CASCADE"), nullable=False)
    zone_id = Column(String(36), ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True)
    metric_name = Column(String(60), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)
    is_valid = Column(Boolean, nullable=False, default=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class Device(Base):
    __tablename__ = "devices"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    zone_id = Column(String(36), ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(120), nullable=False)
    device_type = Column(String(50), nullable=False)
    state = Column(String(30), nullable=False, default="idle")
    status = Column(String(20), nullable=False, default="online")
    is_simulated = Column(Boolean, nullable=False, default=True)
    max_run_seconds = Column(Integer, nullable=False, default=1800)
    last_activated_at = Column(DateTime(timezone=True), nullable=True)


class DeviceCommand(Base):
    __tablename__ = "device_commands"

    id = Column(String(36), primary_key=True, default=_uuid)
    device_id = Column(String(36), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    command = Column(String(60), nullable=False)
    issued_by = Column(String(50), nullable=False)
    status = Column(String(30), nullable=False, default="executed")
    reason = Column(Text, nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class AutomationRule(Base):
    __tablename__ = "automation_rules"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(150), nullable=False)
    module = Column(String(50), nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    condition_json = Column(JSON, nullable=False)
    action_json = Column(JSON, nullable=False)
    cooldown_seconds = Column(Integer, nullable=False, default=300)
    hysteresis_pct = Column(Float, nullable=False, default=5.0)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)


class AIDecision(Base):
    __tablename__ = "ai_decisions"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    zone_id = Column(String(36), ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True)
    step_observe = Column(Text, nullable=False)
    step_analyse = Column(Text, nullable=False)
    step_decide = Column(Text, nullable=False)
    step_validate = Column(Text, nullable=False)
    step_execute = Column(Text, nullable=False)
    step_verify = Column(Text, nullable=False)
    step_report = Column(Text, nullable=False)
    outcome = Column(String(40), nullable=False)
    is_simulated = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class IrrigationRecord(Base):
    __tablename__ = "irrigation_records"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    zone_id = Column(String(36), ForeignKey("farm_zones.id", ondelete="CASCADE"), nullable=False)
    system_type = Column(String(20), nullable=False)
    duration_seconds = Column(Integer, nullable=False, default=0)
    water_liters = Column(Float, nullable=False, default=0.0)
    trigger_source = Column(String(40), nullable=False)
    status = Column(String(30), nullable=False, default="active")
    is_simulated = Column(Boolean, nullable=False, default=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    ended_at = Column(DateTime(timezone=True), nullable=True)


class SecurityEvent(Base):
    __tablename__ = "security_events"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    sensor_id = Column(String(36), ForeignKey("sensors.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(50), nullable=False)
    confidence = Column(Float, nullable=False, default=0.0)
    detection_source = Column(String(60), nullable=False)
    alert_activated = Column(Boolean, nullable=False, default=False)
    notes = Column(Text, nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    detected_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class DroneRecord(Base):
    __tablename__ = "drone_records"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    mission_name = Column(String(120), nullable=False)
    mission_type = Column(String(50), nullable=False)
    authorized_by_human = Column(Boolean, nullable=False, default=False)
    battery_pct = Column(Float, nullable=False, default=100.0)
    status = Column(String(30), nullable=False, default="standby")
    findings_summary = Column(Text, nullable=True)
    is_simulated = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class EnergyRecord(Base):
    __tablename__ = "energy_records"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    battery_pct = Column(Float, nullable=False)
    battery_voltage = Column(Float, nullable=False)
    solar_charging = Column(Boolean, nullable=False)
    solar_watts = Column(Float, nullable=False)
    consumption_watts = Column(Float, nullable=False)
    power_policy = Column(String(40), nullable=False, default="balanced")
    is_simulated = Column(Boolean, nullable=False, default=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False)
    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)
    is_simulated = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id = Column(String(36), primary_key=True, default=_uuid)
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    report_date = Column(Date, nullable=False)
    health_score = Column(Float, nullable=False)
    water_used_liters = Column(Float, nullable=False)
    ai_actions_count = Column(Integer, nullable=False)
    security_alerts_count = Column(Integer, nullable=False)
    summary_text = Column(Text, nullable=False)
    is_simulated = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
