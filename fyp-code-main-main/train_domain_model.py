# train_domain_model.py
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from url_features import extract_features_from_url

# ✅ Load dataset
df = pd.read_csv("dataset_phishing.csv")  # Change to your dataset filename
print("✅ Dataset loaded successfully!")

# ✅ Use only numeric features that url_features.py generates
print("Extracting features for training (this may take a minute)...")
feature_rows = []
labels = []

for _, row in df.iterrows():
    url = row['url']
    label = 1 if str(row['status']).lower() == 'phishing' else 0
    try:
        feats = extract_features_from_url(url)
        feature_rows.append(feats)
        labels.append(label)
    except Exception:
        continue

X = pd.DataFrame(feature_rows)
y = pd.Series(labels)

print(f"Extracted {len(X)} feature rows")

# ✅ Split and train
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = RandomForestClassifier(n_estimators=200, random_state=42)
model.fit(X_train, y_train)

# ✅ Evaluate
y_pred = model.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"✅ Training complete! Accuracy: {acc * 100:.2f}%")

# ✅ Save model
import os
os.makedirs("models", exist_ok=True)
joblib.dump(model, "models/domain_rf_model.pkl")
print("✅ Model saved as models/domain_rf_model.pkl")
