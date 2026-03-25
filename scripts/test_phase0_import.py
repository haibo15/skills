import sys
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')
try:
    from coordinator.phase0 import run_phase0
    print("Phase0 imported OK")
except Exception as e:
    print(f"Import error: {e}")
