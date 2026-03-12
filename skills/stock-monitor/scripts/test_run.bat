@echo off
cd /d D:\openclaw_workspace\skills\stock-monitor\scripts
python test_eastmoney.py > test_output.txt 2>&1
echo Done
