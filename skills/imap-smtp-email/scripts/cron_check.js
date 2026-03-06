/**
 * 邮件检查定时任务 - 带飞书推送
 * 仅在北京时间 8:00-22:00 执行，检查2个163邮箱
 */

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

// 飞书推送函数
async function sendFeishu(message) {
  const webhookUrl = 'https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_WEBHOOK_URL'; // 需要替换
  
  // 使用 OpenClaw message 工具
  try {
    execSync(`openclaw message send --channel feishu --target ou_536316328b000126323df9245999a0bd --message "${message.replace(/"/g, '\\"')}"`, {
      encoding: 'utf8',
      timeout: 10000
    });
    console.log('✅ 飞书推送成功');
  } catch (e) {
    console.log('❌ 飞书推送失败:', e.message);
  }
}

// 获取当前北京时间小时
function getBeijingHour() {
  return (new Date().getUTCHours() + 8) % 24;
}

const hour = getBeijingHour();

// 仅在 8:00-22:00 之间执行
if (hour < 8 || hour >= 22) {
  console.log(`[${new Date().toISOString()}] 跳过检查 (北京时间 ${hour}:00，不在 8:00-22:00 范围内)`);
  process.exit(0);
}

console.log(`[${new Date().toISOString()}] 开始检查邮件...`);

const skillDir = path.join(__dirname, '..');
const stateFile = path.join(skillDir, '.unread_state.json');
const configs = ['.env.163', '.env.163.2'];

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

async function checkEmail(configFile) {
  const envPath = path.join(skillDir, configFile);
  if (!fs.existsSync(envPath)) {
    return { config: configFile, emails: [], error: '配置文件不存在' };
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
    return { config: configFile, emails: emails, count: emails.length };
  } catch (e) {
    return { config: configFile, emails: [], error: e.message };
  } finally {
    if (fs.existsSync(backupEnv)) {
      fs.copyFileSync(backupEnv, currentEnv);
      fs.unlinkSync(backupEnv);
    }
  }
}

function getConfigName(configFile) {
  const map = {
    '.env.163': '163邮箱(4591475vc)',
    '.env.163.2': '163邮箱(4591475)'
  };
  return map[configFile] || configFile;
}

async function main() {
  const oldState = loadState();
  const newState = {};
  const newEmails = [];
  
  for (const config of configs) {
    const result = await checkEmail(config);
    const configName = getConfigName(config);
    
    if (result.error) {
      console.log(`  ${configName}: ${result.error}`);
      newState[config] = [];
      continue;
    }
    
    const currentUids = result.emails.map(e => e.uid.toString());
    newState[config] = currentUids;
    
    const oldUids = oldState[config] || [];
    const newUids = currentUids.filter(uid => !oldUids.includes(uid));
    
    if (newUids.length > 0) {
      const newMsgs = result.emails.filter(e => newUids.includes(e.uid.toString()));
      console.log(`  ${configName}: ${newMsgs.length} 封新未读`);
      newEmails.push({ config: configName, emails: newMsgs });
    } else {
      console.log(`  ${configName}: 无新邮件`);
    }
  }
  
  saveState(newState);
  
  // 有新邮件则推送飞书
  if (newEmails.length > 0) {
    let msg = '📧 新邮件提醒\n\n';
    for (const item of newEmails) {
      msg += `【${item.config}】\n`;
      item.emails.slice(0, 5).forEach(e => {
        const from = e.from ? e.from.replace(/<.*?>/g, '').substring(0, 20) : '未知';
        const subject = e.subject ? e.subject.substring(0, 30) : '(无主题)';
        msg += `• [${from}] ${subject}\n`;
      });
      if (item.emails.length > 5) msg += `...还有 ${item.emails.length - 5} 封\n`;
      msg += '\n';
    }
    
    // 使用 OpenClaw 消息发送
    const { spawn } = require('child_process');
    const proc = spawn('openclaw', ['message', 'send', '--channel', 'feishu', '--target', 'ou_536316328b000126323df9245999a0bd', '--message', msg], {
      cwd: 'D:\\openclaw_workspace',
      shell: true
    });
    
    proc.stdout.on('data', (data) => console.log(data.toString()));
    proc.stderr.on('data', (data) => console.error(data.toString()));
  }
}

main().catch(console.error);
