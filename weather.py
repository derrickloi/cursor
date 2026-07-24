#!/usr/bin/env python3
"""Fetch and display current weather for a city using the Open-Meteo API."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def fetch_json(url: str) -> dict[str, Any]:
    """GET a URL and return parsed JSON, or exit with an error message."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "weather.py/1.0 (Open-Meteo client)"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        sys.exit(f"HTTP error {exc.code} while requesting {url}")
    except urllib.error.URLError as exc:
        sys.exit(f"Network error: {exc.reason}")
    except json.JSONDecodeError:
        sys.exit("Failed to parse API response as JSON")


def geocode_city(city: str) -> dict[str, Any]:
    """Resolve a city name to coordinates via Open-Meteo geocoding."""
    params = urllib.parse.urlencode(
        {"name": city, "count": 1, "language": "en", "format": "json"}
    )
    data = fetch_json(f"{GEOCODING_URL}?{params}")
    results = data.get("results") or []
    if not results:
        sys.exit(f"No location found for '{city}'. Try a different city name.")
    return results[0]


def fetch_weather(latitude: float, longitude: float, timezone: str) -> dict[str, Any]:
    """Fetch current weather and a short daily forecast."""
    params = urllib.parse.urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": ",".join(
                [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "apparent_temperature",
                    "weather_code",
                    "wind_speed_10m",
                    "wind_direction_10m",
                    "precipitation",
                ]
            ),
            "daily": ",".join(
                [
                    "weather_code",
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_sum",
                ]
            ),
            "timezone": timezone or "auto",
            "forecast_days": 3,
        }
    )
    return fetch_json(f"{FORECAST_URL}?{params}")


def weather_description(code: int | None) -> str:
    if code is None:
        return "Unknown"
    return WMO_CODES.get(code, f"Unknown (code {code})")


def format_wind_direction(degrees: float | None) -> str:
    if degrees is None:
        return "—"
    directions = [
        "N",
        "NNE",
        "NE",
        "ENE",
        "E",
        "ESE",
        "SE",
        "SSE",
        "S",
        "SSW",
        "SW",
        "WSW",
        "W",
        "WNW",
        "NW",
        "NNW",
    ]
    index = round(degrees / 22.5) % 16
    return f"{directions[index]} ({degrees:.0f}°)"


def format_location(place: dict[str, Any]) -> str:
    parts = [place.get("name") or "Unknown"]
    for key in ("admin1", "country"):
        value = place.get(key)
        if value and value not in parts:
            parts.append(value)
    return ", ".join(parts)


def format_report(place: dict[str, Any], weather: dict[str, Any]) -> str:
    current = weather.get("current") or {}
    units = weather.get("current_units") or {}
    daily = weather.get("daily") or {}

    temp_unit = units.get("temperature_2m", "°C")
    wind_unit = units.get("wind_speed_10m", "km/h")
    precip_unit = units.get("precipitation", "mm")
    humidity_unit = units.get("relative_humidity_2m", "%")

    observed = current.get("time")
    try:
        observed_label = (
            datetime.fromisoformat(observed).strftime("%Y-%m-%d %H:%M")
            if observed
            else "—"
        )
    except ValueError:
        observed_label = str(observed)

    location = format_location(place)
    lat = place.get("latitude")
    lon = place.get("longitude")
    elevation = place.get("elevation")
    tz = weather.get("timezone") or place.get("timezone") or "—"

    lines = [
        "╔══════════════════════════════════════════════╗",
        "║              WEATHER REPORT                  ║",
        "╚══════════════════════════════════════════════╝",
        "",
        f"  Location : {location}",
        f"  Coords   : {lat}, {lon}",
        f"  Elevation: {elevation} m" if elevation is not None else "  Elevation: —",
        f"  Timezone : {tz}",
        f"  Observed : {observed_label}",
        "",
        "  ── Current ──────────────────────────────────",
        f"  Conditions : {weather_description(current.get('weather_code'))}",
        f"  Temperature: {current.get('temperature_2m')} {temp_unit}",
        f"  Feels like : {current.get('apparent_temperature')} {temp_unit}",
        f"  Humidity   : {current.get('relative_humidity_2m')} {humidity_unit}",
        f"  Wind       : {current.get('wind_speed_10m')} {wind_unit} "
        f"{format_wind_direction(current.get('wind_direction_10m'))}",
        f"  Precip     : {current.get('precipitation')} {precip_unit}",
        "",
        "  ── Next 3 days ──────────────────────────────",
    ]

    dates = daily.get("time") or []
    codes = daily.get("weather_code") or []
    highs = daily.get("temperature_2m_max") or []
    lows = daily.get("temperature_2m_min") or []
    precip = daily.get("precipitation_sum") or []

    for i, day in enumerate(dates):
        try:
            day_label = datetime.fromisoformat(day).strftime("%a %b %d")
        except ValueError:
            day_label = day
        code = codes[i] if i < len(codes) else None
        high = highs[i] if i < len(highs) else "—"
        low = lows[i] if i < len(lows) else "—"
        rain = precip[i] if i < len(precip) else "—"
        lines.append(
            f"  {day_label:<12} {weather_description(code):<22} "
            f"H {high}{temp_unit}  L {low}{temp_unit}  "
            f"Rain {rain} {precip_unit}"
        )

    lines.append("")
    lines.append("  Data: Open-Meteo (https://open-meteo.com)")
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch and display current weather for a city.",
        epilog="Example: %(prog)s London",
    )
    parser.add_argument(
        "city",
        nargs="?",
        default="San Francisco",
        help="City name to look up (default: San Francisco)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    place = geocode_city(args.city)
    weather = fetch_weather(
        place["latitude"],
        place["longitude"],
        place.get("timezone") or "auto",
    )
    print(format_report(place, weather))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
