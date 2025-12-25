import time
import re
import base64
import json
import os
import requests
from gmail_auth import get_gmail_service
from dotenv import load_dotenv

# Optional: load env variables
load_dotenv()

# ===== Configuration =====BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5001/predict_email")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:5001/predict_email")

POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))  # seconds
MARK_READ = os.getenv("MARK_READ", "true").lower() in ("1", "true", "yes")
SHOW_NOTIFICATIONS = os.getenv("SHOW_NOTIFICATIONS", "true").lower() in ("1", "true", "yes")

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except Exception:
    PLYER_AVAILABLE = False

SERVICE = get_gmail_service()

# ===== Helpers =====
def extract_links(text):
    if not text:
        return []
    return re.findall(r'(https?://\S+)', text)

def get_unread_messages():
    try:
        results = SERVICE.users().messages().list(userId='me', labelIds=['INBOX', 'UNREAD']).execute()
        return results.get('messages', [])
    except Exception as e:
        print("❌ Error fetching message list:", e)
        return []

def decode_part_data(data):
    if not data:
        return ""
    try:
        decoded = base64.urlsafe_b64decode(data.encode()).decode(errors="replace")
        return decoded
    except Exception:
        try:
            return base64.b64decode(data).decode(errors="replace")
        except Exception:
            return ""

def extract_body_from_payload(payload):
    body = ""
    if not payload:
        return ""
    if 'parts' in payload:
        for part in payload['parts']:
            mime = part.get('mimeType', '')
            if mime == 'text/plain' and part.get('body', {}).get('data'):
                return decode_part_data(part['body'].get('data'))
            if 'parts' in part:
                nested = extract_body_from_payload(part)
                if nested:
                    return nested
            if mime == 'text/html' and part.get('body', {}).get('data') and not body:
                body = decode_part_data(part['body'].get('data'))
    else:
        body = decode_part_data(payload.get('body', {}).get('data', ''))
    return body

def get_message_details(msg_id):
    try:
        msg = SERVICE.users().messages().get(userId='me', id=msg_id, format='full').execute()
    except Exception as e:
        print("❌ Error fetching message:", msg_id, e)
        return "", "", []

    headers = msg.get('payload', {}).get('headers', [])
    subject = next((h['value'] for h in headers if h.get('name') == 'Subject'), '(no subject)')
    body = extract_body_from_payload(msg.get('payload', {}))

    if '<' in body and '>' in body:
        body = re.sub(r'<[^>]+>', '', body)

    urls = extract_links(body)
    return subject, body, urls

def mark_as_read(msg_id):
    try:
        SERVICE.users().messages().modify(userId='me', id=msg_id, body={'removeLabelIds': ['UNREAD']}).execute()
    except Exception as e:
        print("⚠️ Could not mark message read:", e)

def notify(title, message):
    print(f"{title} — {message}")
    if SHOW_NOTIFICATIONS and PLYER_AVAILABLE:
        try:
            notification.notify(title=title, message=message, timeout=6)
        except Exception:
            pass

def send_to_backend(subject, body, urls):
    payload = {'subject': subject, 'body': body, 'urls': ','.join(urls)}
    try:
        resp = requests.post(BACKEND_URL, json=payload, timeout=15)
        if resp.status_code == 200:
            try:
                return resp.json()
            except Exception:
                return {'result': str(resp.text)}
        else:
            return {'error': f'backend returned {resp.status_code}'}
    except Exception as e:
        return {'error': f'connection error: {e}'}

# ===== Shared Data (for Flask) =====
polled_results = []  # shared global list

# ===== Run one polling cycle =====
def run_poller_once():
    messages = get_unread_messages()
    new_results = []
    for msg in messages:
        msg_id = msg.get('id')
        subject, body, urls = get_message_details(msg_id)
        print("Processing:", subject)
        result = send_to_backend(subject, body, urls)
        res_text = result.get('result') if isinstance(result, dict) else str(result)

        entry = {
            'subject': subject,
            'result': res_text
        }
        new_results.append(entry)

        if MARK_READ:
            mark_as_read(msg_id)

    if new_results:
        polled_results[:0] = new_results  # prepend new ones
        del polled_results[50:]  # limit list size

# ===== Start background polling thread =====
def start_background_polling():
    import threading, time

    def loop():
        while True:
            try:
                run_poller_once()
            except Exception as e:
                print("⚠️ Polling error:", e)
            time.sleep(POLL_INTERVAL)

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()
    print("🚀 Background Gmail polling started.")

# ===== Optional manual run =====
def main():
    print("🚀 Gmail poller running directly.")
    while True:
        run_poller_once()
        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    main()
