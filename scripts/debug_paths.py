from pathlib import Path
import sys

script_path = Path(r'D:\openclaw_workspace\scripts\batch_missing_bp.py')
print(f"Script: {script_path}")
print(f"Script parent: {script_path.parent}")

batch_dir = script_path.parent
print(f"Batch dir: {batch_dir}")

multi_agent = (batch_dir / ".." / "multi-agent-research").resolve()
print(f"Multi-agent dir: {multi_agent}")
print(f"Multi-agent exists: {multi_agent.exists()}")

coord_dir = multi_agent / "coordinator"
print(f"Coordinator dir: {coord_dir}")
print(f"Coordinator exists: {coord_dir.exists()}")

print(f"sys.path before insert:")
for p in sys.path[:5]:
    print(f"  {p}")

sys.path.insert(0, str(multi_agent))
sys.path.insert(0, str(coord_dir))

print(f"sys.path after insert:")
for p in sys.path[:5]:
    print(f"  {p}")

# Try importing
try:
    from coordinator.coordinator import analyze_stock
    print(f"Import SUCCESS: {analyze_stock}")
except Exception as e:
    print(f"Import FAILED: {e}")

# Check if coordinator package exists
coord_pkg = multi_agent / "coordinator"
init_file = coord_pkg / "__init__.py"
print(f"__init__.py exists: {init_file.exists()}")
print(f"Files in coordinator: {list(coord_pkg.glob('*'))}")
