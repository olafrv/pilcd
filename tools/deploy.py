"""Copy the app to the Pico and restart it:  uv run tools/deploy.py"""
import subprocess
import sys
from pathlib import Path

DEVICE = Path(__file__).resolve().parent.parent / "device"

if not (DEVICE / "secrets.py").exists():
    sys.exit("device/secrets.py is missing: copy secrets.example.py there "
             "and fill it in.")
files = sorted(str(p) for p in DEVICE.iterdir()
               if p.suffix in (".py", ".bin", ".json") and p.name != "state.json")
sys.exit(subprocess.call(["uvx", "mpremote", "cp", *files, ":", "+", "reset"]))
