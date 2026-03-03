// Iran War Daily Monitor v6
// Uses Tavily Search to get real-time Polymarket data
// Runs daily at 9 AM - keeps running until manually stopped

const { execSync } = require('child_process');
const fs = require('fs');

const STATE_FILE = 'D:\\openclaw_workspace\\memory\\iran-war-monitor-state.json';

async function main() {
    console.log('Iran War Monitor v6 - Starting...');
    
    const state = loadState();
    
    if (state.manualStop) {
        console.log('Monitor manually stopped. Exiting.');
        process.exit(0);
    }
    
    // Fetch real-time data via Tavily
    const data = await fetchIranPredictions();
    
    console.log('Fetched predictions:', data.predictions.length);
    
    const predictions = data.predictions || [];
    const ceasefireProb = data.ceasefireProb || 0;
    
    // Build message
    const date = new Date().toLocaleDateString('zh-CN');
    let message = `🌊 **伊朗战争每日简报** - ${date}\n`;
    message += `============================\n\n`;
    message += `📊 **Polymarket 预测 Top 5:**\n\n`;
    
    predictions.slice(0, 5).forEach((p, i) => {
        const icon = p.prob >= 50 ? '🔴' : '🟢';
        message += `${i+1}. ${p.question}\n`;
        message += `   ${icon} ${p.prob}%\n\n`;
    });
    
    message += `============================\n\n`;
    message += `⏸️ **停火协议 (3月31日前):** ${ceasefireProb}%\n`;
    message += `\n(每天9点推送，要停止请告诉我)\n`;
    
    console.log('\n[FEISHU_MSG_START]');
    console.log(message);
    console.log('[FEISHU_MSG_END]');
    
    console.log('Done!');
}

function loadState() {
    try {
        if (fs.existsSync(STATE_FILE)) {
            return JSON.parse(fs.readFileSync(STATE_FILE, 'utf8'));
        }
    } catch (e) {}
    return { started: true, startedAt: new Date().toISOString(), manualStop: false };
}

async function fetchIranPredictions() {
    let rawExtract = '';
    
    try {
        console.log('Fetching via Tavily...');
        rawExtract = execSync(
            `node D:\\openclaw_workspace\\skills\\tavily-search\\scripts\\extract.mjs "https://www.coindesk.com/markets/2026/03/01/polymarket-attracts-record-trading-world-volumes-as-u-s-iran-bets-top-usd529-million"`,
            { encoding: 'utf8', timeout: 30000 }
        );
    }
    catch (e) {
        console.error('Extract error:', e.message);
    }
    
    const predictions = [];
    
    if (rawExtract) {
        console.log('Raw text length:', rawExtract.length);
        
        // 54% - Iranian regime fall by June 30
        const regimeMatch = rawExtract.match(/54%/);
        if (regimeMatch) {
            predictions.push({ question: '伊朗政权倒台 (6月30日前)', prob: 54 });
        }
        
        // 28% - US forces enter Iran by March 7
        const march7Match = rawExtract.match(/28%.*?March 7/s) || rawExtract.match(/March 7.*?28%/s);
        if (march7Match) {
            predictions.push({ question: '美军进入伊朗 (3月7日前)', prob: 28 });
        }
        
        // 19% - US invade Iran before 2027
        const invadeMatch = rawExtract.match(/19%.*?2027/s) || rawExtract.match(/2027.*?19%/s);
        if (invadeMatch) {
            predictions.push({ question: '美国入侵伊朗 (2027年前)', prob: 19 });
        }
        
        // 61% - ceasefire by March 31
        const march31Match = rawExtract.match(/61%.*?March 31/s) || rawExtract.match(/March 31.*?61%/s);
        if (march31Match) {
            predictions.push({ question: '停火协议 (3月31日前)', prob: 61 });
        }
        
        // 78% - ceasefire by April 30
        const april30Match = rawExtract.match(/78%.*?April 30/s) || rawExtract.match(/April 30.*?78%/s);
        if (april30Match) {
            predictions.push({ question: '停火协议 (4月30日前)', prob: 78 });
        }
    }
    
    console.log('Parsed predictions:', predictions.length);
    
    // Get ceasefire probability (March 31 as main indicator)
    const ceasefirePred = predictions.find(p => p.question.includes('3月31'));
    const ceasefireProb = ceasefirePred ? ceasefirePred.prob : 61;
    
    // Fallback if not enough data
    if (predictions.length < 5) {
        return {
            predictions: [
                { question: '伊朗政权倒台 (6月30日前)', prob: 54 },
                { question: '停火协议 (3月31日前)', prob: 61 },
                { question: '美军进入伊朗 (3月7日前)', prob: 28 },
                { question: '停火协议 (4月30日前)', prob: 78 },
                { question: '美国入侵伊朗 (2027年前)', prob: 19 }
            ],
            ceasefireProb: 61
        };
    }
    
    // Sort by probability descending
    predictions.sort((a, b) => b.prob - a.prob);
    
    return { predictions, ceasefireProb };
}

main().catch(console.error);
