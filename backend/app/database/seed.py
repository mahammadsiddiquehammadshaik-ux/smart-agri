"""Database seeding for SMART AGRI demo farm, zones, crops, sensors, devices, and rules."""

from datetime import date, timedelta
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.models import (
    AutomationRule,
    Crop,
    Device,
    DroneRecord,
    EnergyRecord,
    Farm,
    FarmZone,
    Sensor,
    SensorReading,
    User,
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_database(db: Session) -> dict:
    """Populate initial demo farm data if database is empty."""
    existing_user = db.query(User).filter(User.email == "farmer@smartagri.ai").first()
    if existing_user:
        farm = db.query(Farm).filter(Farm.user_id == existing_user.id).first()
        return {"user_id": existing_user.id, "farm_id": farm.id if farm else None}

    user = User(
        email="farmer@smartagri.ai",
        full_name="Rajeshwar Reddy",
        phone="+91-98480-12345",
        preferred_language="en",
        password_hash=pwd_context.hash("SmartAgri@2026"),
    )
    db.add(user)
    db.flush()

    farm = Farm(
        user_id=user.id,
        name="GreenPulse Autonomous Farm",
        location="Telangana, India",
        total_area_acres=6.5,
        autonomous_mode=True,
        emergency_stop=False,
        power_policy="balanced",
        water_tank_liters=7200.0,
        water_tank_capacity_liters=10000.0,
    )
    db.add(farm)
    db.flush()

    # 3 Crop Zones with independent crop parameters
    zone_a = FarmZone(farm_id=farm.id, name="Zone A — North Paddy", area_acres=2.5, irrigation_enabled=True)
    zone_b = FarmZone(farm_id=farm.id, name="Zone B — Drip Tomato", area_acres=2.0, irrigation_enabled=True)
    zone_c = FarmZone(farm_id=farm.id, name="Zone C — Cotton Block", area_acres=2.0, irrigation_enabled=True)
    db.add_all([zone_a, zone_b, zone_c])
    db.flush()

    today = date.today()
    crops = [
        Crop(
            zone_id=zone_a.id,
            name="Paddy Rice",
            variety="BPT-5204 (Sona Masoori)",
            area_acres=2.5,
            planting_date=today - timedelta(days=42),
            growth_stage="Vegetative Tillering",
            min_moisture_pct=55.0,
            target_moisture_pct=72.0,
            max_moisture_pct=88.0,
            preferred_irrigation="sprinkler",
            health_score=94.0,
        ),
        Crop(
            zone_id=zone_b.id,
            name="Tomato",
            variety="Arka Rakshak F1",
            area_acres=2.0,
            planting_date=today - timedelta(days=28),
            growth_stage="Flowering & Fruit Set",
            min_moisture_pct=42.0,
            target_moisture_pct=60.0,
            max_moisture_pct=75.0,
            preferred_irrigation="drip",
            health_score=91.0,
        ),
        Crop(
            zone_id=zone_c.id,
            name="Cotton",
            variety="Bt-BG II Hybrid",
            area_acres=2.0,
            planting_date=today - timedelta(days=55),
            growth_stage="Boll Formation",
            min_moisture_pct=35.0,
            target_moisture_pct=52.0,
            max_moisture_pct=70.0,
            preferred_irrigation="drip",
            health_score=89.0,
        ),
    ]
    db.add_all(crops)

    # Sensors — note: ordinary moisture sensors have supports_fertility=False
    sensors = [
        Sensor(
            farm_id=farm.id,
            zone_id=zone_a.id,
            name="ESP32-Soil-A1 (Moisture/Temp)",
            sensor_type="soil_moisture",
            hardware_id="SIM-ESP32-A1",
            is_simulated=True,
            supports_fertility=False,
        ),
        Sensor(
            farm_id=farm.id,
            zone_id=zone_b.id,
            name="ESP32-Soil-B1 (Moisture/Temp)",
            sensor_type="soil_moisture",
            hardware_id="SIM-ESP32-B1",
            is_simulated=True,
            supports_fertility=False,
        ),
        Sensor(
            farm_id=farm.id,
            zone_id=zone_b.id,
            name="ESP32-Fertility-B2 (pH & EC)",
            sensor_type="soil_ph_ec",
            hardware_id="SIM-ESP32-F2",
            is_simulated=True,
            supports_fertility=True,
        ),
        Sensor(
            farm_id=farm.id,
            zone_id=zone_c.id,
            name="ESP32-Soil-C1 (Moisture/Temp)",
            sensor_type="soil_moisture",
            hardware_id="SIM-ESP32-C1",
            is_simulated=True,
            supports_fertility=False,
        ),
        Sensor(
            farm_id=farm.id,
            name="Perimeter PIR Motion Node",
            sensor_type="motion",
            hardware_id="SIM-PIR-01",
            is_simulated=True,
            supports_fertility=False,
        ),
        Sensor(
            farm_id=farm.id,
            name="Edge AI Camera Node (Wildlife)",
            sensor_type="camera_ai",
            hardware_id="SIM-CAM-01",
            is_simulated=True,
            supports_fertility=False,
        ),
    ]
    db.add_all(sensors)
    db.flush()

    # Initial sensor readings
    initial_readings = [
        SensorReading(sensor_id=sensors[0].id, zone_id=zone_a.id, metric_name="soil_moisture", value=64.0, unit="%", is_simulated=True),
        SensorReading(sensor_id=sensors[0].id, zone_id=zone_a.id, metric_name="soil_temperature", value=26.4, unit="°C", is_simulated=True),
        SensorReading(sensor_id=sensors[1].id, zone_id=zone_b.id, metric_name="soil_moisture", value=48.5, unit="%", is_simulated=True),
        SensorReading(sensor_id=sensors[1].id, zone_id=zone_b.id, metric_name="soil_temperature", value=27.1, unit="°C", is_simulated=True),
        SensorReading(sensor_id=sensors[2].id, zone_id=zone_b.id, metric_name="soil_ph", value=6.6, unit="pH", is_simulated=True),
        SensorReading(sensor_id=sensors[2].id, zone_id=zone_b.id, metric_name="soil_ec", value=1.42, unit="dS/m", is_simulated=True),
        SensorReading(sensor_id=sensors[3].id, zone_id=zone_c.id, metric_name="soil_moisture", value=44.0, unit="%", is_simulated=True),
        SensorReading(sensor_id=sensors[3].id, zone_id=zone_c.id, metric_name="soil_temperature", value=28.0, unit="°C", is_simulated=True),
    ]
    db.add_all(initial_readings)

    # Devices
    devices = [
        Device(
            farm_id=farm.id,
            zone_id=zone_a.id,
            name="Zone A Sprinkler Pump",
            device_type="sprinkler_pump",
            state="idle",
            status="online",
            is_simulated=True,
            max_run_seconds=1200,
        ),
        Device(
            farm_id=farm.id,
            zone_id=zone_b.id,
            name="Zone B Drip Valve",
            device_type="drip_valve",
            state="idle",
            status="online",
            is_simulated=True,
            max_run_seconds=1800,
        ),
        Device(
            farm_id=farm.id,
            zone_id=zone_c.id,
            name="Zone C Drip Valve",
            device_type="drip_valve",
            state="idle",
            status="online",
            is_simulated=True,
            max_run_seconds=1800,
        ),
        Device(
            farm_id=farm.id,
            name="AgriScout Virtual Drone",
            device_type="drone",
            state="standby",
            status="online",
            is_simulated=True,
            max_run_seconds=900,
        ),
        Device(
            farm_id=farm.id,
            name="Non-Harmful Acoustic Deterrent",
            device_type="security_siren",
            state="armed",
            status="online",
            is_simulated=True,
            max_run_seconds=30,
        ),
        Device(
            farm_id=farm.id,
            name="Solar MPPT Charge Controller",
            device_type="solar_controller",
            state="charging",
            status="online",
            is_simulated=True,
            max_run_seconds=86400,
        ),
    ]
    db.add_all(devices)

    # Automation Rules
    rules = [
        AutomationRule(
            farm_id=farm.id,
            name="Crop-Aware Autonomous Irrigation",
            module="irrigation",
            enabled=True,
            condition_json={"rain_probability_max_pct": 65, "min_water_tank_liters": 300, "min_battery_pct": 18},
            action_json={"action": "activate_zone_irrigation"},
            cooldown_seconds=180,
            hysteresis_pct=5.0,
        ),
        AutomationRule(
            farm_id=farm.id,
            name="Low Battery Power Conservation",
            module="energy",
            enabled=True,
            condition_json={"low_battery_threshold_pct": 25},
            action_json={"action": "conserve_nonessential_loads", "preserve_safety": True},
            cooldown_seconds=300,
            hysteresis_pct=4.0,
        ),
        AutomationRule(
            farm_id=farm.id,
            name="Non-Harmful Wildlife Deterrent",
            module="security",
            enabled=True,
            condition_json={"min_confidence": 0.70},
            action_json={"action": "activate_non_harmful_alert", "notify_farmer": True},
            cooldown_seconds=60,
            hysteresis_pct=0.0,
        ),
    ]
    db.add_all(rules)

    # Initial Energy & Drone records
    db.add(
        EnergyRecord(
            farm_id=farm.id,
            battery_pct=82.0,
            battery_voltage=13.4,
            solar_charging=True,
            solar_watts=185.0,
            consumption_watts=42.0,
            power_policy="balanced",
            is_simulated=True,
        )
    )
    db.add(
        DroneRecord(
            farm_id=farm.id,
            mission_name="Morning NDVI Field Survey",
            mission_type="field_mapping",
            authorized_by_human=True,
            battery_pct=94.0,
            status="completed",
            findings_summary="[SIMULATED] All 3 zones mapped. Zone B shows mild edge dryness; no pest clusters detected.",
            is_simulated=True,
        )
    )

    db.commit()
    return {"user_id": user.id, "farm_id": farm.id}
