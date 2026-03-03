# Polymarket Iran War Monitor Script
# 查询伊朗战争相关的预测市场数据

$ErrorActionPreference = "Continue"

function Get-PolymarketData {
    param(
        [string]$ApiEndpoint = "https://clob.polymarket.com/markets"
    )
    
    try {
        # 获取伊朗相关市场
        $markets = Invoke-RestMethod -Uri "https://clob.polymarket.com/markets?filter=%7B%22active%22%3Atrue%2C%22closed%22%3Afalse%7D" -Method GET -TimeoutSec 30
        
        # 过滤伊朗相关市场
        $iranMarkets = $markets | Where-Object { 
            $_.question -match "iran|iranian|israel.*iran|iran.*israel|tehran|persian" -or
            $_.description -match "iran|iranian|israel.*iran|iran.*israel|tehran|persian"
        } | Select-Object -First 10
        
        return $iranMarkets
    }
    catch {
        Write-Host "Error fetching markets: $_"
        return @()
    }
}

function Get-CeasefireProbability {
    # 查询美伊停火概率
    try {
        $response = Invoke-RestMethod -Uri "https://clob.polymarket.com/markets?filter=%7B%22active%22%3Atrue%2C%22question%22%3A%22Will%20there%20be%20a%20US-Iran%20ceasefire%22%7D" -Method GET -TimeoutSec 30
        if ($response -and $response.Count -gt 0) {
            $market = $response[0]
            # 获取当前价格（概率）
            $clobTokenIds = $market.clobTokenIds
            if ($clobTokenIds -and $clobTokenIds.Count -gt 0) {
                $tokenId = $clobTokenIds[0]
                $priceResponse = Invoke-RestMethod -Uri "https://clob.polymarket.com/prices?ids=$tokenId" -Method GET -TimeoutSec 10
                if ($priceResponse.$tokenId) {
                    return [double]$priceResponse.$tokenId
                }
            }
        }
    }
    catch {
        Write-Host "Error fetching ceasefire probability: $_"
    }
    return $null
}

# 主逻辑
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Write-Host "=== Polymarket Iran War Monitor ==="
Write-Host "Time: $timestamp"

# 检查停火概率
$ceasefireProb = Get-CeasefireProbability
Write-Host "Ceasefire Probability: $($ceasefireProb * 100)%"

if ($ceasefireProb -and $ceasefireProb -gt 0.90) {
    Write-Host "WAR ENDED: Ceasefire probability > 90%"
    Write-Host "##RESULT:CEASEFIRE"
    exit 0
}

# 获取伊朗相关市场
$markets = Get-PolymarketData

if ($markets.Count -eq 0) {
    Write-Host "No Iran-related markets found"
    exit 1
}

# 输出结果
Write-Host "`n=== Top Iran War Markets ==="
$output = @()
$output += "## Polymarket 伊朗战争相关市场 ( $($markets.Count) 个)"
$output += ""

$idx = 1
foreach ($market in $markets) {
    $output += "$idx. **$($market.question)**"
    $output += "   - 描述: $($market.description)"
    $output += "   - 结束日期: $($market.endDate)"
    $output += ""
    $idx++
}

$output | ForEach-Object { Write-Host $_ }

# 保存结果供cron使用
$output | Out-File -FilePath "D:\openclaw_workspace\data\polymarket_iran.txt" -Encoding UTF8

Write-Host "`nData saved to D:\openclaw_workspace\data\polymarket_iran.txt"
