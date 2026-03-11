const https = require('https');

const TOKEN = process.env.WOLAI_TOKEN || process.env.wolai_app_token;
const PARENT_ID = process.argv[2];
const MARKDOWN = process.argv[3] || '';

// 将 Markdown 转换为 wolai 块
function parseMarkdownToBlocks(markdown) {
  const lines = markdown.split('\n');
  const blocks = [];
  
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    
    // 标题 - 修复格式
    if (trimmed.startsWith('### ')) {
      blocks.push({ type: 'heading', heading: { content: trimmed.slice(4), level: 3 } });
    } else if (trimmed.startsWith('## ')) {
      blocks.push({ type: 'heading', heading: { content: trimmed.slice(3), level: 2 } });
    } else if (trimmed.startsWith('# ')) {
      blocks.push({ type: 'heading', heading: { content: trimmed.slice(2), level: 1 } });
    }
    // 待办 ([ ], - [ ])
    else if (trimmed.match(/^- \[ \] /) || trimmed.match(/^\[ \] /)) {
      const content = trimmed.replace(/^- \[ \] /, '').replace(/^\[ \] /, '');
      blocks.push({ type: 'todo_list', todo_list: { content: content, status: 'incomplete' } });
    }
    // 已完成 ([x], - [x])
    else if (trimmed.match(/^- \[x\] /) || trimmed.match(/^\[x\] /)) {
      const content = trimmed.replace(/^- \[x\] /, '').replace(/^\[x\] /, '');
      blocks.push({ type: 'todo_list', todo_list: { content: content, status: 'complete' } });
    }
    // 列表 (- 或 *) - 用普通文本代替
    else if (trimmed.match(/^• /)) {
      blocks.push({ type: 'text', content: trimmed });
    }
    // 列表 (- 或 *) 
    else if (trimmed.match(/^[-*] /)) {
      blocks.push({ type: 'text', content: trimmed.slice(2) });
    }
    // 分割线
    else if (trimmed === '---' || trimmed === '***' || trimmed === '___') {
      blocks.push({ type: 'divider' });
    }
    // 引用 (>)
    else if (trimmed.startsWith('> ')) {
      blocks.push({ type: 'quote', quote: { content: trimmed.slice(2) } });
    }
    // 代码块标记
    else if (trimmed.startsWith('```')) {
      const lang = trimmed.slice(3).trim();
      blocks.push({ type: 'code', code: { language: lang || 'text', content: '' } });
    }
    // 默认文本 - 修复格式
    else {
      blocks.push({ type: 'text', content: trimmed });
    }
  }
  
  return blocks;
}

if (!PARENT_ID) {
  console.error('用法: node create-blocks.js <parent_id> "<markdown内容>"');
  console.error('示例: node create-blocks.js xxx "## 标题\\n- 列表项\\n- [ ] 待办"');
  process.exit(1);
}

if (!TOKEN) {
  console.error('请设置 WOLAI_TOKEN 环境变量');
  process.exit(1);
}

const blocks = parseMarkdownToBlocks(MARKDOWN);

const postData = JSON.stringify({
  parent_id: PARENT_ID,
  blocks: blocks,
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
