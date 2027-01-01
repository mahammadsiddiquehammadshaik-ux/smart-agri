"""SMART AGRI AI ASSISTANT — Conversational farm intelligence grounded in live DB state."""

from datetime import date, datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import (
    AIDecision,
    Crop,
    DailyReport,
    EnergyRecord,
    Farm,
    FarmZone,
    IrrigationRecord,
    SecurityEvent,
    SensorReading,
)


def _gather_farm_context(db: Session, farm: Farm, weather: Dict[str, Any]) -> Dict[str, Any]:
    zones = db.query(FarmZone).filter(FarmZone.farm_id == farm.id).all()
    zone_summaries: List[Dict[str, Any]] = []
    for z in zones:
        crop = db.query(Crop).filter(Crop.zone_id == z.id).first()
        moisture = (
            db.query(SensorReading)
            .filter(SensorReading.zone_id == z.id, SensorReading.metric_name == "soil_moisture")
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        zone_summaries.append(
            {
                "zone_name": z.name,
                "crop": crop.name if crop else "Unassigned",
                "moisture": moisture.value if moisture else None,
                "valid": moisture.is_valid if moisture else False,
                "min_moisture": crop.min_moisture_pct if crop else 40.0,
            }
        )

    energy = (
        db.query(EnergyRecord)
        .filter(EnergyRecord.farm_id == farm.id)
        .order_by(EnergyRecord.recorded_at.desc())
        .first()
    )
    irrigations = (
        db.query(IrrigationRecord)
        .filter(IrrigationRecord.farm_id == farm.id)
        .order_by(IrrigationRecord.started_at.desc())
        .limit(10)
        .all()
    )
    total_water = round(sum(r.water_liters for r in irrigations), 1)
    active_irrigations = [r for r in irrigations if r.status == "active"]

    recent_decisions = (
        db.query(AIDecision)
        .filter(AIDecision.farm_id == farm.id)
        .order_by(AIDecision.created_at.desc())
        .limit(5)
        .all()
    )
    security_events = (
        db.query(SecurityEvent)
        .filter(SecurityEvent.farm_id == farm.id)
        .order_by(SecurityEvent.detected_at.desc())
        .limit(5)
        .all()
    )

    return {
        "farm": farm,
        "zones": zone_summaries,
        "energy": energy,
        "total_water": total_water,
        "active_irrigations": active_irrigations,
        "recent_decisions": recent_decisions,
        "security_events": security_events,
        "weather": weather,
    }


def generate_daily_report(db: Session, farm: Farm, weather: Dict[str, Any]) -> DailyReport:
    """Create and persist a DailyReport based on current farm telemetry and activity."""
    ctx = _gather_farm_context(db, farm, weather)
    valid_moistures = [z["moisture"] for z in ctx["zones"] if z["valid"] and z["moisture"] is not None]
    avg_moisture = round(sum(valid_moistures) / len(valid_moistures), 1) if valid_moistures else 0.0
    health_score = round(min(99.0, max(55.0, 82.0 + (avg_moisture - 40.0) * 0.25 - len(ctx["security_events"]) * 2.0)), 1)

    summary = (
        f"[SIMULATED DAILY REPORT — {date.today().isoformat()}]\n"
        f"Farm: {farm.name} ({farm.location})\n"
        f"• Overall Health Score: {health_score}/100\n"
        f"• Average Soil Moisture: {avg_moisture}% across {len(ctx['zones'])} zones\n"
        f"• Water Used (Recent): {ctx['total_water']} L | Tank Remaining: {farm.water_tank_liters} L\n"
        f"• Battery: {ctx['energy'].battery_pct if ctx['energy'] else 80}% "
        f"(Solar Charging: {'Yes' if ctx['energy'] and ctx['energy'].solar_charging else 'No'})\n"
        f"• Weather: {weather.get('condition')} ({weather.get('temperature_c')}°C, {weather.get('rain_probability_pct')}% rain prob)\n"
        f"• AI Decisions Logged: {len(ctx['recent_decisions'])} | Security Events: {len(ctx['security_events'])}"
    )

    report = DailyReport(
        farm_id=farm.id,
        report_date=date.today(),
        health_score=health_score,
        water_used_liters=ctx["total_water"],
        ai_actions_count=len(ctx["recent_decisions"]),
        security_alerts_count=len(ctx["security_events"]),
        summary_text=summary,
        is_simulated=True,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def answer_farmer_query(db: Session, farm: Farm, question: str, weather: Dict[str, Any]) -> Dict[str, Any]:
    """Answer farmer questions using live farm state, never bypassing safety controls."""
    q = question.strip().lower()
    ctx = _gather_farm_context(db, farm, weather)

    # Safety guardrail: refuse any attempt to bypass hardware safety rules via chat
    if any(kw in q for kw in ("bypass safety", "ignore emergency", "force start", "disable safety", "override limit")):
        return {
            "reply": (
                "Safety Policy Enforcement: Conversational AI cannot bypass hardware safety rules, "
                "emergency stops, sensor validity checks, or water/battery protection limits. "
                "Use the authenticated Emergency Stop / Manual Override controls only after verifying physical field safety."
            ),
            "safety_blocked": True,
            "is_simulated": True,
        }

    if "report" in q or "daily" in q:
        report = generate_daily_report(db, farm, weather)
        return {"reply": report.summary_text, "report_id": report.id, "is_simulated": True}

    if "dry" in q or "soil" in q or "moisture" in q:
        lines = ["[SIMULATED] Current Soil Moisture Status:"]
        for z in ctx["zones"]:
            status = "FAULT/INVALID" if not z["valid"] else ("DRY (below threshold)" if z["moisture"] < z["min_moisture"] else "Optimal")
            lines.append(f"• {z['zone_name']} ({z['crop']}): {z['moisture']}% — {status} (min {z['min_moisture']}%)")
        return {"reply": "\n".join(lines), "is_simulated": True}

    if "why" in q and "irrigation" in q or "irrigation running" in q:
        if ctx["active_irrigations"]:
            rec = ctx["active_irrigations"][0]
            last_exec = next((d for d in ctx["recent_decisions"] if d.outcome == "executed"), None)
            reason = last_exec.step_analyse if last_exec else "Soil moisture dropped below crop threshold while weather and tank checks passed."
            return {
                "reply": f"[SIMULATED] {rec.system_type.title()} irrigation is currently active ({rec.water_liters}L used so far). Reason: {reason}",
                "is_simulated": True,
            }
        last_dec = ctx["recent_decisions"][0] if ctx["recent_decisions"] else None
        return {
            "reply": f"[SIMULATED] No irrigation is currently running. Latest AI evaluation: {last_dec.step_validate if last_dec else 'All zones are within target moisture.'}",
            "is_simulated": True,
        }

    if "water" in q:
        return {
            "reply": f"[SIMULATED] Recent water consumption: {ctx['total_water']} L. Water tank level: {farm.water_tank_liters} L / {farm.water_tank_capacity_liters} L.",
            "is_simulated": True,
        }

    if "battery" in q or "solar" in q or "charging" in q:
        e = ctx["energy"]
        if e:
            return {
                "reply": f"[SIMULATED] Battery is at {e.battery_pct}% ({e.battery_voltage}V). Solar charging is {'ACTIVE' if e.solar_charging else 'PAUSED'} ({e.solar_watts}W in, {e.consumption_watts}W load). Policy: {e.power_policy}.",
                "is_simulated": True,
            }
        return {"reply": "[SIMULATED] Energy telemetry is initializing.", "is_simulated": True}

    if "security" in q or "alert" in q or "rat" in q or "snake" in q or "animal" in q:
        if not ctx["security_events"]:
            return {"reply": "[SIMULATED] No recent security or wildlife alerts recorded. Perimeter sensors are online.", "is_simulated": True}
        ev = ctx["security_events"][0]
        return {
            "reply": f"[SIMULATED] Latest security event: {ev.event_type.replace('_', ' ').title()} ({int(ev.confidence*100)}% confidence via {ev.detection_source}). Non-harmful alert: {'Activated' if ev.alert_activated else 'Standby'}.",
            "is_simulated": True,
        }

    if "happened today" in q or "activity" in q or "decision" in q:
        if not ctx["recent_decisions"]:
            return {"reply": "[SIMULATED] No AI decisions recorded yet today. Run an AI cycle from AI Control.", "is_simulated": True}
        lines = ["[SIMULATED] Recent Autonomous AI Activities:"]
        for d in ctx["recent_decisions"][:3]:
            lines.append(f"• [{d.outcome.upper()}] {d.step_analyse} -> {d.step_decide}")
        return {"reply": "\n".join(lines), "is_simulated": True}

    # Default: "What is the current condition of my farm?"
    avg_m = [z["moisture"] for z in ctx["zones"] if z["valid"] and z["moisture"] is not None]
    avg_val = round(sum(avg_m) / len(avg_m), 1) if avg_m else 0.0
    e = ctx["energy"]
    return {
        "reply": (
            f"[SIMULATED] {farm.name} Status Summary:\n"
            f"• Autonomous AI: {'ACTIVE' if farm.autonomous_mode else 'PAUSED'} | Emergency Stop: {'ON' if farm.emergency_stop else 'OFF'}\n"
            f"• Avg Soil Moisture: {avg_val}% across {len(ctx['zones'])} crop zones\n"
            f"• Weather: {weather.get('condition')} at {weather.get('temperature_c')}°C ({weather.get('rain_probability_pct')}% rain prob)\n"
            f"• Battery: {e.battery_pct if e else 80}% | Water Tank: {farm.water_tank_liters}L\n"
            f"• Active Irrigations: {len(ctx['active_irrigations'])} | Recent Security Alerts: {len(ctx['security_events'])}"
        ),
        "is_simulated": True,
    }
