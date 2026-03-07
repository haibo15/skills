/**
 * Voice Pipeline - 统一语音处理管道
 * 流程：接收语音 → 识别(faster-whisper) → 生成回复 → 语音合成(Edge-TTS) → 发送飞书
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

// 配置
const CONFIG = {
    // faster-whisper 模型路径
    WHISPER_MODEL: 'C:\\Users\\bangsun\\.cache\\huggingface\\models--Systran--faster-whisper-base\\snapshots\\ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66',
    PYTHON: 'C:\\Users\\bangsun\\AppData\\Local\\Programs\\Python\\Python312\\python.exe',
    EDGE_TTS_SCRIPT: 'D:\\openclaw_workspace\\skills\\edge-tts\\scripts\\tts-converter.js',
    TEMP_DIR: 'D:\\openclaw_workspace\\temp'
};

/**
 * 执行Python脚本并获取输出
 */
function execPython(scriptPath, args) {
    return new Promise((resolve, reject) => {
        const process = spawn(CONFIG.PYTHON, [scriptPath, ...args], {
            shell: true,
            windowsHide: true
        });
        
        let stdout = '';
        let stderr = '';
        
        process.stdout.on('data', (data) => {
            stdout += data.toString();
        });
        
        process.stderr.on('data', (data) => {
            stderr += data.toString();
        });
        
        process.on('close', (code) => {
            if (code === 0) {
                resolve(stdout);
            } else {
                reject(new Error(stderr || `Process exited with code ${code}`));
            }
        });
    });
}

/**
 * 执行Node脚本
 */
function execNode(scriptPath, args) {
    return new Promise((resolve, reject) => {
        const process = spawn('node', [scriptPath, ...args], {
            shell: true,
            windowsHide: true,
            cwd: path.dirname(scriptPath)
        });
        
        let stdout = '';
        let stderr = '';
        
        process.stdout.on('data', (data) => {
            stdout += data.toString();
        });
        
        process.stderr.on('data', (data) => {
            stderr += data.toString();
        });
        
        process.on('close', (code) => {
            if (code === 0) {
                resolve(stdout);
            } else {
                reject(new Error(stderr || `Process exited with code ${code}`));
            }
        });
    });
}

/**
 * 第一步：语音识别 (faster-whisper)
 */
async function transcribe(audioPath) {
    console.log('[Step 1/4] 语音识别中...');
    
    const resultFile = path.join(CONFIG.TEMP_DIR, 'result.txt');
    const scriptPath = path.join(__dirname, 'transcribe.py');
    
    // 清理旧结果文件
    if (fs.existsSync(resultFile)) {
        fs.unlinkSync(resultFile);
    }
    
    await execPython(scriptPath, [
        audioPath,
        resultFile,
        CONFIG.WHISPER_MODEL
    ]);
    
    const result = fs.readFileSync(resultFile, 'utf-8').trim();
    console.log(`[Step 1/4] 识别结果: ${result}`);
    return result;
}

/**
 * 第二步：生成回复（这里简单处理，实际可以调用AI）
 */
function generateReply(text) {
    console.log('[Step 2/4] 生成回复中...');
    
    // 根据识别到的文字生成回复
    let reply = '';
    
    if (text.includes('早上好') || text.includes('早')) {
        reply = '早上好呀！';
    } else if (text.includes('你好') || text.includes('小猪')) {
        reply = '你好！';
    } else if (text.includes('在吗') || text.includes('干嘛')) {
        reply = '在的！有什么需要帮忙的？';
    } else if (text.includes('谢谢') || text.includes('感谢')) {
        reply = '不客气～';
    } else if (text.includes('再见') || text.includes('拜拜')) {
        reply = '再见！路上小心～';
    } else {
        reply = '收到！';
    }
    
    console.log(`[Step 2/4] 回复内容: ${reply}`);
    return reply;
}

/**
 * 第三步：语音合成 (Edge-TTS)
 */
async function synthesize(text) {
    console.log('[Step 3/4] 语音合成中...');
    
    const outputPath = path.join(CONFIG.TEMP_DIR, `reply_${Date.now()}.mp3`);
    
    await execNode(CONFIG.EDGE_TTS_SCRIPT, [
        '--voice', 'zh-CN-XiaoxiaoNeural',
        '--output', outputPath,
        '--', text
    ]);
    
    console.log(`[Step 3/4] 语音已合成: ${outputPath}`);
    return outputPath;
}

/**
 * 第四步：发送飞书（返回文件路径，由主程序发送）
 */
function getAudioPath(audioPath) {
    console.log('[Step 4/4] 准备发送...');
    return audioPath;
}

/**
 * 主流程
 */
async function main(audioPath) {
    try {
        console.log(`\n=== 语音管道启动 ===`);
        console.log(`输入文件: ${audioPath}\n`);
        
        // Step 1: 语音识别
        const text = await transcribe(audioPath);
        
        // Step 2: 生成回复
        const reply = generateReply(text);
        
        // Step 3: 语音合成
        const audioFile = await synthesize(reply);
        
        // Step 4: 返回结果
        console.log(`\n=== 语音管道完成 ===`);
        console.log(`识别文字: ${text}`);
        console.log(`回复文字: ${reply}`);
        console.log(`语音文件: ${audioFile}`);
        
        return {
            success: true,
            originalText: text,
            replyText: reply,
            audioFile: audioFile
        };
        
    } catch (error) {
        console.error(`\n!!! 错误: ${error.message}`);
        return {
            success: false,
            error: error.message
        };
    }
}

// 导出
module.exports = { main };

// 如果直接运行
if (require.main === module) {
    const audioPath = process.argv[2];
    if (!audioPath) {
        console.error('用法: node voice-pipeline.js <音频文件路径>');
        process.exit(1);
    }
    main(audioPath).then(result => {
        console.log('\n结果:', JSON.stringify(result, null, 2));
    });
}
