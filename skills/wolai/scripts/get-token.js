const https = require('https');
const fs = require('fs');
const path = require('path');

const APP_ID = process.env.WOLAI_APP_ID || 'rASkMFqQHRdYzWi1hpzbqu';
const APP_SECRET = process.env.WOLAI_APP_SECRET || process.env.wolai_App_Secret;

if (!APP_ID || !APP_SECRET) {
  console.error('请设置 WOLAI_APP_ID 和 WOLAI_APP_SECRET 环境变量');
  process.exit(1);
}

const data = JSON.stringify({ appId: APP_ID, appSecret: APP_SECRET });

const req = https.request(
  {
    hostname: 'openapi.wolai.com',
    port: 443,
    path: '/v1/token',
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Content-Length': data.length,
    },
  },
  (res) => {
    let body = '';
    res.on('data', (chunk) => (body += chunk));
    res.on('end', () => {
      try {
        const result = JSON.parse(body);
        if (result.data && result.data.app_token) {
          const token = result.data.app_token;
          console.log('Token:', token);
          
          // 保存到 env 文件供后续使用
          const envPath = path.join(__dirname, '.env');
          fs.writeFileSync(envPath, `WOLAI_TOKEN=${token}\n`);
          console.log('Token saved to .env');
        } else {
          console.error('Failed:', body);
        }
      } catch (e) {
        console.error('Parse error:', e.message);
      }
    });
  }
);

req.on('error', (e) => console.error('Error:', e.message));
req.write(data);
req.end();
