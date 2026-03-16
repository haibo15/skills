/**
 * 邮件检查定时任务 - 邦盛邮箱
 * 显示最近5封邮件详情（不管是否已读）
 */

const fs = require('fs');
const path = require('path');

// 获取当前北京时间小时
function getBeijingHour() {
  return (new Date().getUTCHours() + 8) % 24;
}

const hour = getBeijingHour();

// 仅在 8:00-21:00 之间执行
if (hour < 8 || hour >= 21) {
  console.log(`[${new Date().toISOString()}] 跳过检查 (北京时间 ${hour}:00，不在 8:00-21:00 范围内)`);
  process.exit(0);
}

console.log(`[${new Date().toISOString()}] 开始检查邦盛邮箱...`);

const skillDir = path.join(__dirname, '..');

const { execSync } = require('child_process');

try {
  // 执行邮件检查 - 获取所有邮件（不管是否已读）
  const result = execSync('node scripts/imap.js check --unseen false --limit 5', {
    cwd: skillDir,
    encoding: 'utf8'
  });
  
  // 解析结果
  try {
    const emails = JSON.parse(result);
    if (emails.length === 0) {
      console.log('📧 邦盛邮箱：0 封未读');
    } else {
      console.log(`📧 邦盛邮箱共 ${emails.length} 封（显示最近5封）：\n`);
      
      emails.forEach((email, i) => {
        const from = email.from ? email.from.replace(/<.*?>/g, '').substring(0, 15) : '未知';
        const subject = email.subject ? email.subject.substring(0, 40) : '(无主题)';
        const date = email.date ? new Date(email.date).toLocaleString('zh-CN', {month: 'numeric', day: 'numeric', hour: '2-digit', minute:'2-digit'}) : '';
        
        console.log(`${i+1}. 【${from}】${subject} (${date})`);
      });
    }
  } catch (e) {
    console.log('检查结果:', result);
  }
  
} catch (e) {
  console.error('检查失败:', e.message);
  process.exit(1);
}
