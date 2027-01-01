"""Configurable automation rules evaluator with hysteresis and cooldowns."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.models import AutomationRule, Crop, Device, Farm, FarmZone


def _ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def is_cooldown_active(rule: Optional[AutomationRule]) -> bool:
    """Prevent rapid repeated switching by enforcing rule cooldown."""
    if not rule or not rule.last_triggered_at:
        return False
    last_dt = _ensure_aware(rule.last_triggered_at)
    elapsed = (datetime.now(timezone.utc) - last_dt).total_seconds()
    return elapsed < rule.cooldown_seconds


def evaluate_irrigation_need(
    farm: Farm,
    zone: FarmZone,
    crop: Optional[Crop],
    moisture_pct: Optional[float],
    reading_valid: bool,
    weather: Dict[str, Any],
    device: Optional[Device],
    battery_pct: float,
    rule: Optional[AutomationRule],
) -> Dict[str, Any]:
    """Evaluate whether a zone requires irrigation and passes all safety rules."""
    if farm.emergency_stop:
        return {"should_irrigate": False, "outcome": "blocked_safety", "reason": "Emergency Stop is active."}

    if not farm.autonomous_mode:
        return {"should_irrigate": False, "outcome": "skipped", "reason": "Autonomous mode is paused."}

    if not zone.irrigation_enabled:
        return {"should_irrigate": False, "outcome": "skipped", "reason": f"Irrigation disabled for {zone.name}."}

    if not reading_valid or moisture_pct is None or moisture_pct < 0 or moisture_pct > 100:
        return {
            "should_irrigate": False,
            "outcome": "blocked_safety",
            "reason": "Invalid or failed soil moisture sensor reading detected.",
        }

    if not device or device.status != "online":
        return {
            "should_irrigate": False,
            "outcome": "blocked_safety",
            "reason": f"Irrigation controller for {zone.name} is offline or unavailable.",
        }

    if device.state == "running":
        return {"should_irrigate": False, "outcome": "skipped", "reason": f"{device.name} is already running."}

    min_m = crop.min_moisture_pct if crop else 40.0
    hysteresis = rule.hysteresis_pct if rule else 5.0
    trigger_threshold = min_m - (hysteresis * 0.4)

    if moisture_pct >= trigger_threshold:
        return {
            "should_irrigate": False,
            "outcome": "skipped",
            "reason": f"Soil moisture {moisture_pct}% is above crop threshold ({trigger_threshold:.1f}%).",
        }

    if is_cooldown_active(rule):
        return {
            "should_irrigate": False,
            "outcome": "skipped",
            "reason": "Automation cooldown period active to prevent rapid switching.",
        }

    # Weather check
    rain_prob_max = float((rule.condition_json or {}).get("rain_probability_max_pct", 65)) if rule else 65.0
    if float(weather.get("rainfall_mm", 0.0)) > 1.0 or float(weather.get("rain_probability_pct", 0.0)) >= rain_prob_max:
        return {
            "should_irrigate": False,
            "outcome": "skipped",
            "reason": f"Rainfall/high rain probability ({weather.get('rain_probability_pct')}%) — irrigation deferred.",
        }

    # Water tank protection
    min_water = float((rule.condition_json or {}).get("min_water_tank_liters", 300)) if rule else 300.0
    if farm.water_tank_liters < min_water:
        return {
            "should_irrigate": False,
            "outcome": "blocked_safety",
            "reason": f"Water tank level too low ({farm.water_tank_liters}L < {min_water}L).",
        }

    # Battery protection
    min_batt = float((rule.condition_json or {}).get("min_battery_pct", 18)) if rule else 18.0
    if battery_pct < min_batt:
        return {
            "should_irrigate": False,
            "outcome": "blocked_safety",
            "reason": f"Battery too low ({battery_pct}% < {min_batt}%) to start pump.",
        }

    return {
        "should_irrigate": True,
        "outcome": "executed",
        "reason": f"Moisture {moisture_pct}% < {trigger_threshold:.1f}% ({crop.name if crop else 'Crop'}), weather clear, water & battery OK.",
    }
