# predict_any_domain.py
import joblib
import pandas as pd
from domain_feature_extractor import extract_features

MODEL_FILE = "phishing_domain_model.pkl"

def predict_domain(domain, model, ranking_lookup=None):
    features = extract_features(domain, ranking_lookup=ranking_lookup)
    X = pd.DataFrame([features])
    # ensure columns are in the same order as training
    expected_cols = ['ranking','mld_res','mld.ps_res','card_rem','ratio_Rrem','ratio_Arem',
                     'jaccard_RR','jaccard_RA','jaccard_AR','jaccard_AA',
                     'jaccard_ARrd','jaccard_ARrem']
    X = X[expected_cols]
    # numeric coercion (safety)
    X = X.apply(pd.to_numeric, errors='coerce').fillna(0)
    pred = int(model.predict(X)[0])
    proba = float(model.predict_proba(X)[0,1]) if hasattr(model, "predict_proba") else None
    return pred, proba, features

def main():
    # load model
    try:
        model = joblib.load(MODEL_FILE)
    except Exception as e:
        print("ERROR: Could not load model:", e)
        return

    while True:
        domain = input("Enter domain or URL (or 'quit'): ").strip()
        if domain.lower() in ('quit','exit'):
            break
        if not domain:
            continue

        pred, proba, feats = predict_domain(domain, model)
        print("\nExtracted features (approx):")
        for k,v in feats.items():
            print(f"  {k}: {v}")
        label = "Phishing ⚠️" if pred == 1 else "Legit ✅"
        print(f"\nPrediction: {label}")
        if proba is not None:
            print(f"Probability (phishing): {proba:.4f}")
        print("\nNOTE: These features are approximations. For highest accuracy, re-generate your training dataset using the same extractor, then retrain the model.")

if __name__ == "__main__":
    main()
