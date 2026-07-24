# Weather CLI

A small Python script that fetches current weather and a 3-day forecast from the [Open-Meteo](https://open-meteo.com/) public API and prints a nicely formatted report.

No API key and no third-party packages required — Python 3.10+ standard library only.

## Usage

```bash
python3 weather.py              # default: San Francisco
python3 weather.py London
python3 weather.py "New York"
python3 weather.py Tokyo
```

## Example output

```
╔══════════════════════════════════════════════╗
║              WEATHER REPORT                  ║
╚══════════════════════════════════════════════╝

  Location : London, England, United Kingdom
  Coords   : 51.50853, -0.12574
  Elevation: 25.0 m
  Timezone : Europe/London
  Observed : 2026-07-24 07:00

  ── Current ──────────────────────────────────
  Conditions : Partly cloudy
  Temperature: 18.2 °C
  Feels like : 17.1 °C
  Humidity   : 72 %
  Wind       : 12.3 km/h SW (225°)
  Precip     : 0.0 mm

  ── Next 3 days ──────────────────────────────
  Fri Jul 24   Partly cloudy          H 22.1°C  L 14.0°C  Rain 0.2 mm
  ...

  Data: Open-Meteo (https://open-meteo.com)
```
