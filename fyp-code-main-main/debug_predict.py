import joblib
import pandas as pd
from domain_features import extract_domain_features

def main():
    # Load trained model
    model = joblib.load("phishing_domain_model.pkl")

    # Get user input
    domain = input("Enter domain to debug: ").strip()

    # Extract features for this domain
    feats = extract_domain_features(domain)

    # Make sure it's in DataFrame form
    X = pd.DataFrame([feats])

    # Show extracted features for debugging
    print("\n🔍 Extracted features:")
    print(X.to_string(index=False))

    # Make prediction
    prediction = model.predict(X)[0]

    # Display result
    if prediction == 1:
        print(f"\n🚨 {domain} is likely PHISHING!")
    else:
        print(f"\n✅ {domain} seems LEGITIMATE.")

if __name__ == "__main__":
    main()
