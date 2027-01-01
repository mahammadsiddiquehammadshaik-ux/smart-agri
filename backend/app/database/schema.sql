-- SMART AGRI v1.0 — PostgreSQL / Supabase Database Schema
-- Includes user-level data isolation via Row Level Security (RLS).

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Users
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    phone TEXT,
    preferred_language TEXT NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'te', 'hi')),
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Farms
CREATE TABLE IF NOT EXISTS farms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    total_area_acres NUMERIC(8,2) NOT NULL DEFAULT 5.0,
    autonomous_mode BOOLEAN NOT NULL DEFAULT TRUE,
    emergency_stop BOOLEAN NOT NULL DEFAULT FALSE,
    water_tank_liters NUMERIC(10,2) NOT NULL DEFAULT 5000.0,
    water_tank_capacity_liters NUMERIC(10,2) NOT NULL DEFAULT 10000.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Farm Zones
CREATE TABLE IF NOT EXISTS farm_zones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    area_acres NUMERIC(6,2) NOT NULL DEFAULT 1.5,
    irrigation_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Crops
CREATE TABLE IF NOT EXISTS crops (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    zone_id UUID NOT NULL REFERENCES farm_zones(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    variety TEXT NOT NULL,
    area_acres NUMERIC(6,2) NOT NULL,
    planting_date DATE NOT NULL,
    growth_stage TEXT NOT NULL,
    min_moisture_pct NUMERIC(5,2) NOT NULL DEFAULT 40.0,
    target_moisture_pct NUMERIC(5,2) NOT NULL DEFAULT 60.0,
    max_moisture_pct NUMERIC(5,2) NOT NULL DEFAULT 80.0,
    preferred_irrigation TEXT NOT NULL DEFAULT 'drip' CHECK (preferred_irrigation IN ('drip', 'sprinkler')),
    health_score NUMERIC(5,2) NOT NULL DEFAULT 92.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Sensors
CREATE TABLE IF NOT EXISTS sensors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    zone_id UUID REFERENCES farm_zones(id) ON DELETE CASCADE,
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    sensor_type TEXT NOT NULL, -- soil_moisture, soil_temp, soil_ph_ec, motion, camera_ai, solar, weather
    hardware_id TEXT,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    status TEXT NOT NULL DEFAULT 'online' CHECK (status IN ('online', 'offline', 'fault')),
    supports_fertility BOOLEAN NOT NULL DEFAULT FALSE,
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. Sensor Readings
CREATE TABLE IF NOT EXISTS sensor_readings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sensor_id UUID NOT NULL REFERENCES sensors(id) ON DELETE CASCADE,
    zone_id UUID REFERENCES farm_zones(id) ON DELETE SET NULL,
    metric_name TEXT NOT NULL,
    value NUMERIC(10,3) NOT NULL,
    unit TEXT NOT NULL,
    is_valid BOOLEAN NOT NULL DEFAULT TRUE,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Devices
CREATE TABLE IF NOT EXISTS devices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    zone_id UUID REFERENCES farm_zones(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    device_type TEXT NOT NULL, -- drip_valve, sprinkler_pump, drone, security_siren, solar_controller
    state TEXT NOT NULL DEFAULT 'idle',
    status TEXT NOT NULL DEFAULT 'online' CHECK (status IN ('online', 'offline', 'fault')),
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    max_run_seconds INTEGER NOT NULL DEFAULT 1800,
    last_activated_at TIMESTAMPTZ
);

-- 8. Device Commands
CREATE TABLE IF NOT EXISTS device_commands (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    device_id UUID NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    command TEXT NOT NULL,
    issued_by TEXT NOT NULL, -- ai_engine, farmer_manual, safety_interlock
    status TEXT NOT NULL DEFAULT 'executed',
    reason TEXT,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Automation Rules
CREATE TABLE IF NOT EXISTS automation_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    module TEXT NOT NULL, -- irrigation, energy, security, safety
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    condition_json JSONB NOT NULL,
    action_json JSONB NOT NULL,
    cooldown_seconds INTEGER NOT NULL DEFAULT 300,
    hysteresis_pct NUMERIC(5,2) NOT NULL DEFAULT 5.0,
    last_triggered_at TIMESTAMPTZ
);

-- 10. AI Decisions (7-Step Loop Records)
CREATE TABLE IF NOT EXISTS ai_decisions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    zone_id UUID REFERENCES farm_zones(id) ON DELETE SET NULL,
    step_observe TEXT NOT NULL,
    step_analyse TEXT NOT NULL,
    step_decide TEXT NOT NULL,
    step_validate TEXT NOT NULL,
    step_execute TEXT NOT NULL,
    step_verify TEXT NOT NULL,
    step_report TEXT NOT NULL,
    outcome TEXT NOT NULL, -- executed, skipped, blocked_safety, error
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. Irrigation Records
CREATE TABLE IF NOT EXISTS irrigation_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    zone_id UUID NOT NULL REFERENCES farm_zones(id) ON DELETE CASCADE,
    system_type TEXT NOT NULL CHECK (system_type IN ('drip', 'sprinkler')),
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    water_liters NUMERIC(10,2) NOT NULL DEFAULT 0.0,
    trigger_source TEXT NOT NULL, -- ai_autonomous, manual
    status TEXT NOT NULL DEFAULT 'active',
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMPTZ
);

-- 12. Security Events
CREATE TABLE IF NOT EXISTS security_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    sensor_id UUID REFERENCES sensors(id) ON DELETE SET NULL,
    event_type TEXT NOT NULL, -- rat_detected, snake_detected, motion_alert, device_tamper
    confidence NUMERIC(5,2) NOT NULL DEFAULT 0.0,
    detection_source TEXT NOT NULL, -- camera_ai_sim, pir_motion_sim
    alert_activated BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 13. Drone Records
CREATE TABLE IF NOT EXISTS drone_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    mission_name TEXT NOT NULL,
    mission_type TEXT NOT NULL, -- field_mapping, crop_inspection
    authorized_by_human BOOLEAN NOT NULL DEFAULT FALSE,
    battery_pct NUMERIC(5,2) NOT NULL DEFAULT 100.0,
    status TEXT NOT NULL DEFAULT 'standby',
    findings_summary TEXT,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 14. Energy Records
CREATE TABLE IF NOT EXISTS energy_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    battery_pct NUMERIC(5,2) NOT NULL,
    battery_voltage NUMERIC(5,2) NOT NULL,
    solar_charging BOOLEAN NOT NULL,
    solar_watts NUMERIC(7,2) NOT NULL,
    consumption_watts NUMERIC(7,2) NOT NULL,
    power_policy TEXT NOT NULL DEFAULT 'balanced',
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 15. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 16. Daily Reports
CREATE TABLE IF NOT EXISTS daily_reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farm_id UUID NOT NULL REFERENCES farms(id) ON DELETE CASCADE,
    report_date DATE NOT NULL DEFAULT CURRENT_DATE,
    health_score NUMERIC(5,2) NOT NULL,
    water_used_liters NUMERIC(10,2) NOT NULL,
    ai_actions_count INTEGER NOT NULL,
    security_alerts_count INTEGER NOT NULL,
    summary_text TEXT NOT NULL,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Enable Row Level Security for Supabase user isolation
ALTER TABLE farms ENABLE ROW LEVEL SECURITY;
CREATE POLICY farms_owner_policy ON farms FOR ALL USING (auth.uid() = user_id);
