# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')
from batch_runner.cli import main
if __name__ == "__main__":
    # Override window: set window_start=00:00, window_end=23:59 to allow running anytime
    sys.argv = ['batch_runner.py', '--manifest', '科创板', '--all-incomplete', '--no-sleep', '--window-start', '00:00', '--window-end', '23:59']
    main()