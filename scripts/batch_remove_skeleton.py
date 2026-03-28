"""
Batch process: remove skeleton BP sections from all research reports.
"""
import sys
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from remove_skeleton_bp import process_file, process_directory

def main():
    reports_dir = Path(r'D:\openclaw_workspace\skills\multi-agent-research\reports')
    
    all_dirs = [d for d in reports_dir.iterdir() if d.is_dir()]
    total_dirs = len(all_dirs)
    print(f"Total stock directories: {total_dirs}")
    
    processed = 0
    modified = 0
    errors = 0
    
    for i, dir_path in enumerate(all_dirs):
        report_files = list(dir_path.rglob("*.md"))
        for f in report_files:
            changed, msg = process_file(f)
            processed += 1
            if changed:
                modified += 1
            if msg.startswith("Read error"):
                errors += 1
                print(f"ERROR: {f}: {msg}")
        
        if (i + 1) % 100 == 0:
            print(f"Progress: {i+1}/{total_dirs} dirs, {processed} files processed, {modified} modified")
    
    print(f"\n=== FINAL RESULTS ===")
    print(f"Total files processed: {processed}")
    print(f"Files modified: {modified}")
    print(f"Files with errors: {errors}")

if __name__ == "__main__":
    main()
