const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');

// 使用Edge浏览器转换HTML为PDF
const htmlFile = 'C:\\Users\\bangsun\\.openclaw\\workspace\\bingsnow\\articles\\001.html';
const pdfFile = 'C:\\Users\\bangsun\\.openclaw\\workspace\\bingsnow\\articles\\001.pdf';

const edgePath = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';

// 使用Edge headless模式打印为PDF
const cmd = `"${edgePath}" --headless --disable-gpu --print-to-pdf="${pdfFile}" "${htmlFile}"`;

console.log('正在转换HTML为PDF...');
exec(cmd, { cwd: path.dirname(htmlFile) }, (error, stdout, stderr) => {
  if (error) {
    console.error('转换失败:', error.message);
    // 尝试不使用--headless
    console.log('尝试使用非headless模式...');
    const cmd2 = `"${edgePath}" --print-to-pdf="${pdfFile}" "${htmlFile}"`;
    exec(cmd2, (err2, stdout2, stderr2) => {
      if (err2) {
        console.error('再次失败:', err2.message);
      } else {
        console.log('PDF生成成功!');
      }
    });
  } else {
    console.log('PDF生成成功:', pdfFile);
  }
});
