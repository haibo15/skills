/**
 * MiniMax TTS HD 语音合成脚本 v2
 * 使用 MiniMax Token Plan API 生成高质量语音
 * 
 * 用法: 
 *   node minimax-tts-hd.js --text "要转换的文本" --output d:/output.mp3
 *   node minimax-tts-hd.js --text "你好" --voice female-tianmei
 * 
 * 环境变量: MINIMAX_API_KEY - 你的 Token Plan API Key
 */

const https = require('https');
const fs = require('fs');
const path = require('path');
const { Buffer } = require('buffer');

// ========== 配置区 ==========
const VOICE_ID = process.env.TTS_VOICE || 'female-tianmei';  // 音色: female-tianmei(甜美), female-shaonv(少女), female-yujie(御姐)
const SPEED = parseFloat(process.env.TTS_SPEED || '1');      // 语速: 0.5-2.0
// ========== 配置区 ==========

/**
 * 调用 MiniMax TTS HD API
 */
function callTTSAPI(text, options = {}) {
  return new Promise((resolve, reject) => {
    const voice_id = options.voice_id || VOICE_ID;
    const speed = options.speed || SPEED;
    const model = options.model || 'speech-2.8-hd';

    const postData = JSON.stringify({
      model: model,
      text: text,
      stream: false,
      voice_setting: {
        voice_id: voice_id,
        speed: speed,
        vol: 1,
        pitch: 0,
        emotion: options.emotion || 'happy'
      },
      audio_setting: {
        sample_rate: 32000,
        bitrate: 128000,
        format: 'mp3',
        channel: 1
      },
      subtitle_enable: false
    });

    const apiKey = process.env.MINIMAX_API_KEY;
    if (!apiKey) {
      reject(new Error('MINIMAX_API_KEY 环境变量未设置！'));
      return;
    }

    const options_req = {
      hostname: 'api.minimaxi.com',
      path: '/v1/t2a_v2',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${apiKey}`,
        'Content-Length': Buffer.byteLength(postData)
      }
    };

    const req = https.request(options_req, (res) => {
      let data = [];
      res.on('data', (chunk) => data.push(chunk));
      res.on('end', () => {
        try {
          const result = JSON.parse(Buffer.concat(data).toString());
          if (result.data && result.data.audio) {
            resolve({
              audio: Buffer.from(result.data.audio, 'hex'),
              extra_info: result.extra_info
            });
          } else {
            reject(new Error(`API 返回错误: ${JSON.stringify(result)}`));
          }
        } catch (e) {
          reject(new Error(`解析响应失败: ${e.message}`));
        }
      });
    });

    req.on('error', reject);
    req.write(postData);
    req.end();
  });
}

/**
 * 解析命令行参数
 */
function parseArgs() {
  const args = process.argv.slice(2);
  const result = { text: null, output: null, voice: null, speed: null };
  
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--text' && i + 1 < args.length) {
      result.text = args[i + 1];
      i++;
    } else if (args[i] === '--output' && i + 1 < args.length) {
      result.output = args[i + 1];
      i++;
    } else if (args[i] === '--voice' && i + 1 < args.length) {
      result.voice = args[i + 1];
      i++;
    } else if (args[i] === '--speed' && i + 1 < args.length) {
      result.speed = parseFloat(args[i + 1]);
      i++;
    } else if (!result.text) {
      // 第一个非选项参数当作文本
      result.text = args[i];
    }
  }
  
  return result;
}

/**
 * 显示帮助
 */
function showHelp() {
  console.log(`
╔══════════════════════════════════════════════════════════╗
║          MiniMax TTS HD 语音合成工具 v2                  ║
╠══════════════════════════════════════════════════════════╣
║  用法:                                                    ║
║    node minimax-tts-hd.js --text "文本" --output path.mp3 ║
║                                                          ║
║  参数:                                                    ║
║    --text "文本"      要转换的文本 (必填)                   ║
║    --output path      输出MP3文件路径 (必填)               ║
║    --voice name      音色名称 (可选)                       ║
║    --speed 0.5-2.0   语速 (可选，默认1.0)                 ║
║                                                          ║
║  示例:                                                    ║
║    node minimax-tts-hd.js --text "你好" --output hi.mp3   ║
║    node minimax-tts-hd.js --text "你好" --output hi.mp3   ║
║       --voice female-shaonv --speed 1.2                  ║
║                                                          ║
║  可用音色:                                                ║
║    female-tianmei    甜美女性音色 (默认)                   ║
║    female-shaonv     少女音色                             ║
║    female-yujie      御姐音色                             ║
║    female-chengshu   成熟女性音色                          ║
║    male-qn-qingse    青涩青年音色                         ║
║    male-qn-badao     霸道青年音色                         ║
║    cartoon_pig       卡通猪小琪 🐷                         ║
║                                                          ║
║  环境变量:                                                ║
║    MINIMAX_API_KEY   你的 Token Plan API Key             ║
║    TTS_VOICE         默认音色 (可选)                      ║
║    TTS_SPEED         默认语速 (可选)                      ║
╚══════════════════════════════════════════════════════════╝
  `);
}

/**
 * 主函数
 */
async function main() {
  const args = parseArgs();
  
  // 显示帮助或无参数
  if (!args.text || args.text === '--help' || args.text === '-h') {
    showHelp();
    return;
  }
  
  if (!args.output) {
    console.error('❌ 错误: 请指定输出文件路径 (--output)');
    console.error('   示例: node minimax-tts-hd.js --text "你好" --output hello.mp3');
    process.exit(1);
  }

  const outputPath = path.resolve(args.output);
  const options = {
    voice_id: args.voice || VOICE_ID,
    speed: args.speed || SPEED
  };

  try {
    console.log(`🎤 正在生成语音...`);
    console.log(`   文本: ${args.text.substring(0, 80)}${args.text.length > 80 ? '...' : ''}`);
    console.log(`   音色: ${options.voice_id}`);
    console.log(`   语速: ${options.speed}`);
    
    const result = await callTTSAPI(args.text, options);
    
    fs.writeFileSync(outputPath, result.audio);
    
    const stats = fs.statSync(outputPath);
    console.log(`\n✅ 成功！`);
    console.log(`   文件: ${outputPath}`);
    console.log(`   大小: ${(stats.size / 1024).toFixed(2)} KB`);
    console.log(`   音频长度: ${result.extra_info?.audio_length || '?'} ms`);
    
  } catch (error) {
    console.error(`\n❌ 错误: ${error.message}`);
    process.exit(1);
  }
}

main();
