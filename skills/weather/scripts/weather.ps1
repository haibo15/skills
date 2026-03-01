# Weather Skill - PowerShell Implementation
# Uses Open-Meteo API (free, no key required)

param(
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Args
)

# Default city
$City = "Hangzhou"
if ($Args.Count -gt 0) {
    $City = $Args -join " "
}

# Geocoding - get coordinates from city name
$geoUrl = "https://geocoding-api.open-meteo.com/v1/search?name=$([System.Uri]::EscapeDataString($City))&count=1&language=en&format=json"

try {
    $geoResponse = Invoke-RestMethod -Uri $geoUrl -TimeoutSec 10
    
    if ($geoResponse.results) {
        $lat = $geoResponse.results[0].latitude
        $lon = $geoResponse.results[0].longitude
        $cityName = $geoResponse.results[0].name
        $country = $geoResponse.results[0].country
    } else {
        Write-Output "City not found: $City"
        exit 1
    }
} catch {
    Write-Output "Geocoding failed: $_"
    exit 1
}

# Get weather data
$weatherUrl = "https://api.open-meteo.com/v1/forecast?latitude=$lat&longitude=$lon&daily=weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=3"

try {
    $weather = Invoke-RestMethod -Uri $weatherUrl -TimeoutSec 10
} catch {
    Write-Output "Weather API failed: $_"
    exit 1
}

# Weather code mapping (English)
$weatherCodes = @{
    0 = "Clear"
    1 = "Partly Cloudy"
    2 = "Cloudy"
    3 = "Overcast"
    45 = "Fog"
    48 = "Fog"
    51 = "Light Drizzle"
    53 = "Drizzle"
    55 = "Heavy Drizzle"
    61 = "Rain"
    63 = "Rain"
    65 = "Heavy Rain"
    71 = "Light Snow"
    73 = "Snow"
    75 = "Heavy Snow"
    77 = "Snow Grains"
    80 = "Showers"
    81 = "Showers"
    82 = "Heavy Showers"
    85 = "Snow Showers"
    86 = "Snow Showers"
    95 = "Thunderstorm"
    96 = "Thunderstorm+Hail"
    99 = "Severe Thunderstorm"
}

# Get emoji based on code
function Get-Emoji($code) {
    if ($code -eq 0) { return "Sunny" }
    if ($code -le 3) { return "Cloudy" }
    if ($code -le 48) { return "Foggy" }
    if ($code -le 65) { return "Rainy" }
    if ($code -le 77) { return "Snowy" }
    if ($code -le 82) { return "Showers" }
    if ($code -le 86) { return "Snowy" }
    return "Thunder"
}

# Output result
$today = $weather.daily.time[0]
$tomorrow = $weather.daily.time[1]
$dayAfter = $weather.daily.time[2]

$todayCode = $weather.daily.weathercode[0]
$tomorrowCode = $weather.daily.weathercode[1]
$dayAfterCode = $weather.daily.weathercode[2]

Write-Output "Weather for $cityName, $country"
Write-Output "================================="
Write-Output "Today ($($today.Substring(5))): $($weatherCodes[$todayCode]) $($weather.daily.temperature_2m_min[0])C - $($weather.daily.temperature_2m_max[0])C (rain: $($weather.daily.precipitation_probability_max[0])%)"
Write-Output "Tomorrow ($($tomorrow.Substring(5))): $($weatherCodes[$tomorrowCode]) $($weather.daily.temperature_2m_min[1])C - $($weather.daily.temperature_2m_max[1])C (rain: $($weather.daily.precipitation_probability_max[1])%)"
Write-Output "Day After ($($dayAfter.Substring(5))): $($weatherCodes[$dayAfterCode]) $($weather.daily.temperature_2m_min[2])C - $($weather.daily.temperature_2m_max[2])C (rain: $($weather.daily.precipitation_probability_max[2])%)"
