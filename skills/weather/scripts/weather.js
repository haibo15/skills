// Weather Skill - Node.js Implementation
// Uses Open-Meteo API (free, no key required)
// Output: Chinese with tips

const https = require('https');

const city = process.argv.slice(2).join(' ') || 'Hangzhou';

// Geocoding
const geoUrl = `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(city)}&count=1&language=zh&format=json`;

https.get(geoUrl, (res) => {
    let data = '';
    res.on('data', chunk => data += chunk);
    res.on('end', async () => {
        try {
            const geo = JSON.parse(data);
            if (!geo.results) {
                console.log(`未找到城市: ${city}`);
                process.exit(1);
            }
            
            const { latitude, longitude, name, country } = geo.results[0];
            await getWeather(latitude, longitude, name, country);
        } catch (e) {
            console.log('地理编码失败:', e.message);
            process.exit(1);
        }
    });
}).on('error', (e) => {
    console.log('网络错误:', e.message);
    process.exit(1);
});

async function getWeather(lat, lon, cityName, country) {
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&daily=weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=3`;
    
    https.get(url, (res) => {
        let data = '';
        res.on('data', chunk => data += chunk);
        res.on('end', () => {
            try {
                const w = JSON.parse(data);
                output(cityName, country, w.daily);
            } catch (e) {
                console.log('天气API失败:', e.message);
                process.exit(1);
            }
        });
    }).on('error', (e) => {
        console.log('网络错误:', e.message);
        process.exit(1);
    });
}

const weatherCodes = {
    0: '晴', 1: '晴间多云', 2: '多云', 3: '阴',
    45: '雾', 48: '雾',
    51: '小毛毛雨', 53: '毛毛雨', 55: '大雨',
    61: '小雨', 63: '中雨', 65: '大雨',
    71: '小雪', 73: '中雪', 75: '大雪', 77: '雪粒',
    80: '阵雨', 81: '阵雨', 82: '强阵雨',
    85: '小阵雪', 86: '大阵雪',
    95: '雷暴', 96: '雷暴+冰雹', 99: '强雷暴'
};

const emojis = {
    0: '☀️', 1: '🌤️', 2: '⛅', 3: '☁️',
    45: '🌫️', 48: '🌫️',
    51: '🌧️', 53: '🌧️', 55: '🌧️',
    61: '🌧️', 63: '🌧️', 65: '🌧️',
    71: '🌨️', 73: '🌨️', 75: '🌨️', 77: '🌨️',
    80: '🌧️', 81: '🌧️', 82: '🌧️',
    85: '🌨️', 86: '🌨️',
    95: '⛈️', 96: '⛈️', 99: '⛈️'
};

function getTips(code, rainProb, min, max) {
    const tips = [];
    const rainCodes = [51,53,55,61,63,65,80,81,82,95,96,99];
    const snowCodes = [71,73,75,77,85,86];
    
    if (rainCodes.includes(code)) tips.push('记得带伞🌂');
    else if (snowCodes.includes(code)) tips.push('记得带伞🌂(下雪)');
    else if (rainProb >= 50) tips.push('建议带伞🌂');
    
    if (min < 5) tips.push('寒冷❄️ 穿羽绒服');
    else if (min < 10) tips.push('有点冷🧥 穿外套');
    else if (max > 30) tips.push('高温🔥 注意防暑');
    else tips.push('气温舒适👕');
    
    if (code >= 95) tips.push('恶劣天气⚠️ 减少外出');
    
    return tips.join(' | ');
}

function getEmoji(code) {
    return emojis[code] || '🌤️';
}

function output(city, country, daily) {
    const dates = daily.time;
    const codes = daily.weathercode;
    const mins = daily.temperature_2m_min;
    const maxs = daily.temperature_2m_max;
    const rains = daily.precipitation_probability_max;
    
    console.log(`🌤️ ${city} 天气预报`);
    console.log('=========================\n');
    
    const dayNames = ['今天', '明天', '后天'];
    
    for (let i = 0; i < 3; i++) {
        const d = dates[i].substring(5);
        console.log(`📅 ${dayNames[i]} (${d})`);
        console.log(`   天气: ${getEmoji(codes[i])} ${weatherCodes[codes[i]] || '未知'}`);
        console.log(`   温度: ${mins[i]}°C ~ ${maxs[i]}°C`);
        console.log(`   降水: ${rains[i]}%`);
        console.log(`   提示: ${getTips(codes[i], rains[i], mins[i], maxs[i])}`);
        console.log('');
    }
}
