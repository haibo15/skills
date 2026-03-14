#!/usr/bin/env node
/**
 * 批量导入本地记忆文件到 MemOS Cloud
 * 
 * 使用方法:
 *   node import-memories.js
 * 
 * 环境变量:
 *   MEMOS_API_KEY: MemOS Cloud API Key
 *   MEMOS_BASE_URL: MemOS Cloud API 地址 (可选，默认 https://memos.memtensor.cn/api/openmem/v1)
 */

const fs = require('fs');
const path = require('path');

// 配置
const MEMORY_DIR = 'D:\\openclaw_workspace\\memory';
const API_KEY = process.env.MEMOS_API_KEY || process.env.MEMOS_KEY;
const BASE_URL = process.env.MEMOS_BASE_URL || 'https://memos.memtensor.cn/api/openmem/v1';

// 解析命令行参数
const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const limit = args.find(a => a.startsWith('--limit='))?.split('=')[1] || null;

if (!API_KEY) {
  console.error('❌ 请设置 MEMOS_API_KEY 环境变量');
  console.error('   Windows: set MEMOS_API_KEY=your_api_key');
  console.error('   或运行: setx MEMOS_API_KEY "your_api_key"');
  process.exit(1);
}

console.log('🧠 MemOS Cloud 批量导入工具');
console.log('============================');
console.log(`📁 记忆目录: ${MEMORY_DIR}`);
console.log(`🌐 API地址: ${BASE_URL}`);
console.log(`🔑 API Key: ${API_KEY.substring(0, 10)}...`);
console.log('');

// 读取记忆文件
function getMemoryFiles() {
  const files = fs.readdirSync(MEMORY_DIR)
    .filter(f => f.endsWith('.md'))
    .map(f => ({
      name: f,
      path: path.join(MEMORY_DIR, f),
      date: fs.statSync(path.join(MEMORY_DIR, f)).mtime
    }))
    .sort((a, b) => a.date - b.date); // 按时间排序
  
  if (limit) {
    return files.slice(0, parseInt(limit));
  }
  
  return files;
}

// 调用 MemOS Cloud API (使用 fetch)
async function addMemory(content, userId = 'openclaw-user', sessionId = 'import') {
  const response = await fetch(`${BASE_URL}/add/message`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Token ${API_KEY}`
    },
    body: JSON.stringify({
      user_id: userId,
      conversation_id: sessionId,
      messages: [
        { role: 'user', content: '[导入历史记忆]' },
        { role: 'assistant', content: content }
      ]
    })
  });
  
  const result = await response.json();
  return result;
}

// 主函数
async function main() {
  const files = getMemoryFiles();
  console.log(`📋 找到 ${files.length} 个记忆文件\n`);

  let success = 0;
  let failed = 0;

  for (const file of files) {
    console.log(`📄 处理: ${file.name}...`);
    
    try {
      const content = fs.readFileSync(file.path, 'utf-8');
      const sessionId = `import-${file.name.replace('.md', '')}`;
      
      if (dryRun) {
        console.log(`   🔍 [Dry Run] 模拟导入 ${content.length} 字符`);
        success++;
      } else {
        const result = await addMemory(content, 'openclaw-user', sessionId);
        
        if (result.code === 0) {
          console.log(`   ✅ 导入成功!`);
          success++;
        } else {
          console.log(`   ❌ 导入失败: ${result.message || '未知错误'}`);
          failed++;
        }
      }
    } catch (e) {
      console.log(`   ❌ 错误: ${e.message}`);
      failed++;
    }
    
    // 避免请求过快
    await new Promise(r => setTimeout(r, 500));
  }

  console.log('\n============================');
  console.log(`📊 导入完成!`);
  console.log(`   ✅ 成功: ${success}`);
  console.log(`   ❌ 失败: ${failed}`);
}

main().catch(console.error);
