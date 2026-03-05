# 安装前安全扫描脚本
# 用法: .\install-safe.ps1 <skill-slug>

param([string]$SkillSlug)

if (-not $SkillSlug) {
    Write-Host "用法: .\install-safe.ps1 <skill-slug>"
    exit 1
}

$TempDir = "temp-scan"

Write-Host "=== 1. 预览技能 ===" -ForegroundColor Cyan
clawhub inspect $SkillSlug

Write-Host "`n=== 2. 临时安装 ===" -ForegroundColor Cyan
New-Item -ItemType Directory -Path $TempDir -Force | Out-Null
clawhub install $SkillSlug --dir $TempDir

Write-Host "`n=== 3. 安全扫描 ===" -ForegroundColor Cyan
uvx snyk-agent-scan@latest --skills "$TempDir\$SkillSlug"

Write-Host "`n" -NoNewline
$confirm = Read-Host "确认安装? (y/n)"
if ($confirm -eq "y") {
    if (Test-Path "skills\$SkillSlug") {
        Remove-Item "skills\$SkillSlug" -Recurse -Force
    }
    Move-Item "$TempDir\$SkillSlug" "skills\" -Force
    Remove-Item $TempDir -Recurse -Force
    Write-Host "安装完成" -ForegroundColor Green
} else {
    Remove-Item $TempDir -Recurse -Force
    Write-Host "已取消" -ForegroundColor Yellow
}
