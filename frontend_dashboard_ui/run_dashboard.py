"""Start the KHJ230 dashboard.

    python frontend_dashboard_ui/run_dashboard.py            # http://127.0.0.1:8230
    python frontend_dashboard_ui/run_dashboard.py --port 9000 --no-browser
"""
import sys
import threading
import webbrowser
from pathlib import Path

import uvicorn

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "server"))

if __name__ == "__main__":
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8230
    url = f"http://127.0.0.1:{port}/"
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    print(f"KHJ230 dashboard: {url}  (read-only; Ctrl+C to stop)")
    uvicorn.run("app:app", host="127.0.0.1", port=port, app_dir=str(HERE / "server"), log_level="warning")
