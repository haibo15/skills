"""测试 Phase0 单只股票完整流程"""
import sys, asyncio
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')

from coordinator.phase0 import run_phase0

async def test():
    print("Testing Phase0 on 000100 (TCL科技)...")
    result = await run_phase0("000100", "TCL科技", force_refresh=True)
    print(f"Success: {result.get('success')}")
    print(f"Profile complete: {result.get('profile_complete')}")
    print(f"Profile path: {result.get('profile_path', '')}")
    profile_md = result.get('profile_md', '')
    print(f"Profile length: {len(profile_md)} chars")
    # Print first 500 chars
    print("\n--- Profile preview ---")
    print(profile_md[:500])
    print("--- END ---")

asyncio.run(test())
