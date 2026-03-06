// 检查所有邮箱的未读邮件
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const skillDir = path.join(__dirname, '..');
const configs = ['.env.gmail', '.env.163', '.env.163.2'];

async function checkEmail(configFile) {
  const envPath = path.join(skillDir, configFile);
  if (!fs.existsSync(envPath)) {
    return { config: configFile, error: '配置文件不存在' };
  }

  // 临时切换配置
  const currentEnv = path.join(skillDir, '.env');
  const backupEnv = path.join(skillDir, '.env.backup');
  
  // 备份当前配置
  if (fs.existsSync(currentEnv)) {
    fs.copyFileSync(currentEnv, backupEnv);
  }
  
  try {
    // 切换到目标配置
    fs.copyFileSync(envPath, currentEnv);
    
    // 执行检查
    const output = execSync('node scripts/imap.js check --unseen true --limit 5', {
      cwd: skillDir,
      encoding: 'utf8',
      timeout: 30000
    });
    
    const emails = JSON.parse(output);
    return { config: configFile, emails: emails, count: emails.length };
  } catch (e) {
    return { config: configFile, error: e.message };
  } finally {
    // 恢复配置
    if (fs.existsSync(backupEnv)) {
      fs.copyFileSync(backupEnv, currentEnv);
      fs.unlinkSync(backupEnv);
    }
  }
}

async function main() {
  console.log('📧 检查所有邮箱未读邮件...\n');
  
  let totalUnread = 0;
  
  for (const config of configs) {
    console.log(`=== ${config} ===`);
    const result = await checkEmail(config);
    if (result.error) {
      console.log(`❌ ${result.error}\n`);
    } else if (result.count === 0) {
      console.log(`✅ 无未读邮件\n`);
    } else {
      totalUnread += result.count;
      console.log(`📬 ${result.count} 封未读邮件:`);
      result.emails.forEach((e, i) => {
        const from = e.from ? e.from.substring(0, 30) : 'Unknown';
        const subject = e.subject ? e.subject.substring(0, 40) : '(无主题)';
        console.log(`  ${i+1}. [${from}] ${subject}`);
      });
      console.log('');
    }
  }
  
  console.log(`总计: ${totalUnread} 封未读邮件`);
}

main().catch(console.error);
