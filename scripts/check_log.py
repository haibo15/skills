import os
log_path = r'C:\Users\bangsun\AppData\Local\Temp\phase0_fill.log'
if os.path.exists(log_path):
    with open(log_path, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    ok_lines = [l for l in lines if 'complete=True' in l]
    print(f"Total lines in log: {len(lines)}")
    print(f"Lines with complete=True: {len(ok_lines)}")
    print(f"Last 3 lines:")
    for l in lines[-3:]:
        print(f"  {l.strip()}")
else:
    print(f"Log file not found: {log_path}")
