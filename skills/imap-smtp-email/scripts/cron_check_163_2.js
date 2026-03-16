/**
 * 邮件检查定时任务 - 163邮箱-2
 * 使用 .env.163.2 配置文件
 * 仅在北京时间 8:00-21:00 执行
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

console.log(`[${new Date().toISOString()}] 开始检查 163-2 邮箱...`);

const skillDir = path.join(__dirname, '..');
const stateFile = path.join(skillDir, '.unread_state_163_2.json');
const configFile = '.env.163.2';

// 切换到163-2邮箱配置
const currentEnv = path.join(skillDir, '.env');
const backupEnv = path.join(skillDir, '.env.backup');

if (fs.existsSync(currentEnv)) {
  fs.copyFileSync(currentEnv, backupEnv);
}

try {
  fs.copyFileSync(path.join(skillDir, configFile), currentEnv);
  console.log('已切换到 163-2 配置');
  
  // 执行邮件检查
  const { execSync } = require('child_process');
  const result = execSync('node scripts/imap.js check --unseen true --limit 5', {
    cwd: skillDir,
    encoding: 'utf8'
  });
  
  // 解析结果
  try {
    const emails = JSON.parse(result);
    if (emails.length === 0) {
      console.log('📧 163邮箱-2：0 封未读');
    } else {
      console.log(`📧 163邮箱-2：${emails.length} 封未读`);
      // 显示最新几封未读邮件详情
      emails.forEach((email, i) => {
        const from = email.from || '未知';
        const subject = email.subject || '(无主题)';
        console.log(`  [${i+1}] ${from}`);
        console.log(`      主题: ${subject}`);
      });
    }
  } catch (e) {
    console.log('检查结果:', result);
  }
  
  // 恢复配置
  if (fs.existsSync(backupEnv)) {
    fs.copyFileSync(backupEnv, currentEnv);
    console.log('已恢复配置');
  }
  
} catch (e) {
  console.error('检查失败:', e.message);
  
  // 恢复配置
  if (fs.existsSync(backupEnv)) {
    fs.copyFileSync(backupEnv, currentEnv);
  }
  process.exit(1);
}
