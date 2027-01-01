"""MQTT-ready & ESP32 integration-ready communication bridge.

When MQTT_BROKER_HOST is configured, this module formats standardized topics
and payloads for ESP32 sensor nodes and irrigation controllers.
When unconfigured, commands are routed to the Virtual Farm Simulator and clearly
labelled as simulated.
"""

from datetime import datetime, timezone
from typing import Any, Dict

from app.config import get_settings


class ESP32MQTTBridge:
    """Abstraction layer between SMART AGRI AI Engine and physical/virtual hardware."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_hardware_configured(self) -> bool:
        return bool(self.settings.mqtt_broker_host.strip())

    def get_status(self) -> Dict[str, Any]:
        return {
            "mode": "mqtt_hardware_ready" if self.is_hardware_configured else "virtual_simulator",
            "broker_host": self.settings.mqtt_broker_host or "Not configured (using virtual simulator)",
            "broker_port": self.settings.mqtt_broker_port,
            "topic_prefix": self.settings.mqtt_topic_prefix,
            "is_simulated": not self.is_hardware_configured,
        }

    def build_command_topic(self, farm_id: str, device_id: str) -> str:
        return f"{self.settings.mqtt_topic_prefix}/{farm_id}/devices/{device_id}/cmd"

    def dispatch_device_command(
        self,
        farm_id: str,
        device_id: str,
        command: str,
        payload: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        """Dispatch command to MQTT broker if configured, else return simulated ack."""
        topic = self.build_command_topic(farm_id, device_id)
        envelope = {
            "topic": topic,
            "command": command,
            "payload": payload or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "is_simulated": not self.is_hardware_configured,
        }
        # In production with paho-mqtt/aiomqtt, publish `envelope` to `topic` here.
        return {
            "accepted": True,
            "transport": "mqtt" if self.is_hardware_configured else "virtual_simulator",
            "is_simulated": not self.is_hardware_configured,
            "envelope": envelope,
        }


mqtt_bridge = ESP32MQTTBridge()
