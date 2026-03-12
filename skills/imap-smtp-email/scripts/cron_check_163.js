/**
 * 邮件检查定时任务 - 163邮箱专用
 * 仅在北京时间 8:00-21:00 执行
 */

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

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

console.log(`[${new Date().toISOString()}] 开始检查邮件...`);

const skillDir = path.join(__dirname, '..');
const stateFile = path.join(skillDir, '.unread_state_163.json');
const configFile = '.env.163';

function loadState() {
  try {
    if (fs.existsSync(stateFile)) {
      return JSON.parse(fs.readFileSync(stateFile, 'utf8'));
    }
  } catch (e) {}
  return {};
}

function saveState(state) {
  fs.writeFileSync(stateFile, JSON.stringify(state, null, 2));
}

async function checkEmail() {
  const envPath = path.join(skillDir, configFile);
  if (!fs.existsSync(envPath)) {
    return { emails: [], error: '配置文件不存在' };
  }

  const currentEnv = path.join(skillDir, '.env');
  const backupEnv = path.join(skillDir, '.env.backup');
  
  if (fs.existsSync(currentEnv)) {
    fs.copyFileSync(currentEnv, backupEnv);
  }
  
  try {
    fs.copyFileSync(envPath, currentEnv);
    const output = execSync('node scripts/imap.js check --unseen true --limit 10', {
      cwd: skillDir,
      encoding: 'utf8',
      timeout: 30000
    });
    const emails = JSON.parse(output);
    return { emails: emails, count: emails.length };
  } catch (e) {
    return { emails: [], error: e.message };
  } finally {
    if (fs.existsSync(backupEnv)) {
      fs.copyFileSync(backupEnv, currentEnv);
      fs.unlinkSync(backupEnv);
    }
  }
}

async function main() {
  const oldState = loadState();
  const result = await checkEmail();
  
  if (result.error) {
    console.log(`  163邮箱: ${result.error}`);
    saveState([]);
    return;
  }
  
  const currentUids = result.emails.map(e => e.uid.toString());
  saveState(currentUids);
  
  const oldUids = oldState || [];
  const newUids = currentUids.filter(uid => !oldUids.includes(uid));
  
  if (newUids.length > 0) {
    const newMsgs = result.emails.filter(e => newUids.includes(e.uid.toString()));
    console.log(`  163邮箱: ${newMsgs.length} 封新未读`);
    
    // 推送飞书
    let msg = '📧 163邮箱新邮件提醒\n\n';
    newMsgs.slice(0, 5).forEach(e => {
      const from = e.from ? e.from.replace(/<.*?>/g, '').substring(0, 20) : '未知';
      const subject = e.subject ? e.subject.substring(0, 30) : '(无主题)';
      msg += `• [${from}] ${subject}\n`;
    });
    if (newMsgs.length > 5) msg += `...还有 ${newMsgs.length - 5} 封\n`;
    
    // 推送飞书 - 使用 execSync 替代 spawn
    try {
      execSync(`openclaw message send --channel feishu --target ou_536316328b000126323df9245999a0bd --message "${msg}"`, {
        cwd: 'D:\\openclaw_workspace',
        encoding: 'utf8',
        timeout: 10000
      });
      console.log('飞书推送成功');
    } catch (e) {
      console.error('飞书推送失败:', e.message);
    }
  } else {
    console.log(`  163邮箱: 无新邮件`);
  }
}

main().catch(console.error);
