import joblib
from domain_features import extract_domain_features

# Load model
model = joblib.load("phishing_domain_model.pkl")

# Input domain
domain = input("Enter a domain to test (e.g. example.com): ").strip()

# Extract features
X = extract_domain_features(domain)

# Predict
prediction = model.predict(X)[0]

# Display result
if prediction == 1:
    print(f"🚨 {domain} is likely PHISHING!")
else:
    print(f"✅ {domain} seems LEGITIMATE.")
