import joblib

model = joblib.load("rf_domain_phishing_model.pkl")
print(model.feature_names_in_)
