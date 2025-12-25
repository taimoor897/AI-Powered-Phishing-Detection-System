import joblib
from url_features import extract_url_features
import pandas as pd

model_data = joblib.load("url_model.pkl")
clf = model_data["model"]
features = model_data["feature_columns"]

# Test example
url = "https://www.google.com"
df = pd.DataFrame([extract_url_features(url)])[features]
pred = clf.predict(df)[0]
print("Prediction:", pred)
