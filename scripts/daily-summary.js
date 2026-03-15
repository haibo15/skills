// 工作总结生成脚本
// 读取今天的memory文件，生成工作总结

const fs = require('fs');
const path = require('path');

function getTodayWorkSummary() {
    // 使用北京时间
    const now = new Date();
    const beijingOffset = 8 * 60 * 60 * 1000; // 北京时间UTC+8
    const beijingTime = new Date(now.getTime() + (now.getTimezoneOffset() * 60 * 1000) + beijingOffset);
    const dateStr = beijingTime.toISOString().split('T')[0].replace(/-/g, '-');
    const memoryPath = path.join(process.cwd(), 'memory', `${dateStr}.md`);
    
    // 如果今天没有日志，尝试昨天的
    let content = '';
    if (fs.existsSync(memoryPath)) {
        content = fs.readFileSync(memoryPath, 'utf-8');
    } else {
        // 查找最近的日志文件
        const memoryDir = path.join(process.cwd(), 'memory');
        if (fs.existsSync(memoryDir)) {
            const files = fs.readdirSync(memoryDir)
                .filter(f => f.match(/^\d{4}-\d{2}-\d{2}\.md$/))
                .sort()
                .reverse();
            if (files.length > 0) {
                content = fs.readFileSync(path.join(memoryDir, files[0]), 'utf-8');
            }
        }
    }
    
    if (!content) {
        return "今日暂无工作记录";
    }
    
    // 提取标题和要点
    const lines = content.split('\n').filter(l => l.trim());
    let summary = `📋 **${dateStr} 工作总结**\n\n`;
    
    for (const line of lines) {
        if (line.startsWith('## ')) {
            summary += `\n### ${line.replace('## ', '')}\n`;
        } else if (line.startsWith('- ') || line.startsWith('#### ')) {
            summary += `${line}\n`;
        }
    }
    
    return summary;
}

console.log(getTodayWorkSummary());
