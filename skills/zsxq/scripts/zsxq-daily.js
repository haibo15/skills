/**
 * 知识星球定时汇总脚本
 * 获取指定星球的前一天+当天 或 仅当天的问答，发送到飞书
 * 
 * 使用方式：
 *   node zsxq-daily.js <groupId1,groupId2> <mode>
 *   
 * mode:
 *   morning  - 获取前一天+当天（9点用）
 *   afternoon- 仅获取当天（14点用）
 *   night    - 仅获取当天（21点用）
 * 
 * 示例：
 *   node zsxq-daily.js "88882288128442,88882228825822" morning
 */

const https = require('https');
const fs = require('fs');
const path = require('path');

// 读取token
function getToken() {
  const envPath = path.join(__dirname, '..', '.env');
  const content = fs.readFileSync(envPath, 'utf8');
  const match = content.match(/ZSXQ_TOKEN=(.+)/);
  return match ? match[1].trim() : null;
}

// 获取星球名称 - 尝试v1 API
function getGroupName(groupId, token) {
  return new Promise((resolve) => {
    // 尝试v1 API
    const options1 = {
      hostname: 'api.zsxq.com',
      path: '/v1/groups/' + groupId,
      method: 'GET',
      headers: {
        'Authorization': token,
        'Content-Type': 'application/json'
      }
    };
    
    https.request(options1, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          if (json.group) {
            resolve(json.group.name);
            return;
          }
        } catch(e) {}
        // 如果v1失败，尝试v2
        const options2 = {
          hostname: 'api.zsxq.com',
          path: '/v2/groups/' + groupId,
          method: 'GET',
          headers: {
            'Authorization': token,
            'Content-Type': 'application/json'
          }
        };
        https.request(options2, (res2) => {
          let data2 = '';
          res2.on('data', chunk => data2 += chunk);
          res2.on('end', () => {
            try {
              const json = JSON.parse(data2);
              resolve(json.resp_data.group.name);
            } catch(e) {
              resolve('星球' + groupId.slice(-4));
            }
          });
        }).on('error', () => resolve('星球' + groupId.slice(-4))).end();
      });
    }).on('error', () => resolve('星球' + groupId.slice(-4))).end();
  });
}

// 获取帖子
function getTopics(groupId, token, count = 30) {
  return new Promise((resolve, reject) => {
    const options = {
      hostname: 'api.zsxq.com',
      path: '/v2/groups/' + groupId + '/topics?count=' + count,
      method: 'GET',
      headers: {
        'Authorization': token,
        'Content-Type': 'application/json'
      }
    };
    
    https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          resolve(json.resp_data.topics || []);
        } catch(e) {
          resolve([]);
        }
      });
    }).on('error', reject).end();
  });
}

// 整理问答内容
function formatQASummary(topics, groupName) {
  // 按日期分组
  const byDate = {};
  const today = new Date().toISOString().split('T')[0];
  const yesterday = new Date(Date.now() - 86400000).toISOString().split('T')[0];
  
  topics.forEach(topic => {
    if (topic.type !== 'q&a') return;
    
    const date = topic.create_time.split('T')[0];
    if (!byDate[date]) byDate[date] = [];
    
    const question = topic.question ? topic.question.text : '';
    const answer = topic.answer ? topic.answer.text : '';
    
    // 提取标题
    let title = topic.title || '';
    title = title.replace(/[\n\r]/g, ' ').substring(0, 50);
    
    byDate[date].push({ title, question, answer });
  });
  
  // 生成格式化的消息
  let output = `📊 知识星球问答汇总\n\n`;
  output += `星球：${groupName}\n`;
  output += `发送时间：${new Date().toLocaleString('zh-CN', {timeZone: 'Asia/Shanghai'})}\n\n---\n\n`;
  
  const dates = Object.keys(byDate).sort().reverse();
  dates.forEach(date => {
    const dateLabel = date === today ? '今天' : (date === yesterday ? '昨天' : date);
    output += `## 📅 ${date} (${dateLabel})\n\n`;
    
    byDate[date].forEach((item, idx) => {
      const titleText = item.title || `问题${idx + 1}`;
      output += `**【${titleText}】**\n`;
      output += `- ${item.question.substring(0, 200)}${item.question.length > 200 ? '...' : ''}\n`;
      output += `- 回复：${item.answer.substring(0, 300)}${item.answer.length > 300 ? '...' : ''}\n\n`;
    });
  });
  
  const totalCount = dates.reduce((sum, d) => sum + byDate[d].length, 0);
  output += `---\n💡 提示：共 ${totalCount} 条问答`;
  
  return output;
}

// 主函数
async function main() {
  const args = process.argv.slice(2);
  const groupIds = args[0] ? args[0].split(',') : ['88882288128442', '88882228825822'];
  const mode = args[1] || 'morning';
  
  const token = getToken();
  if (!token) {
    console.error('未找到token，请检查.env文件');
    process.exit(1);
  }
  
  const today = new Date().toISOString().split('T')[0];
  const yesterday = new Date(Date.now() - 86400000).toISOString().split('T')[0];
  
  let output = '';
  
  for (const groupId of groupIds) {
    const groupName = await getGroupName(groupId, token);
    const topics = await getTopics(groupId, token, 30);
    
    // 过滤日期
    let filteredTopics = topics;
    if (mode === 'afternoon' || mode === 'night') {
      // 只看当天的
      filteredTopics = topics.filter(t => t.create_time.startsWith(today));
    }
    // morning 模式看前一天+当天（所有都获取了，过滤后自然保留）
    
    const groupOutput = formatQASummary(filteredTopics, groupName);
    output += groupOutput + '\n\n=======\n\n';
  }
  
  console.log(output);
}

main().catch(console.error);
