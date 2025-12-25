from dotenv import load_dotenv
import os
import re
import sys
import joblib
import pandas as pd
from flask import Flask, request, jsonify
from flask_cors import CORS
from url_features import extract_features_from_url
import requests
from threading import Thread
from datetime import datetime
import random
import time

# Store results for dashboard



# ===== USER ISSUE STORE =====
reported_issues = []



# ===== Load Environment Variables =====
load_dotenv()
MODEL_PATH = os.getenv("MODEL_PATH", ".")
PORT = int(os.getenv("PORT", 5000))


print("✅ Starting Flask app...")


# ===== Load Models =====
try:
   email_model = joblib.load(os.path.join(MODEL_PATH, "phishing_model.pkl"))
   vectorizer = joblib.load(os.path.join(MODEL_PATH, "tfidf_vectorizer.pkl"))
   domain_model = joblib.load(os.path.join(MODEL_PATH, "domain_rf_model.pkl"))


   # Attempt to load optional SQLi model & vectorizer
   try:
       sqli_model = joblib.load(os.path.join(MODEL_PATH, "models/sqli_rf_model.pkl"))
       sqli_vectorizer = joblib.load(os.path.join(MODEL_PATH, "models/sqli_tfidf_vectorizer.pkl"))
       print("✅ SQLi model & vectorizer loaded!")
   except Exception as e:
       sqli_model = None
       sqli_vectorizer = None
       print(f"ℹ️ SQLi model not found or failed to load (optional). To enable ML-based SQLi detection, place 'sqli_rf_model.pkl' and 'sqli_tfidf_vectorizer.pkl' in {MODEL_PATH}. Error: {e}")


   print("✅ Models loaded successfully!")
except Exception as e:
   print(f"❌ Error loading model(s): {e}")
   sys.exit(1)


# ===== Initialize Flask =====
app = Flask(__name__)
CORS(app)
# ===== Threat Feed Cache =====
cached_threat_feed = []


def fetch_phishtank_feed():
    global cached_threat_feed
    while True:
        try:
            res = requests.get(
                "https://openphish.com/feed.txt",
                timeout=30,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            if res.status_code == 200:
                urls = res.text.splitlines()  # ✅ TEXT, not JSON

                feed = [
                    {
                        "title": f"Phishing URL detected: {url}",
                        "severity": "high",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    for url in urls[:50] if url.strip()
                ]

                cached_threat_feed = feed
                print(f"✅ OpenPhish feed updated: {len(feed)} entries")

            else:
                print(f"⚠️ OpenPhish HTTP error: {res.status_code}")

        except Exception as e:
            print(f"⚠️ Error fetching OpenPhish feed: {e}")

        time.sleep(300)  # refresh every 5 minutes


# Start background thread
Thread(target=fetch_phishtank_feed, daemon=True).start()





# SocketIO for realtime alerts
from flask_socketio import SocketIO, emit, join_room, leave_room
socketio = SocketIO(app, cors_allowed_origins="*")  # tighten origins in production


# ===== Poller import guarded to avoid crashing app if Gmail token is bad =====
polled_results = []
try:
   if os.getenv("DISABLE_POLLING", "0") != "1":
       # lazy import to avoid immediate token-refresh errors on import time
       from poll_emails import start_background_polling, polled_results as _polled_results
       # ensure polled_results reference points to the poller's list if present
       if isinstance(_polled_results, list):
           polled_results = _polled_results
       try:
           start_background_polling()
           print("🚀 Background Gmail polling started.")
       except Exception as e:
           print("⚠️ Could not start background poller:", e)
   else:
       print("⚠️ Polling disabled via DISABLE_POLLING=1")
except Exception as e:
   print("⚠️ Poller import/init failed (continuing without poller):", e)
   # keep polled_results as an empty list fallback
   polled_results = []


# ===== Utility: Clean Text =====
def clean_text(text):
   text = re.sub(r"http\S+|www\S+|https\S+", '', text)
   text = re.sub(r"\@[A-Za-z0-9_]+|\#", '', text)
   text = re.sub(r"[^A-Za-z0-9 ]+", ' ', text)
   return text.lower().strip()


# ===== SQLi Heuristic (existing) =====
_RE_SQL_KEYWORDS = re.compile(
   r'\b(select|union|insert|update|delete|drop|where|from|and|or|alter|benchmark|sleep)\b', re.I
)
_RE_SQL_SPECIAL = re.compile(r"(--|;|/\*|\*/|')")


def heuristic_sqli_score(s: str) -> float:
   """Return a 0..1 heuristic score for SQLi-like content."""
   if not s:
       return 0.0
   score = 0.0
   if _RE_SQL_KEYWORDS.search(s):
       score += 0.55
   if _RE_SQL_SPECIAL.search(s):
       score += 0.35
   if len(s) > 100:
       score += 0.05
   return min(1.0, score)


# thresholds can be overridden via environment variables
ML_THRESHOLD = float(os.getenv("SQLI_ML_THRESHOLD", 0.60))
HEURISTIC_THRESHOLD = float(os.getenv("SQLI_RULE_THRESHOLD", 0.40))


# ===== Helper: analyze text for SQLi (centralized) =====
def analyze_text_for_sqli(text: str):
   """Analyze text for SQLi using ML (if available) + heuristic. Returns dict."""
   text = (text or '').strip()
   ml_proba = None
   if sqli_model is not None and sqli_vectorizer is not None:
       try:
           X = sqli_vectorizer.transform([text])
           # assume binary classifier where class 1 == attack
           if hasattr(sqli_model, 'predict_proba'):
               ml_proba = float(sqli_model.predict_proba(X)[0][1])
           else:
               # fall back to predict (0/1) mapped to 0.0/1.0
               ml_proba = float(sqli_model.predict(X)[0])
       except Exception as e:
           print(f"⚠️ SQLi ML prediction error: {e}")
           ml_proba = None


   rule_score = heuristic_sqli_score(text)


   if ml_proba is not None:
       is_attack = (ml_proba >= ML_THRESHOLD) or (rule_score >= HEURISTIC_THRESHOLD)
   else:
       is_attack = (rule_score >= HEURISTIC_THRESHOLD)


   result = {
       'text': text,
       'prediction': 'sqli' if is_attack else 'safe',
       'ml_proba': round(ml_proba, 3) if ml_proba is not None else None,
       'rule_score': round(rule_score, 3),
       'flagged': bool(is_attack)
   }
   return result


# ===== SocketIO: auth & rooms =====
@socketio.on('connect')
def on_connect():
   print('Client connected:', request.remote_addr)
   emit('connected', {'message': 'connected to sqli-monitor'})


@socketio.on('auth')
def on_auth(data):
   """Expect data: { 'user_id': '...', 'token': '...' }.
   If token present, you can verify it here (JWT decoding) and extract user id/email.
   For now this trusts the provided user_id. In production verify tokens.
   """
   user_id = data.get('user_id') or data.get('email')
   if not user_id:
       emit('auth_failed', {'msg': 'no_user_id_provided'})
       return
   join_room(user_id)
   emit('auth_ok', {'msg': 'joined', 'room': user_id})
   print(f"Socket: joined room for user {user_id}")


@socketio.on('disconnect')
def on_disconnect():
   print('Client disconnected:', request.remote_addr)


# ===== Notification helpers =====
def notify_user(user_id: str, payload: dict):
   """Send targeted alert to a user's room."""
   try:
       socketio.emit('sqli_alert', payload, room=user_id)
       print(f"🔔 Notified user {user_id} about potential SQLi (flagged={payload.get('flagged')})")
   except Exception as e:
       print("⚠️ Failed to notify user via SocketIO:", e)


def broadcast_alert(payload: dict):
   """Broadcast alert to all connected clients. Use sparingly in production."""
   try:
       socketio.emit('sqli_alert', payload)
       print("🔔 Broadcasted alert to all connected clients")
   except Exception as e:
       print("⚠️ Failed to broadcast SocketIO alert:", e)


# ===== EMAIL PREDICTION =====
@app.route('/predict_email', methods=['POST'])
def predict_email():
   data = request.get_json(silent=True) or {}
   subject = data.get('subject', '')
   body = data.get('body', '')
   urls = data.get('urls', '')


   combined = f"{subject} {body} {urls}"
   cleaned = clean_text(combined)
   try:
       vectorized = vectorizer.transform([cleaned])
       prediction = email_model.predict(vectorized)[0]
       result = "Phishing Email ⚠️" if int(prediction) == 1 else "Legitimate Email ✅"
   except Exception as e:
       result = f"❌ Prediction error: {e}"
       print(f"⚠️ Prediction error for '{subject[:60]}': {e}")


   # Log result to terminal
   print(f"📩 Email analyzed: {subject[:120]} → {result}")


   # Store result for dashboard (prepend, keep latest 50)
   try:
       polled_results.insert(0, {"subject": subject, "result": result})
       # limit size
       if len(polled_results) > 50:
           del polled_results[50:]
   except Exception as e:
       print("⚠️ Could not append to polled_results:", e)


   return jsonify({'result': result})


# ===== DOMAIN PREDICTION =====
@app.route('/predict_domain', methods=['POST'])
def predict_domain():
   data = request.get_json(silent=True) or {}
   domain = data.get('domain', '').strip()
   if not domain:
       return jsonify({'result': '❌ No domain provided.'}), 400


   try:
       features = extract_features_from_url(domain)
       df = pd.DataFrame([features])
       pred = domain_model.predict(df)[0]
       result = "Phishing ❌" if int(pred) == 1 else "Legit ✅"
       return jsonify({'result': result})
   except Exception as e:
       print(f"⚠️ Domain prediction error for '{domain}': {e}")
       return jsonify({'result': f'❌ Error predicting domain: {e}'})


# ===== SQLi PREDICTION (ADDED) =====
# Uses ML model if available and a small heuristic to catch patterns like '; DROP' etc.
# Response: { text, prediction, ml_proba, rule_score, flagged }


@app.route('/predict_sqli', methods=['POST'])
def predict_sqli():
   data = request.get_json(silent=True) or {}
   text = data.get('text', '').strip()
   user_id = data.get('user_id') or data.get('user_email')  # optional: for targeted alerts
   if not text:
       return jsonify({"error": "No text provided"}), 400


   try:
       result = analyze_text_for_sqli(text)


       # logging (short preview)
       print(f"🔎 SQLi analyzed: preview='{text[:120]}' ml_proba={result['ml_proba']} rule_score={result['rule_score']} flagged={result['flagged']}")


       # If flagged, notify (targeted if user_id provided)
       alert_payload = {
           'query': text,
           'prediction': result['prediction'],
           'ml_proba': result['ml_proba'],
           'rule_score': result['rule_score'],
           'flagged': result['flagged']
       }
       if result['flagged']:
           if user_id:
               notify_user(user_id, alert_payload)
           else:
               # broadcast to all connected clients (use carefully)
               broadcast_alert(alert_payload)


       return jsonify(result)
   except Exception as e:
       print(f"⚠️ SQLi prediction error for '{text}': {e}")
       return jsonify({"error": f"Error predicting SQLi: {str(e)}"}), 500


# ===== DB wrapper (for apps that do not use SQLAlchemy) =====
# Use this helper wherever your application executes SQL queries so we can analyze & alert.
from typing import Optional


def db_execute(conn, query: str, user_id: Optional[str] = None, params: Optional[dict] = None):
   """Execute a query using a DB connection object and analyze it for SQLi.
   - conn: a DB connection object (PEP-249 cursor/connection or SQLAlchemy connection)
   - query: SQL string
   - user_id: optional identifier to notify the owner
   - params: optional parameters for execution


   Example (sqlite3):
       import sqlite3
       conn = sqlite3.connect('example.db')
       cur = conn.cursor()
       rows = db_execute(cur, 'SELECT ...', user_id='user123')
   """
   try:
       # Analyze first (non-blocking consideration: keep it fast)
       analysis = analyze_text_for_sqli(query)
       if analysis['flagged']:
           payload = {
               'query': query,
               'prediction': analysis['prediction'],
               'ml_proba': analysis['ml_proba'],
               'rule_score': analysis['rule_score'],
               'flagged': analysis['flagged']
           }
           if user_id:
               notify_user(user_id, payload)
           else:
               broadcast_alert(payload)


       # perform execution
       # If conn is a cursor-like object with execute, call that.
       if hasattr(conn, 'execute'):
           if params is not None:
               res = conn.execute(query, params)
           else:
               res = conn.execute(query)
           try:
               return res.fetchall()
           except Exception:
               return []
       else:
           raise ValueError('Provided conn object has no execute method')
   except Exception as e:
       print('⚠️ db_execute error:', e)
       raise


# ===== POLLED EMAILS ENDPOINT =====
@app.route('/get_polled_emails', methods=['GET'])
def get_polled_emails():
   """Return recent Gmail scan results for dashboard."""
   # return a copy to avoid accidental mutation by caller
   try:
       return jsonify(list(polled_results))
   except Exception as e:
       print("⚠️ Error returning polled_results:", e)
       return jsonify([])




       # ===== CHATBOT ENDPOINT =====
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    msg = data.get("message", "").lower()

    if "phish" in msg or "email" in msg:
        reply = (
            "You can check emails by pasting the subject and body in the "
            "Email Detection section. I use a trained Random Forest model "
            "to identify phishing patterns."
        )

    elif "domain" in msg or "website" in msg:
        reply = (
            "You can type or submit a domain to check if it is malicious. "
            "The system analyzes URL-based features to detect phishing domains."
        )

    elif "gmail" in msg:
        reply = (
            "I automatically scan your Gmail inbox and display detection results "
            "in the Gmail section of the dashboard."
        )

    elif "sql" in msg:
        reply = (
            "SQL Injection detection works in real-time. As you type queries, "
            "I analyze them and flag suspicious patterns."
        )

    elif "how" in msg and "work" in msg:
        reply = (
            "This system uses three machine learning models trained separately "
            "for emails, domains, and SQL injection detection."
        )

    else:
        reply = (
            "I'm your Security Assistant 🤖. "
            "You can ask me about phishing detection, domains, SQL injection, "
            "or how this system works."
        )

    return jsonify({"reply": reply})

@app.route("/get_threat_feed", methods=["GET"])
def get_threat_feed():
    global cached_threat_feed
    # Combine your internal feed + PhishTank feed
    internal_feed = [
        {"title": "Fake Microsoft login detected", "severity": "high", "timestamp": datetime.utcnow().isoformat()},
        {"title": "SQL UNION-based injections observed", "severity": "high", "timestamp": datetime.utcnow().isoformat()}
    ]
    combined_feed = internal_feed + cached_threat_feed[:10]  # limit to 10 PhishTank items
    return jsonify(combined_feed)
@app.route("/report_issue", methods=["POST"])
def report_issue():
    data = request.get_json(silent=True) or {}

    issue = {
        "id": len(reported_issues) + 1,
        "user": data.get("user", "anonymous"),
        "message": data.get("message", ""),
        "timestamp": datetime.utcnow().isoformat(),
        "status": "open"
    }

    if not issue["message"]:
        return jsonify({"error": "Empty issue"}), 400

    reported_issues.insert(0, issue)  # newest first
    print("🆘 New issue reported:", issue["message"])

    return jsonify({"success": True})
@app.route("/get_reported_issues", methods=["GET"])
def get_reported_issues():
    return jsonify(reported_issues)






# ===== Run Flask App (via SocketIO runner) =====
if __name__ == '__main__':
   print(f"🚀 Running app on port {PORT} with SocketIO")
   socketio.run(app, host='0.0.0.0', port=PORT, debug=True)









   

   



