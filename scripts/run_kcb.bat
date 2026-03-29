@echo off
cd /d D:\openclaw_workspace\skills\multi-agent-research
set SKIP_NEWS_SEARCH=1
set PYTHONIOENCODING=utf-8
echo [%date% %time%] Starting KCB batch with SKIP_NEWS_SEARCH=1 >> D:\openclaw_workspace\logs\kcb_batch_20260329_2259.log
python batch_runner.py --market 科创板 >> D:\openclaw_workspace\logs\kcb_batch_20260329_2259.log 2>&1
