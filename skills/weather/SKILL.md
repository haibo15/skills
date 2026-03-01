---
name: weather
description: Get current weather and forecasts (no API key required).
homepage: https://wttr.in/:help
metadata: {"clawdbot":{"emoji":"🌤️","requires":{"bins":["node"]}}}
---

# Weather

## Node.js Script (Recommended)

Location: `scripts/weather.js`

### Usage

```bash
# Default (Hangzhou)
node scripts/weather.js

# Specify city (use English name)
node scripts/weather.js Beijing
node scripts/weather.js "New York"
node scripts/weather.js Shanghai
```

### Output Example

```
🌤️ 杭州市 天气预报
=========================

📅 今天 (03-01)
   天气: 🌧️ 中雨
   温度: 10.4°C ~ 13.8°C
   降水: 100%
   提示: 记得带伞🌂 | 气温舒适👕

📅 明天 (03-02)
   天气: 🌧️ 小雨
   温度: 9.7°C ~ 13.5°C
   降水: 5%
   提示: 记得带伞🌂 | 有点冷🧥 穿外套
```

### Features
- 3-day forecast (今天/明天/后天)
- Temperature (min/max)
- Precipitation probability
- Smart tips: umbrella, clothing, severe weather alerts
- Uses Open-Meteo API (free, no key required)
- Output in Chinese

---

## PowerShell Script (Alternative)

Location: `scripts/weather.ps1`

```powershell
powershell -ExecutionPolicy Bypass -File "scripts/weather.ps1" Hangzhou
```

Note: May have encoding issues on some systems.
