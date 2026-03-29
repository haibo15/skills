# -*- coding: utf-8 -*-
import sys
import os
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
os.chdir(r'D:\openclaw_workspace\skills\multi-agent-research')

from batch_runner.cli import main

if __name__ == "__main__":
    manifest_name = '科创板'
    sys.argv = ['batch_runner.py', '--status', '--manifest', manifest_name]
    main()