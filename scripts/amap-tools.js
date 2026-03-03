// 高德地图 MCP 工具
// 直接通过 REST API 调用，无需 MCP 服务器

const https = require('https');

const API_KEY = '4190377df5c42f5370cf6be826020350';

function amapRequest(path, params) {
    return new Promise((resolve, reject) => {
        const queryString = new URLSearchParams({ key: API_KEY, ...params }).toString();
        const url = `https://restapi.amap.com${path}?${queryString}`;
        
        https.get(url, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => {
                try {
                    resolve(JSON.parse(data));
                } catch(e) {
                    reject(e);
                }
            });
        }).on('error', reject);
    });
}

// 地理编码
async function geocode(address) {
    const result = await amapRequest('/v3/geocode/geo', { address });
    if (result.status === '1' && result.geocodes && result.geocodes.length > 0) {
        return result.geocodes[0];
    }
    return null;
}

// 逆地理编码
async function regeocode(lng, lat) {
    const result = await amapRequest('/v3/regeo', { location: `${lng},${lat}` });
    if (result.status === '1') {
        return result;
    }
    return null;
}

// 天气查询
async function weather(city) {
    const result = await amapRequest('/v3/weather/weatherInfo', { city, citytype: 1 });
    if (result.status === '1' && result.lives && result.lives.length > 0) {
        return result.lives[0];
    }
    return null;
}

// 距离计算
async function distance(origin, destination) {
    const result = await amapRequest('/v3/distance', { origin, destination });
    if (result.status === '1' && result.results) {
        return result.results[0];
    }
    return null;
}

// 路径规划
async function routePlanning(origin, destination, strategy = 5) {
    const result = await amapRequest('/v3/direction/walking/beta', { 
        origin, 
        destination,
        strategy 
    });
    if (result.status === '1' && result.route) {
        return result.route;
    }
    return null;
}

module.exports = { geocode, regeocode, weather, distance, routePlanning };
