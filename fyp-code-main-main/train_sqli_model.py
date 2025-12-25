#!/usr/bin/env python3
"""
train_sqli_model.py

Usage:
    python3 train_sqli_model.py --input /path/to/Modified_SQL_Dataset.csv --out models/ --cv 5

Requirements:
    pip install pandas scikit-learn joblib numpy
"""

import argparse
from pathlib import Path
import pandas as pd
import numpy as np
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, precision_recall_curve, auc

def map_label(v):
    """Map label values to 0/1. Adjust mapping rules if your labels differ."""
    if pd.isna(v):
        return np.nan
    s = str(v).strip().lower()
    if s in ('1','true','sqli','attack','malicious','y','yes','positive'):
        return 1
    if s in ('0','false','safe','benign','normal','n','no','negative'):
        return 0
    try:
        iv = int(float(s))
        return 1 if iv == 1 else 0
    except:
        # fallback: treat as safe (0) — change if needed
        return 0

def load_and_prepare(path, text_col=None, label_col=None, sample_limit=None):
    df = pd.read_csv(path)
    # infer columns if not provided
    if text_col is None:
        # prefer common names
        for cand in ('text','payload','input','query','content','request','Q...'):
            if cand in df.columns:
                text_col = cand
                break
        if text_col is None:
            # fallback to first object dtype column
            obj_cols = [c for c in df.columns if df[c].dtype == 'object']
            text_col = obj_cols[0] if obj_cols else df.columns[0]
    if label_col is None:
        for cand in ('label','labels','target','class','y','Label'):
            if cand in df.columns:
                label_col = cand
                break
        if label_col is None:
            label_col = df.columns[-1]

    print(f"Using text column: '{text_col}' and label column: '{label_col}'")
    # map labels
    df['__label__'] = df[label_col].apply(map_label)
    # drop missing
    df = df.dropna(subset=[text_col, '__label__'])
    if sample_limit:
        df = df.sample(sample_limit, random_state=42)

    # duplicate check
    n_before = len(df)
    n_dups = df.duplicated(subset=[text_col, '__label__']).sum()
    print(f"Rows: {n_before}, Exact duplicates (text+label): {n_dups}")
    # drop exact duplicates
    df = df.drop_duplicates(subset=[text_col, '__label__']).reset_index(drop=True)
    n_after = len(df)
    print(f"Rows after dropping exact duplicates: {n_after} (dropped {n_before-n_after})")

    # text lengths
    df['__len__'] = df[text_col].astype(str).apply(len)
    print("Text length stats (chars):", df['__len__'].describe().to_dict())

    X = df[text_col].astype(str).tolist()
    y = df['__label__'].values
    return X, y, df, text_col, label_col

def train_and_evaluate(X_train, X_test, y_train, y_test, vectorizer_cfg, rf_cfg, out_dir):
    # vectorizer
    vect = TfidfVectorizer(**vectorizer_cfg)
    Xtr = vect.fit_transform(X_train)
    Xte = vect.transform(X_test)

    # classifier
    clf = RandomForestClassifier(**rf_cfg)
    clf.fit(Xtr, y_train)

    # predictions
    y_pred = clf.predict(Xte)
    y_proba = clf.predict_proba(Xte)[:,1] if hasattr(clf, "predict_proba") else None

    print("\n=== Classification report (test set) ===")
    print(classification_report(y_test, y_pred, digits=4))
    print("Confusion matrix:\n", confusion_matrix(y_test, y_pred))
    if y_proba is not None:
        try:
            roc = roc_auc_score(y_test, y_proba)
            print("ROC AUC:", round(roc, 6))
        except Exception as e:
            print("ROC AUC error:", e)

    # threshold sweep on precision/recall
    if y_proba is not None:
        precisions, recalls, thresholds = precision_recall_curve(y_test, y_proba)
        pr_auc = auc(recalls, precisions)
        print("Precision-Recall AUC:", round(pr_auc, 6))
        # print some thresholds summary
        print("\nThreshold sweep (probability -> precision / recall):")
        for th in [0.9, 0.8, 0.7, 0.6, 0.5, 0.4]:
            # find closest threshold index
            # thresholds array is shorter by 1 than precisions/recalls
            idx = np.argmin(np.abs(thresholds - th)) if len(thresholds) else None
            if idx is not None and len(thresholds):
                print(f"  th={th:.2f} -> precision={precisions[idx]:.3f}, recall={recalls[idx]:.3f}")
            else:
                # fallback compute using direct filtering
                pred_at_th = (y_proba >= th).astype(int)
                tp = ((pred_at_th==1) & (y_test==1)).sum()
                fp = ((pred_at_th==1) & (y_test==0)).sum()
                fn = ((pred_at_th==0) & (y_test==1)).sum()
                prec = tp / (tp+fp) if (tp+fp)>0 else 0.0
                rec = tp / (tp+fn) if (tp+fn)>0 else 0.0
                print(f"  th={th:.2f} -> precision={prec:.3f}, recall={rec:.3f}")

    # save artifacts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "sqli_rf_model.pkl"
    vec_path = out_dir / "sqli_tfidf_vectorizer.pkl"
    joblib.dump(clf, model_path)
    joblib.dump(vect, vec_path)
    print("\nSaved model to:", model_path)
    print("Saved vectorizer to:", vec_path)
    return clf, vect

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", "-i", required=True, help="Input CSV path")
    p.add_argument("--out", "-o", default="models", help="Output folder to save model & vectorizer")
    p.add_argument("--text_col", default=None, help="Name of text column (optional)")
    p.add_argument("--label_col", default=None, help="Name of label column (optional)")
    p.add_argument("--test_size", type=float, default=0.2, help="Test split size")
    p.add_argument("--cv", type=int, default=0, help="Run k-fold CV (set >1 to enable)")
    p.add_argument("--sample_limit", type=int, default=None, help="Limit number of samples (optional)")
    args = p.parse_args()

    X, y, df, text_col, label_col = load_and_prepare(args.input, args.text_col, args.label_col, args.sample_limit)

    # train/test split (stratify)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=args.test_size, random_state=42, stratify=y)
    print(f"Train size: {len(X_train)}, Test size: {len(X_test)}")

    # config: TF-IDF char ngrams and RF
    vectorizer_cfg = {
        "ngram_range": (1, 3),
        "analyzer": "char_wb",
        "max_features": 5000
    }
    rf_cfg = {
        "n_estimators": 200,
        "random_state": 42,
        "n_jobs": -1,
        "class_weight": "balanced"  # helps with class imbalance
    }

    # optional cross-validation
    if args.cv and args.cv > 1:
        print(f"\nRunning {args.cv}-fold cross-validation (balanced accuracy)...")
        vect_cv = TfidfVectorizer(**vectorizer_cfg)
        X_all = vect_cv.fit_transform(X)
        skf = StratifiedKFold(n_splits=args.cv, shuffle=True, random_state=42)
        clf_cv = RandomForestClassifier(**rf_cfg)
        scores = cross_val_score(clf_cv, X_all, y, cv=skf, scoring="roc_auc", n_jobs=-1)
        print("CV ROC AUC scores:", scores)
        print("CV ROC AUC mean:", scores.mean())

    # train & evaluate
    clf, vect = train_and_evaluate(X_train, X_test, y_train, y_test, vectorizer_cfg, rf_cfg, args.out)

    print("\nDone.")

if __name__ == "__main__":
    main()
