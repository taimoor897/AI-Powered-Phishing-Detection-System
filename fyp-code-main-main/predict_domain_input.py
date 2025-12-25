# predict_domain_input.py
import joblib
import pandas as pd
from url_features import extract_features_from_url

model = joblib.load("models/domain_rf_model.pkl")

def predict_domain(domain):
    features = extract_features_from_url(domain)
    df = pd.DataFrame([features])
    pred = model.predict(df)[0]
    result = "Phishing ❌" if pred == 1 else "Legit ✅"
    print(f"\nResult for '{domain}': {result}")

if __name__ == "__main__":
    domain = input("Enter a domain to check (e.g., paypal-login.com): ")
    predict_domain(domain)
