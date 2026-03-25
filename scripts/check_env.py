import os, sys
api_key = os.environ.get("MINIMAX_API_KEY", "")
print(f"API key length: {len(api_key)}")
if len(api_key) > 0:
    print(f"API key prefix: {api_key[:4]}...")
else:
    print("API key NOT FOUND!")
# Also check if python is in PATH
import shutil
print(f"Python: {shutil.which('python')}")
print(f"Python exe: {sys.executable}")
