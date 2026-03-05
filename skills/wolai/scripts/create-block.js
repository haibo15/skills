const https = require('https');

const PARENT_ID = process.argv[2];
const CONTENT = process.argv[3] || 'Hello from wolai API!';
const TOKEN = process.env.WOLAI_TOKEN || process.env.WOLAI_APP_TOKEN;

if (!PARENT_ID) {
  console.error('用法: node create-block.js <parent_id> <content>');
  process.exit(1);
}

if (!TOKEN) {
  console.error('请先运行 get-token.js 获取 Token');
  process.exit(1);
}

const postData = JSON.stringify({
  parent_id: PARENT_ID,
  blocks: [
    {
      type: 'text',
      content: CONTENT,
    },
  ],
});

const options = {
  hostname: 'openapi.wolai.com',
  port: 443,
  path: '/v1/blocks',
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
