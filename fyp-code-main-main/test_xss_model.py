import joblib
import pandas as pd

# Load your trained model (update filename if different)
model_path = "xss_detector.joblib"   # or "xss_model.pkl"
model = joblib.load(model_path)

print(f"✅ Loaded model from: {model_path}")

# Example test inputs
samples = [
    {"input_text": "<script>alert('XSS')</script>"},
    {"input_text": "<img src=x onerror=alert('XSS')>"},
    {"input_text": "Hello, welcome to my website!"},
    {"input_text": "Click here to win a prize!"},
    {"input_text": "document.cookie='steal'"},
]

# Convert to DataFrame (same structure as training)
X_test = pd.DataFrame(samples)

# Predict probabilities and labels
try:
    y_proba = model.predict_proba(X_test)[:, 1]
except Exception:
    y_proba = model.predict(X_test)
y_pred = (y_proba >= 0.5).astype(int)

# Show results
for i, text in enumerate(X_test["input_text"]):
    print("------------------------------------------------")
    print("Input:", text)
    print("Predicted label:", "Malicious" if y_pred[i] else "Benign")
    print("Confidence:", round(float(y_proba[i]), 4))

print("------------------------------------------------")
print("✅ Testing complete.")
