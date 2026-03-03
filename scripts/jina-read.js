// jina-read.js - 使用 jina.ai Reader 抓取网页内容
const https = require('https');

function jinaRead(url) {
    return new Promise((resolve, reject) => {
        // 构建 jina.ai Reader URL
        const jinaUrl = 'https://r.jina.ai/' + url.replace(/^https?:\/\//, '');
        
        https.get(jinaUrl, (res) => {
            let data = '';
            res.on('data', chunk => data += chunk);
            res.on('end', () => resolve(data));
        }).on('error', reject);
    });
}

// 命令行参数
const url = process.argv[2];
if (!url) {
    console.log('用法: node jina-read.js <URL>');
    console.log('示例: node jina-read.js https://xueqiu.com/u/7143769715');
    process.exit(1);
}

console.log('正在抓取:', url);
console.log('Jina URL:', 'https://r.jina.ai/' + url.replace(/^https?:\/\//, ''));
console.log('---\n');

jinaRead(url)
    .then(content => {
        console.log(content);
    })
    .catch(err => {
        console.error('错误:', err.message);
        process.exit(1);
    });
