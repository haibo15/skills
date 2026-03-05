const https = require('https');

const DATABASE_ID = process.argv[2];
const TOKEN = process.env.WOLAI_TOKEN || process.env.WOLAI_APP_TOKEN;

if (!DATABASE_ID) {
  console.error('用法: node get-database.js <database_id>');
  process.exit(1);
}

if (!TOKEN) {
  console.error('请先运行 get-token.js 获取 Token');
  process.exit(1);
}

const options = {
  hostname: 'openapi.wolai.com',
  port: 443,
  path: `/v1/databases/${DATABASE_ID}`,
  method: 'GET',
  headers: {
    'Authorization': TOKEN,
  },
};

const req = https.request(options, (res) => {
  let body = '';
  res.on('data', (chunk) => (body += chunk));
  res.on('end', () => console.log(body));
});

req.on('error', (e) => console.error('Error:', e.message));
req.end();
