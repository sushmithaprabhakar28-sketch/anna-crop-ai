import requests
from config import Config

WMO_CODES = {
    0: "Clear Sky",
    1: "Mainly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing Rime Fog",
    51: "Light Drizzle",
    53: "Moderate Drizzle",
    55: "Dense Drizzle",
    61: "Slight Rain",
    63: "Moderate Rain",
    65: "Heavy Rain",
    71: "Light Snow",
    80: "Light Rain Showers",
    81: "Moderate Rain Showers",
    82: "Violent Rain Showers",
    95: "Thunderstorm",
}


def build_crop_alerts(current: dict, forecast: list[dict]) -> list[dict]:
    alerts = []
    temp = current.get("temperature_c")
    humidity = current.get("humidity_pct")
    rain = current.get("precipitation_mm", 0) or 0
    upcoming_rain = sum((d.get("rain_mm") or 0) for d in forecast[:3])

    if humidity is not None and humidity >= 82:
        alerts.append({
            "severity": "high",
            "title": "High Fungal Disease Pressure",
            "message": f"Humidity is {humidity}%. Inspect lower leaves of tomato, potato, and rice for Late Blight, Early Blight, or Blast spores after morning dew.",
            "action": "Avoid overhead irrigation and prioritize canopy airflow.",
        })
    elif humidity is not None and humidity >= 70:
        alerts.append({
            "severity": "medium",
            "title": "Moderate Leaf-Wetness Risk",
            "message": f"Relative humidity ({humidity}%) supports foliar fungi if leaves stay damp overnight.",
            "action": "Schedule watering between 6 AM and 9 AM only.",
        })

    if upcoming_rain >= 10 or rain >= 4:
        alerts.append({
            "severity": "high",
            "title": "Rain-Splash & Waterlogging Watch",
            "message": f"Projected rainfall over the next 72 hours is {upcoming_rain:.1f} mm.",
            "action": "Clear drainage bunds, reinforce mulch barriers, and pause foliar spraying until dry.",
        })

    if temp is not None and 12 <= temp <= 22 and (humidity or 0) >= 80:
        alerts.append({
            "severity": "high",
            "title": "Cool-Wet Late Blight Window",
            "message": f"Cool temperatures ({temp}°C) combined with high humidity match ideal Phytophthora infestans conditions.",
            "action": "Scout potato and tomato field borders twice this week.",
        })

    if temp is not None and temp >= 32 and (humidity or 100) < 55:
        alerts.append({
            "severity": "medium",
            "title": "Heat Stress & Whitefly Activity",
            "message": f"Warm dry weather ({temp}°C, {humidity}% RH) accelerates whitefly reproduction and crop transpiration.",
            "action": "Monitor yellow sticky traps for Tomato/Chilli Leaf Curl vectors and adjust drip cycles.",
        })

    if not alerts:
        alerts.append({
            "severity": "low",
            "title": "Favorable Field Conditions",
            "message": "Current weather shows balanced temperature and humidity with low immediate disease escalation risk.",
            "action": "Continue routine weekly leaf scouting and log observations in your Crop Health Diary.",
        })
    return alerts


def fetch_weather(city: str | None = None, lat: float | None = None, lon: float | None = None) -> dict:
    resolved_city = (city or Config.DEFAULT_CITY).strip()
    try:
        if lat is None or lon is None:
            geo_resp = requests.get(
                Config.OPEN_METEO_GEOCODE_URL,
                params={"name": resolved_city, "count": 1, "language": "en", "format": "json"},
                timeout=6,
            )
            geo_resp.raise_for_status()
            results = geo_resp.json().get("results") or []
            if results:
                first = results[0]
                lat = first["latitude"]
                lon = first["longitude"]
                resolved_city = f"{first['name']}, {first.get('admin1') or first.get('country', '')}".strip(", ")
            else:
                lat, lon = Config.DEFAULT_LAT, Config.DEFAULT_LON
                resolved_city = f"{Config.DEFAULT_CITY}, Karnataka"

        fc_resp = requests.get(
            Config.OPEN_METEO_FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,wind_speed_10m,weather_code",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": 7,
            },
            timeout=6,
        )
        fc_resp.raise_for_status()
        data = fc_resp.json()
        cur = data.get("current", {})
        daily = data.get("daily", {})

        current = {
            "location": resolved_city,
            "latitude": round(float(lat), 3),
            "longitude": round(float(lon), 3),
            "temperature_c": round(float(cur.get("temperature_2m", 0)), 1),
            "feels_like_c": round(float(cur.get("apparent_temperature", 0)), 1),
            "humidity_pct": int(cur.get("relative_humidity_2m", 0)),
            "precipitation_mm": round(float(cur.get("precipitation", 0)), 1),
            "wind_kmh": round(float(cur.get("wind_speed_10m", 0)), 1),
            "condition": WMO_CODES.get(cur.get("weather_code", 0), "Partly Cloudy"),
            "updated_at": cur.get("time", ""),
        }

        forecast = []
        dates = daily.get("time", [])
        for i, day_str in enumerate(dates):
            forecast.append({
                "date": day_str,
                "temp_max": round(float(daily["temperature_2m_max"][i]), 1),
                "temp_min": round(float(daily["temperature_2m_min"][i]), 1),
                "rain_mm": round(float(daily["precipitation_sum"][i]), 1),
                "rain_prob": int(daily.get("precipitation_probability_max", [0] * len(dates))[i] or 0),
                "condition": WMO_CODES.get(daily["weather_code"][i], "Fair"),
            })

        return {
            "status": "live",
            "source": "Open-Meteo Live Weather API",
            "current": current,
            "forecast": forecast,
            "alerts": build_crop_alerts(current, forecast),
        }
    except Exception as exc:
        # Honest offline fallback — clearly marks weather as unavailable rather than faking live readings
        return {
            "status": "offline",
            "source": "Weather service temporarily unreachable",
            "error": str(exc),
            "current": None,
            "forecast": [],
            "alerts": [
                {
                    "severity": "medium",
                    "title": "Offline Field Monitoring Reminder",
                    "message": "Live meteorological data could not be reached right now. Monitor local dew, humidity, and rainfall closely.",
                    "action": "Retry fetching weather once connected to the internet.",
                }
            ],
        }
