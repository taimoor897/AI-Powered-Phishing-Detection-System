from dotenv import load_dotenv
import os
import time
import pandas as pd
import joblib
from flask import Flask, jsonify
from url_features import extract_features_from_url
from threading import Thread

# ===== Load environment variables =====
load_dotenv()
MODEL_PATH = os.getenv("MODEL_PATH", ".")

# ===== Load domain model =====
domain_model = joblib.load(os.path.join(MODEL_PATH, "domain_rf_model.pkl"))

# ===== Threat feed storage =====
threat_feed_results = []

# ===== Flask App =====
app = Flask(__name__)

# ===== Functions =====
def fetch_phishtank_feed():
    url = "https://data.phishtank.com/data/online-valid.csv"
    try:
        df = pd.read_csv(url)
        return df['url'].tolist()
    except Exception as e:
        print("⚠️ PhishTank fetch error:", e)
        return []

def process_threat_feed():
    while True:
        print("🔄 Fetching phishing feed…")
        urls = fetch_phishtank_feed()

        for url in urls:
            try:
                features = extract_features_from_url(url)
                df = pd.DataFrame([features])
                prediction = domain_model.predict(df)[0]
                status = "❌ Phishing" if int(prediction) == 1 else "✅ Legit"

                threat_feed_results.insert(0, {"url": url, "status": status})
                if len(threat_feed_results) > 50:
                    threat_feed_results.pop()
            except Exception as e:
                print("⚠️ Prediction error:", e)

        time.sleep(3600)  # Fetch every hour

# ===== Endpoint =====
@app.route('/get_threat_feed', methods=['GET'])
def get_threat_feed():
    return jsonify(list(threat_feed_results))

# ===== Run background thread =====
thread = Thread(target=process_threat_feed, daemon=True)
thread.start()

if __name__ == '__main__':
    print("🚀 Threat Feed Service running on port 5001")
    app.run(host='0.0.0.0', port=5001, debug=True)
