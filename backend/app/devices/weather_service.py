"""Weather intelligence service with legitimate API support and simulated fallback."""

from datetime import datetime, timezone
from typing import Any, Dict

import httpx

from app.config import get_settings


class WeatherService:
    """Fetches weather from OpenWeatherMap when configured, otherwise provides simulated data."""

    def __init__(self) -> None:
        self.settings = get_settings()

    async def get_current_weather(self, simulated_state: Dict[str, Any]) -> Dict[str, Any]:
        api_key = self.settings.weather_api_key.strip()
        if api_key:
            try:
                url = "https://api.openweathermap.org/data/2.5/weather"
                params = {
                    "lat": self.settings.weather_lat,
                    "lon": self.settings.weather_lon,
                    "appid": api_key,
                    "units": "metric",
                }
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(url, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                rain_mm = float(data.get("rain", {}).get("1h", 0.0))
                condition = data.get("weather", [{}])[0].get("main", "Clear")
                return {
                    "source": "openweathermap_live",
                    "is_simulated": False,
                    "temperature_c": round(float(data["main"]["temp"]), 1),
                    "humidity_pct": round(float(data["main"]["humidity"]), 1),
                    "rain_probability_pct": 85.0 if rain_mm > 0 else 15.0,
                    "rainfall_mm": round(rain_mm, 2),
                    "condition": condition,
                    "wind_kmh": round(float(data.get("wind", {}).get("speed", 0.0)) * 3.6, 1),
                    "heavy_rain_warning": rain_mm >= 15.0,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }
            except Exception:
                # Fall back gracefully to simulated weather if external API fails
                pass

        return {
            "source": "virtual_weather_simulator",
            "is_simulated": True,
            "temperature_c": round(float(simulated_state.get("temperature_c", 29.4)), 1),
            "humidity_pct": round(float(simulated_state.get("humidity_pct", 58.0)), 1),
            "rain_probability_pct": round(float(simulated_state.get("rain_probability_pct", 18.0)), 1),
            "rainfall_mm": round(float(simulated_state.get("rainfall_mm", 0.0)), 2),
            "condition": simulated_state.get("condition", "Partly Cloudy"),
            "wind_kmh": round(float(simulated_state.get("wind_kmh", 9.5)), 1),
            "heavy_rain_warning": float(simulated_state.get("rainfall_mm", 0.0)) >= 15.0,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }


weather_service = WeatherService()
