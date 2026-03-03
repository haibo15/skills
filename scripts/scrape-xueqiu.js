// 冰冰小美雪球帖子批量抓取脚本
const https = require('https');
const fs = require('fs');
const path = require('path');

const OUTPUT_DIR = 'D:\\openclaw_workspace\\bingsnow\\xueqiu-posts';
const MAX_PAGES = 500; // 最多抓取500页
const DELAY_MS = 2000; // 每页间隔2秒

// 确保输出目录存在
if (!fs.existsSync(OUTPUT_DIR)) {
    fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

function fetchPage(page) {
    return new Promise((resolve, reject) => {
        const url = 'https://r.jina.ai/xueqiu.com/u/7143769715?page=' + page;
        console.log(`[${new Date().toISOString()}] Fetching page ${page}...`);
        
        https.get(url, res => {
            let d = '';
            res.on('data', c => d += c);
            res.on('end', () => {
                // 检查是否有效内容
                if (d.length < 1000 || d.includes('没有更多')) {
                    resolve({ page, success: false, empty: true });
                } else {
                    // 保存到文件
                    const filename = path.join(OUTPUT_DIR, `page-${String(page).padStart(3, '0')}.md`);
                    fs.writeFileSync(filename, `# Page ${page}\n\n${d}`);
                    resolve({ page, success: true, length: d.length });
                }
            });
        }).on('error', e => {
            resolve({ page, success: false, error: e.message });
        });
    });
}

async function scrapeAll() {
    const startTime = Date.now();
    let successCount = 0;
    let failCount = 0;
    
    console.log('='.repeat(50));
    console.log('冰冰小美雪球帖子批量抓取开始');
    console.log('='.repeat(50));
    
    for (let page = 1; page <= MAX_PAGES; page++) {
        const result = await fetchPage(page);
        
        if (result.success) {
            successCount++;
            console.log(`✓ Page ${page}: ${result.length} chars`);
        } else if (result.empty) {
            console.log(`✗ Page ${page}: 无内容，停止抓取`);
            break;
        } else {
            failCount++;
            console.log(`✗ Page ${page}: ${result.error || '失败'}`);
            // 失败继续尝试
            await new Promise(r => setTimeout(r, 3000));
        }
        
        // 间隔
        await new Promise(r => setTimeout(r, DELAY_MS));
        
        // 每50页报告进度
        if (page % 50 === 0) {
            const elapsed = ((Date.now() - startTime) / 1000 / 60).toFixed(1);
            console.log(`\n--- Progress: ${page} pages, ${successCount} success, ${failCount} failed, ${elapsed} min ---\n`);
        }
    }
    
    const elapsed = ((Date.now() - startTime) / 1000 / 60).toFixed(1);
    console.log('='.repeat(50));
    console.log(`抓取完成! 共 ${successCount} 页, 耗时 ${elapsed} 分钟`);
    console.log('='.repeat(50));
}

scrapeAll().catch(console.error);
