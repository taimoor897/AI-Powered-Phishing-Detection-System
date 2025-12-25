import os
import sqlite3
import time
import tempfile
import shutil
from urllib.parse import urlparse
import pandas as pd

# Import your ML model + feature extractor
from url_features import extract_features_from_url
from app import domain_model   # <-- your domain ML model
from app import socketio       # <-- for realtime push


CHROME_HISTORY_PATH = os.path.expanduser(
    "~/Library/Application Support/Google/Chrome/Default/History"
)

def get_recent_history(limit=30):
    """Reads recent Chrome history entries."""
    urls = []
    try:
        temp = tempfile.NamedTemporaryFile(delete=False)
        shutil.copy2(CHROME_HISTORY_PATH, temp.name)

        conn = sqlite3.connect(temp.name)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT url FROM urls 
            ORDER BY last_visit_time DESC
            LIMIT ?
        """, (limit,))

        for (url,) in cursor.fetchall():
            urls.append(url)

        conn.close()
    except Exception as e:
        print("⚠️ History read error:", e)

    return urls


def extract_domain(url):
    parsed = urlparse(url)
    return parsed.netloc


def start_history_polling():
    """Background thread that polls browser history every 30 sec."""
    print("🚀 History Poller started.")

    while True:
        urls = get_recent_history(limit=20)

        for url in urls:
            domain = extract_domain(url)
            if not domain:
                continue

            try:
                features = extract_features_from_url(domain)
                df = pd.DataFrame([features])
                pred = domain_model.predict(df)[0]
                result = "Phishing ❌" if int(pred) == 1 else "Legit ✅"

                # Emit realtime update to front-end
                socketio.emit("history_domain", {
                    "domain": domain,
                    "result": result,
                    "url": url
                })

                print(f"🌐 History ML Scan → {domain} → {result}")

            except Exception as e:
                print("⚠️ Domain ML error:", e)

        time.sleep(30)
