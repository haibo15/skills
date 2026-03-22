$ErrorActionPreference = 'SilentlyContinue'

Add-Type -AssemblyName System.Net.Security
Add-Type -AssemblyName System.Security

$client = New-Object System.Net.Sockets.TcpClient
$client.Connect('imap.exmail.qq.com', 993)
$stream = $client.GetStream()
$sslStream = New-Object System.Net.Security.SslStream($stream, $false, {$true})
$sslStream.AuthenticateAsClient('imap.exmail.qq.com')
$reader = New-Object System.IO.StreamReader($sslStream, [System.Text.Encoding]::UTF8)
$writer = New-Object System.IO.StreamWriter($sslStream, [System.Text.Encoding]::UTF8)
$writer.AutoFlush = $true

function send($cmd) { $writer.WriteLine($cmd); Start-Sleep -Milliseconds 300 }
function readLines() { 
    $lines = @()
    Start-Sleep -Milliseconds 500
    while($reader.Peek() -ge 0) { $lines += $reader.ReadLine() }
    return $lines
}

# Login
$resp = send('A001 LOGIN yuhb@bsfit.com.cn rbttxtqzN5gt5pBd')
$lines = readLines

# Select INBOX
$resp = send('A002 SELECT INBOX')
$lines = readLines

# Search today's unread
$resp = send('A003 SEARCH UNSEEN SINCE "22-Mar-2026"')
$todayUnread = readLines

# Search all unread
$resp = send('A004 SEARCH UNSEEN')
$allUnread = readLines

# Logout
send('A005 LOGOUT')
readLines

Write-Host "=== 今日未读 ==="
Write-Host $todayUnread
Write-Host "=== 全部未读 ==="
Write-Host $allUnread

$client.Close()
