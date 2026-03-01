---
name: weather
description: Get current weather and forecasts (no API key required).
homepage: https://wttr.in/:help
metadata: {"clawdbot":{"emoji":"🌤️","requires":{"bins":["powershell"]}}}
---

# Weather

## PowerShell Script (Recommended)

Location: `scripts/weather.ps1`

### Usage

```powershell
# Default (Hangzhou)
powershell -ExecutionPolicy Bypass -File "scripts/weather.ps1"

# Specify city
powershell -ExecutionPolicy Bypass -File "scripts/weather.ps1" Beijing
powershell -ExecutionPolicy Bypass -File "scripts/weather.ps1" Shanghai

# Chinese cities (use English name for now)
powershell -ExecutionPolicy Bypass -File "scripts/weather.ps1" "New York"
```

### Output Example

```
Weather for Hangzhou, China
=================================
Today (03-01): Rain 10.4C - 13.8C (rain: 100%)
Tomorrow (03-02): Rain 9.7C - 13.5C (rain: 5%)
Day After (03-03): Overcast 7.3C - 10.0C (rain: 5%)
```

### Features
- 3-day forecast
- Temperature (min/max)
- Precipitation probability
- Uses Open-Meteo API (free, no key required)

---

## wttr.in (Alternative)

Quick one-liner:
```bash
curl -s "wttr.in/London?format=3"
```

Full forecast:
```bash
curl -s "wttr.in/London?T"
```

Note: Windows PowerShell's `curl` is an alias for `Invoke-WebRequest`, not the real curl. Use `curl.exe` or the PowerShell script above.
