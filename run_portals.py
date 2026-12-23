import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT))
from shared.db import STARTER_DEV_KEY, init_db

SERVICES = [
    ("udyam_portal.app:app",      8101, "Udyam Registration (Mock)"),
    ("jansamarth_portal.app:app", 8102, "JanSamarth Portal (Mock)"),
    ("digilocker_portal.app:app", 8103, "DigiLocker (Mock)"),
    ("gst_portal.app:app",        8104, "GST Portal (Mock)"),
    ("itr_portal.app:app",        8105, "Income Tax e-Filing (Mock)"),
    ("cibil_portal.app:app",      8106, "TransUnion CIBIL (Mock)"),
    ("bank_portal.app:app",       8107, "Demo Bank of India (Mock)"),
]

def main() -> None:
    init_db()
    print(f"Starter X-API-Key (scope=all): {STARTER_DEV_KEY}")
    procs = []
    for target, port, name in SERVICES:
        print(f"[start] {name:<28} -> http://127.0.0.1:{port}  (Swagger: /docs)")
        procs.append(subprocess.Popen(
            [sys.executable, "-m", "uvicorn", target, "--host", "127.0.0.1", "--port", str(port)],
            cwd=str(ROOT),
        ))
    print("\nPress Ctrl+C to stop all 7 mock portals.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping portals...")
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()

if __name__ == "__main__":
    main()
