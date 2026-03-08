@echo off
chcp 65001 >nul
title Stock Monitor

set SCRIPT_DIR=%~dp0
set PYTHON=C:\Users\bangsun\AppData\Local\Programs\Python\Python312\python.exe
set LOG_DIR=%USERPROFILE%\.stock_monitor
set PID_FILE=%LOG_DIR%\monitor.pid

if "%1"=="" goto usage
if "%1"=="start" goto start
if "%1"=="stop" goto stop
if "%1"=="status" goto status
if "%1"=="log" goto log
goto usage

:start
if exist "%PID_FILE%" (
    echo ⚠️ 监控进程已在运行
    type "%PID_FILE%"
    exit /b 1
)
echo 🚀 启动 Stock Monitor...
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"
start /b "" %PYTHON% "%SCRIPT_DIR%monitor_daemon.py" > "%LOG_DIR%\monitor.log" 2>&1
echo %time% > "%PID_FILE%"
echo ✅ 已启动
echo 📋 日志: %LOG_DIR%\monitor.log
goto end

:stop
if exist "%PID_FILE%" (
    echo 🛑 停止监控进程...
    del "%PID_FILE%"
    echo ✅ 已停止
) else (
    echo ⏹️ 没有运行中的进程
)
goto end

:status
if exist "%LOG_DIR%\monitor.log" (
    echo ✅ Stock Monitor
    echo.
    echo 最近日志:
    powershell -Command "Get-Content '%LOG_DIR%\monitor.log' -Tail 5"
) else (
    echo ⏹️ 监控未运行
)
goto end

:log
if exist "%LOG_DIR%\monitor.log" (
    powershell -Command "Get-Content '%LOG_DIR%\monitor.log' -Tail 20 -Wait"
) else (
    echo ⏹️ 暂无日志
)
goto end

:usage
echo Stock Monitor 控制脚本
echo.
echo 用法: control.bat [start^|stop^|status^|log]
echo.
echo   start   - 启动后台监控
echo   stop    - 停止监控
echo   status  - 查看状态
echo   log     - 查看实时日志

:end
