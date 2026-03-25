import sys
sys.path.insert(0, r'D:\openclaw_workspace\skills\multi-agent-research')

# Try importing sessions_spawn from various places
try:
    from coordinator import sessions_spawn
    print("Found in coordinator")
except ImportError:
    pass

try:
    from main import sessions_spawn
    print("Found in main")
except ImportError as e:
    print(f"Not in main: {e}")

# Check if it's available globally
try:
    import main
    if hasattr(main, 'sessions_spawn'):
        print("sessions_spawn in main module: YES")
    else:
        print("sessions_spawn in main module: NO")
except ImportError as e:
    print(f"Can't import main: {e}")
