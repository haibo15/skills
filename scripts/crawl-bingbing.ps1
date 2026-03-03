$cookie = "cookiesu=751741587379783; device_id=92fdeaaf6b9593e9cb4f9ccf0730a401; bid=4ca071ea0b8132cc29fd1944519a9ff3_m82p5abn; __utmz=1.1749518394.1.1.utmcsr=(direct)|utmccn=(direct)|utmcmd=(none); xq_is_login=1; u=4588947599; __utma=1.919320049.1749518394.1760582899.1760592566.6; _c_WBKFRo=SC29RSsUKNbyInWp2RQbKPWhu7l8tNoC9HaHkekY; Hm_lvt_1db88642e346389874251b5a1eded6e3=1772088244,1772154989,1772414551,1772501121; HMACCOUNT=91B38705CFFA107E; Hm_lpvt_1db88642e346389874251b5a1eded6e3=1772508157; .thumbcache_f24b8bbe5a5934237bbc0eda20c1b6e7=WPdIT1W9DXRaIWukQE+63yYr3F1FoZZr8KL8uxaN2qP0CK73lIHM69sRgFiOYlhn/7lEO42LaeGkWJIulPNm8A%3D%3D; ssxmod_itna=1-YqA20KAKDvP_2x4uxRxQ94iKxCq0Q5GRDeq0dGMYxIdq7=GFKDCx7KOvwjb5tUheD0iw46qdtC756et9xGN5o3xiNDAZ40iDCfnd4dDUMD5GQO41D53=1QDjTsDrMuO_eeC3HzMPqGN7NymkQVmwj084GLDY=DCwIx9obD4bdDt4DIDAYDDxDWIeGIDGYD7hTr5pTDm3_Q4xGy8nTDA3WDbhTdxiUYDDUfFn4a/eYD0qAmx45403yrHCyijDDSAOWYBeDMWxGXbAkGBnHXx5AT5Z8YUcodhPFDtqD94hTDbfrdmguWX6eY14m3r7CTobDWAhqFDPYGitDx32NFYPlxmF0tB0rKRr02DyhW8b74p5qT7Yi51HlAyZRvQ32PVrD5DP4ATtD=T4=l2x3wrWTotGqiWN/xiSubADiBGxEDPzANbimDWeEGDD; ssxmod_itna2=1-YqA20KAKDvP_2x4uxRxQ94iKxCq0Q5GRDeq0dGMYxIdq7=GFKDCx7KOvwjb5tUheD0iw46qdtC756et3xAEbDdP13aEbNBi3NsxHQ7oPGCjbpFWxD"
$outputDir = 'D:\openclaw_workspace\data\bingbing-posts'
$total = 0

function Get-PageData($p) {
    $ts = [int](Get-Date -UFormat %s)
    $url = "https://xueqiu.com/user/statuses/7143769715?page=$p&size=30&_=$ts"
    try {
        $headers = @{
            'Cookie' = $cookie
            'User-Agent' = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        $r = Invoke-RestMethod -Uri $url -Headers $headers -TimeoutSec 15
        return $r
    } catch {
        Write-Host "Error page $p : $_"
        return $null
    }
}

for ($page = 1; $page -le 500; $page++) {
    Write-Host "Page $page..."
    $data = Get-PageData $page
    
    if ($data -and $data.statuses) {
        $count = $data.statuses.Count
        $total += $count
        
        $data.statuses | ForEach-Object {
            $id = $_.id
            $txt = $_.text -replace '<[^>]+>', ''
            $created = [datetime]::FromUnixTimeSeconds($_.created_at)
            $fname = "$outputDir\$id.txt"
            "$created`t$txt" | Out-File -FilePath $fname -Encoding utf8
        }
        
        Write-Host "  -> $count posts, total: $total"
        
        if ($page % 10 -eq 0) {
            "$page`t$total" | Out-File -FilePath "$outputDir\sum.txt" -Encoding utf8
        }
        
        Start-Sleep -Milliseconds 600
    } else {
        Write-Host "No more data at page $page"
        break
    }
}

Write-Host "Finished! Total: $total"
