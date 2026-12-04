"""Lance un atelier monoposte, puis ouvre son interface quand elle répond."""
import os
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8765"


def open_when_ready():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(80):
        time.sleep(0.25)
        try:
            with opener.open(URL, timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(URL)
                    return
        except OSError:
            continue


if __name__ == "__main__":
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    # Charge le module avant de démarrer le fil qui ouvre le navigateur.
    from backend.app import app

    print(f"EduPrivacy • {URL} • Ctrl+C pour arrêter", flush=True)
    threading.Thread(target=open_when_ready, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)
