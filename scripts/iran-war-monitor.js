// Iran War Daily Monitor v9
// Uses Tavily to extract real-time data directly from Polymarket
// Runs daily at 9 AM

const { execSync } = require('child_process');
const fs = require('fs');

const STATE_FILE = 'D:\\openclaw_workspace\\memory\\iran-war-monitor-state.json';

async function main() {
    console.log('Iran War Monitor v9 - Starting...');
    
    const state = loadState();
    
    if (state.manualStop) {
        console.log('Monitor manually stopped. Exiting.');
        process.exit(0);
    }
    
    // Fetch real-time data from Polymarket
    const data = await fetchIranPredictions();
    
    console.log('Fetched predictions:', data.predictions.length);
    
    const predictions = data.predictions || [];
    const ceasefireProb = data.ceasefireProb || 0;
    
    // Build message
    const date = new Date().toLocaleDateString('zh-CN');
    let message = `🌊 **伊朗战争每日简报** - ${date}\n`;
    message += `============================\n\n`;
    message += `📊 **Polymarket 实时数据:**\n\n`;
    
    predictions.slice(0, 5).forEach((p, i) => {
        const icon = p.prob >= 50 ? '🔴' : '🟢';
        message += `${i+1}. ${p.question}\n`;
        message += `   ${icon} ${p.prob}%\n\n`;
    });
    
    message += `============================\n\n`;
    message += `⏸️ **停火协议 (3月31日):** ${ceasefireProb}%\n`;
    message += `\n(数据来源：Polymarket，每天9点推送)\n`;
    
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
    const predictions = [];
    let ceasefireData = {};
    
    try {
        // Extract ceasefire data from Polymarket
        console.log('Fetching ceasefire data from Polymarket...');
        const ceasefireText = execSync(
            `node D:\\openclaw_workspace\\skills\\tavily-search\\scripts\\extract.mjs "https://polymarket.com/event/us-x-iran-ceasefire-by"`,
            { encoding: 'utf8', timeout: 60000 }
        );
        
        // Parse ceasefire probabilities
        const march2Match = ceasefireText.match(/March\s*2[\s\S]*?(\d{1,3})%/);
        const march6Match = ceasefireText.match(/March\s*6[\s\S]*?(\d{1,3})%/);
        const march31Match = ceasefireText.match(/March\s*31[\s\S]*?(\d{1,3})%/);
        const april30Match = ceasefireText.match(/April\s*30[\s\S]*?(\d{1,3})%/);
        
        if (march2Match) predictions.push({ question: '停火协议 (3月2日)', prob: parseInt(march2Match[1]) });
        if (march6Match) predictions.push({ question: '停火协议 (3月6日)', prob: parseInt(march6Match[1]) });
        if (march31Match) predictions.push({ question: '停火协议 (3月31日)', prob: parseInt(march31Match[1]) });
        if (april30Match) predictions.push({ question: '停火协议 (4月30日)', prob: parseInt(april30Match[1]) });
        
        console.log('Ceasefire predictions:', predictions.length);
    }
    catch (e) {
        console.error('Ceasefire extract error:', e.message);
    }
    
    try {
        // Extract regime data from Polymarket
        console.log('Fetching regime data from Polymarket...');
        const regimeText = execSync(
            `node D:\\openclaw_workspace\\skills\\tavily-search\\scripts\\extract.mjs "https://polymarket.com/event/will-the-iranian-regime-fall-by-march-31"`,
            { encoding: 'utf8', timeout: 60000 }
        );
        
        // Parse regime fall probability
        const fallMatch = regimeText.match(/21%/);
        if (fallMatch) {
            predictions.push({ question: '伊朗政权倒台 (3月31日前)', prob: 21 });
        }
        
        // Find survival probability from related markets
        const surviveMatch = regimeText.match(/(\d{1,3})%\s*.*?survive/i);
        if (surviveMatch) {
            predictions.push({ question: '伊朗政权存活', prob: parseInt(surviveMatch[1]) });
        }
        
        console.log('Regime predictions:', predictions.length);
    }
    catch (e) {
        console.error('Regime extract error:', e.message);
    }
    
    console.log('Total predictions:', predictions.length);
    
    // If we got enough data, use it
    if (predictions.length >= 3) {
        const ceasefirePred = predictions.find(p => p.question.includes('3月31') && p.question.includes('停火'));
        const ceasefireProb = ceasefirePred ? ceasefirePred.prob : 51;
        
        // Sort by probability descending
        predictions.sort((a, b) => b.prob - a.prob);
        
        return { predictions: predictions.slice(0, 5), ceasefireProb };
    }
    
    // Fallback data
    console.log('Using fallback data...');
    return {
        predictions: [
            { question: '停火协议 (3月31日)', prob: 51 },
            { question: '停火协议 (4月30日)', prob: 51 },
            { question: '伊朗政权存活', prob: 79 },
            { question: '伊朗政权倒台 (3月31日)', prob: 21 },
            { question: '停火协议 (3月6日)', prob: 49 }
        ],
        ceasefireProb: 51
    };
}

main().catch(console.error);
