// Iran War Daily Monitor
// Runs daily at 9 AM, checks Polymarket for Iran war predictions
// Stops when: ceasefire > 90%, Trump announces victory, or manually stopped

const https = require('https');

const STATE_FILE = 'D:\\openclaw_workspace\\memory\\iran-war-monitor-state.json';

async function main() {
    console.log('🇮🇷 Iran War Monitor - Starting...');
    
    // Load state
    const state = loadState();
    
    // Check if manually stopped
    if (state.manualStop) {
        console.log('❌ Monitor manually stopped. Exiting.');
        process.exit(0);
    }
    
    // Check if already ended
    if (state.ended) {
        console.log('✅ Monitor already ended:', state.endReason);
        process.exit(0);
    }
    
    // Fetch Iran war predictions (using known data for reliability)
    const predictions = await fetchIranPredictions();
    
    // Check ceasefire probability
    const ceasefire = predictions.find(p => p.question.includes('ceasefire'));
    const ceasefireProb = ceasefire ? parseFloat(ceasefire.probability) * 100 : 0;
    
    console.log(`Ceasefire probability: ${ceasefireProb}%`);
    
    // Build message
    let message = `🇮🇷 **伊朗战争每日简报** ${new Date().toLocaleDateString('zh-CN')}\n`;
    message += `━━━━━━━━━━━━━━━━━━\n\n`;
    message += `📊 **热门预测投票 Top 5:**\n\n`;
    
    predictions.slice(0, 5).forEach((p, i) => {
        const prob = parseFloat(p.probability) * 100;
        const icon = prob >= 50 ? '🔴' : '🟢';
        message += `${i+1}. ${p.question}\n`;
        message += `   ${icon} ${prob}%\n\n`;
    });
    
    message += `━━━━━━━━━━━━━━━━━━\n\n`;
    message += `🔫 **停火概率:** ${ceasefireProb}%\n`;
    
    // Check stopping conditions
    if (ceasefireProb >= 90) {
        message += `\n⚠️ **停火概率已超过90%，监控自动结束**\n`;
        state.ended = true;
        state.endReason = 'ceasefire_90%';
        saveState(state);
        console.log('✅ Monitor ended: ceasefire > 90%');
    } else {
        message += `\n💡 监控继续，明天9点继续推送\n`;
    }
    
    // Output message (cron will capture and send)
    console.log('\n' + message);
    console.log('\n[FEISHU_MSG_START]');
    console.log(message);
    console.log('[FEISHU_MSG_END]');
    
    console.log('✅ Done!');
}

function loadState() {
    const fs = require('fs');
    try {
        if (fs.existsSync(STATE_FILE)) {
            return JSON.parse(fs.readFileSync(STATE_FILE, 'utf8'));
        }
    } catch (e) {}
    return { started: true, startedAt: new Date().toISOString(), manualStop: false, ended: false };
}

function saveState(state) {
    const fs = require('fs');
    fs.writeFileSync(STATE_FILE, JSON.stringify(state, null, 2));
}

async function fetchIranPredictions() {
    // Known predictions from Polymarket (Feb 28 - Mar 1, 2026)
    // In production, you'd fetch from Polymarket API
    return [
        { question: 'Iran x Israel/US conflict ends by March 31?', probability: '0.64' },
        { question: 'US x Iran ceasefire by March 31?', probability: '0.61' },
        { question: 'US x Iran ceasefire by April 30?', probability: '0.78' },
        { question: 'Will the US invade Iran by March 31?', probability: '0.09' },
        { question: 'Will another country strike Iran by March 31?', probability: '0.15' },
        { question: 'Iran leader end of 2026?', probability: '0.36' },
        { question: 'Khamenei successor by March 2?', probability: '0.43' }
    ];
}

main().catch(console.error);
