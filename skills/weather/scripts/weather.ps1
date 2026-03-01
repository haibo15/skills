# Weather Skill - PowerShell Implementation
# Uses Open-Meteo API (free, no key required)
# Output: Chinese with tips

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
$geoUrl = "https://geocoding-api.open-meteo.com/v1/search?name=$([System.Uri]::EscapeDataString($City))&count=1&language=zh&format=json"

try {
    $geoResponse = Invoke-RestMethod -Uri $geoUrl -TimeoutSec 10
    
    if ($geoResponse.results) {
        $lat = $geoResponse.results[0].latitude
        $lon = $geoResponse.results[0].longitude
        $cityName = $geoResponse.results[0].name
        $country = $geoResponse.results[0].country
    } else {
        Write-Output "未找到城市: $City"
        exit 1
    }
} catch {
    Write-Output "地理编码失败: $_"
    exit 1
}

# Get weather data
$weatherUrl = "https://api.open-meteo.com/v1/forecast?latitude=$lat&longitude=$lon&daily=weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=3"

try {
    $weather = Invoke-RestMethod -Uri $weatherUrl -TimeoutSec 10
} catch {
    Write-Output "天气API失败: $_"
    exit 1
}

# Weather code mapping (Chinese)
$weatherCodes = @{
    0 = "晴"
    1 = "晴间多云"
    2 = "多云"
    3 = "阴"
    45 = "雾"
    48 = "雾"
    51 = "小毛毛雨"
    53 = "毛毛雨"
    55 = "大雨"
    61 = "小雨"
    63 = "中雨"
    65 = "大雨"
    71 = "小雪"
    73 = "中雪"
    75 = "大雪"
    77 = "雪粒"
    80 = "阵雨"
    81 = "阵雨"
    82 = "强阵雨"
    85 = "小阵雪"
    86 = "大阵雪"
    95 = "雷暴"
    96 = "雷暴+冰雹"
    99 = "强雷暴"
}

# Get tips based on weather
function Get-Tips($code, $rainProb, $tempMin, $tempMax) {
    $tips = @()
    
    # Umbrella tips
    $rainCodes = @(51,53,55,61,63,65,80,81,82,95,96,99)
    $snowCodes = @(71,73,75,77,85,86)
    
    if ($rainCodes -contains $code) {
        $tips += "记得带伞🌂"
    } elseif ($snowCodes -contains $code) {
        $tips += "记得带伞🌂（下雪）"
    } elseif ($rainProb -ge 50) {
        $tips += "建议带伞🌂"
    }
    
    # Temperature tips
    if ($tempMin -lt 5) {
        $tips += "寒冷预警❄️ 穿羽绒服"
    } elseif ($tempMin -lt 10) {
        $tips += "有点冷🧥 建议穿外套"
    } elseif ($tempMax -gt 30) {
        $tips += "高温预警🔥 注意防暑"
    } else {
        $tips += "气温舒适👕"
    }
    
    # Special weather
    if ($code -ge 95) {
        $tips += "恶劣天气⚠️ 减少外出"
    }
    
    return ($tips -join " | ")
}

# Get emoji based on code
function Get-Emoji($code) {
    if ($code -eq 0) { return "☀️" }
    if ($code -le 3) { return "⛅" }
    if ($code -le 48) { return "🌫️" }
    if ($code -le 55) { return "🌧️" }
    if ($code -le 65) { return "🌧️" }
    if ($code -le 77) { return "🌨️" }
    if ($code -le 82) { return "🌧️" }
    if ($code -le 86) { return "🌨️" }
    return "⛈️"
}

# Output result
$today = $weather.daily.time[0]
$tomorrow = $weather.daily.time[1]
$dayAfter = $weather.daily.time[2]

$todayCode = $weather.daily.weathercode[0]
$tomorrowCode = $weather.daily.weathercode[1]
$dayAfterCode = $weather.daily.weathercode[2]

Write-Output "🌤️ $cityName 天气预报"
Write-Output "========================="
Write-Output ""
Write-Output "📅 今天 ($($today.Substring(5)))"
Write-Output "   天气: $(Get-Emoji $todayCode) $($weatherCodes[$todayCode])"
Write-Output "   温度: $($weather.daily.temperature_2m_min[0])°C ~ $($weather.daily.temperature_2m_max[0])°C"
Write-Output "   降水: $($weather.daily.precipitation_probability_max[0])%"
Write-Output "   提示: $(Get-Tips $todayCode $weather.daily.precipitation_probability_max[0] $weather.daily.temperature_2m_min[0] $weather.daily.temperature_2m_max[0])"
Write-Output ""
Write-Output "📅 明天 ($($tomorrow.Substring(5)))"
Write-Output "   天气: $(Get-Emoji $tomorrowCode) $($weatherCodes[$tomorrowCode])"
Write-Output "   温度: $($weather.daily.temperature_2m_min[1])°C ~ $($weather.daily.temperature_2m_max[1])°C"
Write-Output "   降水: $($weather.daily.precipitation_probability_max[1])%"
Write-Output "   提示: $(Get-Tips $tomorrowCode $weather.daily.precipitation_probability_max[1] $weather.daily.temperature_2m_min[1] $weather.daily.temperature_2m_max[1])"
Write-Output ""
Write-Output "📅 后天 ($($dayAfter.Substring(5)))"
Write-Output "   天气: $(Get-Emoji $dayAfterCode) $($weatherCodes[$dayAfterCode])"
Write-Output "   温度: $($weather.daily.temperature_2m_min[2])°C ~ $($weather.daily.temperature_2m_max[2])°C"
Write-Output "   降水: $($weather.daily.precipitation_probability_max[2])%"
Write-Output "   提示: $(Get-Tips $dayAfterCode $weather.daily.precipitation_probability_max[2] $weather.daily.temperature_2m_min[2] $weather.daily.temperature_2m_max[2])"
