# download-transcribe.ps1
# 下载音视频并转录成文字

param(
    [Parameter(Mandatory=$true)]
    [string]$Url,
    
    [string]$OutputDir = "$env:TEMP\dl_transcribe"
)

$ErrorActionPreference = "Stop"

# ffmpeg 路径 (winget 安装)
$ffmpegPath = "C:\Users\bangsun\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin"
$env:PATH = "$ffmpegPath;$env:PATH"

function Get-Platform {
    param([string]$url)
    
    if ($url -match "bilibili\.com" -or $url -match "b23\.tv") {
        return "bilibili"
    }
    elseif ($url -match "xiaoyuzhou\.fm" -or $url -match "xiaoyuzhou") {
        return "xiaoyuzhou"
    }
    elseif ($url -match "douyin\.com") {
        return "douyin"
    }
    elseif ($url -match "youtube\.com" -or $url -match "youtu\.be") {
        return "youtube"
    }
    else {
        return "generic"
    }
}

function Get-AudioFormat {
    param([string]$platform)
    
    switch ($platform) {
        "bilibili" { return "mp3" }
        "xiaoyuzhou" { return "m4a" }
        default { return "mp3" }
    }
}

# 创建输出目录
if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$audioFile = Join-Path $OutputDir "audio_$timestamp"
$platform = Get-Platform -url $Url

Write-Host "[LINK] Detected platform: $platform"
Write-Host "[DOWN] Starting download..."

# 下载音频
$ytDlpArgs = @(
    $Url,
    "-x",
    "--audio-format", (Get-AudioFormat -platform $platform),
    "--audio-quality", "0",
    "-o", "$audioFile.%(ext)s",
    "--no-playlist",
    "--no-warnings",
    "-k"
)

& yt-dlp @ytDlpArgs

# 查找最新下载的音频文件
$downloadedFile = Get-ChildItem -Path $OutputDir -Filter "audio_*.*" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $downloadedFile) {
    $downloadedFile = Get-ChildItem -Path $OutputDir -Filter "*.mp3" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
}
if (-not $downloadedFile) {
    $downloadedFile = Get-ChildItem -Path $OutputDir -Filter "*.m4a" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
}
if (-not $downloadedFile) {
    $downloadedFile = Get-ChildItem -Path $OutputDir -Filter "*.mp4" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
}

if (-not $downloadedFile) {
    Write-Error "Download failed: no audio file found"
    exit 1
}

Write-Host "[OK] Download complete: $($downloadedFile.Name)"
Write-Host "[...] Starting transcription..."

$audioPath = $downloadedFile.FullName
# 转录文件路径
$transcriptFile = Join-Path $OutputDir "transcript_$timestamp.txt"

# 转录 - 在Python中设置PATH
$scriptFile = Join-Path $OutputDir "transcribe_$timestamp.py"
$whisperScript = @"
import os
import sys
ffmpeg_bin = r'C:\\Users\\bangsun\\AppData\\Local\\Microsoft\\WinGet\\Packages\\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-8.0.1-full_build\\bin'
os.environ['PATH'] = ffmpeg_bin + os.pathsep + os.environ.get('PATH', '')
os.environ['FFMPEG_BINARY'] = os.path.join(ffmpeg_bin, 'ffmpeg.exe')

import whisper
model = whisper.load_model('base')
result = model.transcribe(r'$($audioPath.Replace('\', '\\'))', language='zh')

output_file = r'$($transcriptFile.Replace('\', '\\'))'
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(result['text'])

print('DONE')
"@

$whisperScript | Out-File -FilePath $scriptFile -Encoding UTF8

# 运行转录
$ErrorActionPreference = "Continue"
py $scriptFile 2>&1 | Out-Null

# 读取转录结果
if (Test-Path $transcriptFile) {
    Write-Host "[OK] Transcribe complete!"
    Write-Host "[FILE] Saved: $transcriptFile"
} else {
    Write-Host "[!] Transcript file not found"
}

# 清理
Remove-Item $scriptFile -Force -ErrorAction SilentlyContinue
Remove-Item $audioPath -Force -ErrorAction SilentlyContinue
