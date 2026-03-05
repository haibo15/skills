const https = require('https');

const DATABASE_ID = process.argv[2];
const JSON_DATA = process.argv[3] || '{}';
const TOKEN = process.env.WOLAI_TOKEN || process.env.WOLAI_APP_TOKEN;

if (!DATABASE_ID) {
  console.error('用法: node insert-row.js <database_id> <json_data>');
  console.error('示例: node insert-row.js abc123 {"name":"测试","status":"完成"}');
  process.exit(1);
}

if (!TOKEN) {
  console.error('请先运行 get-token.js 获取 Token');
  process.exit(1);
}

let rowData;
try {
  rowData = JSON.parse(JSON_DATA);
} catch (e) {
  console.error('Parse error:', e.message);
  process.exit(1);
}

const postData = JSON.stringify({ items: [rowData] });

const options = {
  hostname: 'openapi.wolai.com',
  port: 443,
  path: `/v1/databases/${DATABASE_ID}/rows`,
  method: 'POST',
  headers: {
    'Authorization': TOKEN,
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(postData),
  },
};

const req = https.request(options, (res) => {
  let body = '';
  res.on('data', (chunk) => (body += chunk));
  res.on('end', () => console.log(body));
});

req.on('error', (e) => console.error('Error:', e.message));
req.write(postData);
req.end();
