// 检查并推送新未读邮件到飞书
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const skillDir = path.join(__dirname, '..');
const stateFile = path.join(skillDir, '.unread_state.json');
const configs = ['.env.gmail', '.env.163', '.env.163.2'];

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
    '.env.gmail': 'Gmail',
    '.env.163': '163邮箱(4591475vc)',
    '.env.163.2': '163邮箱(4591475)'
  };
  return map[configFile] || configFile;
}

async function main() {
  console.log('📧 检查新未读邮件...');
  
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
    
    // 获取当前未读邮件的UID
    const currentUids = result.emails.map(e => e.uid.toString());
    newState[config] = currentUids;
    
    // 对比找出新邮件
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
  
  // 输出JSON供其他脚本使用
  console.log('\n---NEW_EMAILS_JSON---');
  console.log(JSON.stringify(newEmails, null, 2));
}

main().catch(console.error);
