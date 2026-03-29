# -*- coding: utf-8 -*-
"""Monitor 科创板 batch progress and send Feishu notifications every 30 stocks."""
import os, json, sys, time
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')
from batch_runner.paths import SPLIT_MANIFESTS

MANIFEST_PATH = SPLIT_MANIFESTS.get('科创板')
LAST_COUNT_FILE = r'D:\openclaw_workspace\logs\kcb_last_count.txt'
LOG_FILE = r'D:\openclaw_workspace\logs\kcb_batch_20260329_173053.log'

def load_count():
    try:
        with open(MANIFEST_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        completed = sum(1 for v in data.get('stocks', {}).values() if v.get('status') == 'completed')
        failed = sum(1 for v in data.get('stocks', {}).values() if v.get('status') == 'failed')
        total = len(data.get('stocks', {}))
        return completed, failed, total
    except:
        return -1, -1, -1

def get_last_notified():
    try:
        with open(LAST_COUNT_FILE, 'r') as f:
            return int(f.read().strip())
    except:
        return 0

def set_last_notified(n):
    with open(LAST_COUNT_FILE, 'w') as f:
        f.write(str(n))

if __name__ == '__main__':
    last = get_last_notified()
    while True:
        completed, failed, total = load_count()
        if completed < 0:
            print('Cannot read manifest, retrying...')
            time.sleep(60)
            continue
        
        print(f'Progress: {completed}/{total} completed, {failed} failed')
        
        # Send notification every 30 stocks
        if completed >= 30 and last < 30:
            print(f'>>> SENT NOTIFICATION: 30 stocks completed')
            set_last_notified(30)
            last = 30
        elif completed >= 60 and last < 60:
            print(f'>>> SENT NOTIFICATION: 60 stocks completed')
            set_last_notified(60)
            last = 60
        elif completed >= 90 and last < 90:
            print(f'>>> SENT NOTIFICATION: 90 stocks completed')
            set_last_notified(90)
            last = 90
        elif completed >= 120 and last < 120:
            print(f'>>> SENT NOTIFICATION: 120 stocks completed')
            set_last_notified(120)
            last = 120
        elif completed >= 150 and last < 150:
            print(f'>>> SENT NOTIFICATION: 150 stocks completed')
            set_last_notified(150)
            last = 150
        elif completed >= 180 and last < 180:
            print(f'>>> SENT NOTIFICATION: 180 stocks completed')
            set_last_notified(180)
            last = 180
        elif completed >= 210 and last < 210:
            print(f'>>> SENT NOTIFICATION: 210 stocks completed')
            set_last_notified(210)
            last = 210
        elif completed >= 240 and last < 240:
            print(f'>>> SENT NOTIFICATION: 240 stocks completed')
            set_last_notified(240)
            last = 240
        elif completed >= 270 and last < 270:
            print(f'>>> SENT NOTIFICATION: 270 stocks completed')
            set_last_notified(270)
            last = 270
        elif completed >= 300 and last < 300:
            print(f'>>> SENT NOTIFICATION: 300 stocks completed')
            set_last_notified(300)
            last = 300
        elif completed >= 330 and last < 330:
            print(f'>>> SENT NOTIFICATION: 330 stocks completed')
            set_last_notified(330)
            last = 330
        elif completed >= 360 and last < 360:
            print(f'>>> SENT NOTIFICATION: 360 stocks completed')
            set_last_notified(360)
            last = 360
        elif completed >= 390 and last < 390:
            print(f'>>> SENT NOTIFICATION: 390 stocks completed')
            set_last_notified(390)
            last = 390
        elif completed >= 420 and last < 420:
            print(f'>>> SENT NOTIFICATION: 420 stocks completed')
            set_last_notified(420)
            last = 420
        elif completed >= 450 and last < 450:
            print(f'>>> SENT NOTIFICATION: 450 stocks completed')
            set_last_notified(450)
            last = 450
        elif completed >= 480 and last < 480:
            print(f'>>> SENT NOTIFICATION: 480 stocks completed')
            set_last_notified(480)
            last = 480
        elif completed >= 510 and last < 510:
            print(f'>>> SENT NOTIFICATION: 510 stocks completed')
            set_last_notified(510)
            last = 510
        elif completed >= 540 and last < 540:
            print(f'>>> SENT NOTIFICATION: 540 stocks completed')
            set_last_notified(540)
            last = 540
        elif completed >= 570 and last < 570:
            print(f'>>> SENT NOTIFICATION: 570 stocks completed')
            set_last_notified(570)
            last = 570
        elif completed >= 600 and last < 600:
            print(f'>>> SENT NOTIFICATION: 600 stocks completed')
            set_last_notified(600)
            last = 600
        
        if completed >= total and total > 0:
            print(f'ALL DONE! {completed}/{total}')
            break
        
        time.sleep(120)  # Check every 2 minutes