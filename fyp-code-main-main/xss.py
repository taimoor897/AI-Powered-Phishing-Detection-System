#!/usr/bin/env python3
"""
train_xss_from_uploaded.py

Usage:
    python train_xss_from_uploaded.py --data /path/to/XSS_dataset.csv[.zip] --out xss_detector.joblib \
        --preds test_predictions.csv --cv 5 --seed 42 --test-size 0.2 --threshold 0.5

Expects CSV with either:
    - columns 'Sentence' and 'Label'  (common in uploaded dataset), or
    - columns 'input_text' and 'label'

Label must be binary (0/1) or convertible to 0/1.
"""
import argparse
import zipfile
import os
import io
import re
import html
import urllib.parse
import math
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_predict
from sklearn.metrics import classification_report, roc_auc_score, average_precision_score, accuracy_score
import joblib
from collections import Counter

# ---------------- helpers ----------------
def maybe_extract_csv(path):
    """
    If path is a zip, extract the first CSV and return its path.
    If path is CSV, return it.
    """
    if path.lower().endswith('.zip'):
        import zipfile
        with zipfile.ZipFile(path, 'r') as z:
            # find first csv
            csv_names = [n for n in z.namelist() if n.lower().endswith('.csv')]
            if not csv_names:
                raise ValueError("No CSV found inside the provided zip.")
            # extract the first CSV into the same directory as the zip
            out_dir = os.path.dirname(path) or '.'
            z.extract(csv_names[0], out_dir)
            extracted_path = os.path.join(out_dir, os.path.basename(csv_names[0]))
            return extracted_path
    else:
        return path

def decode_input(s):
    if not isinstance(s, str):
        return ""
    try:
        s1 = urllib.parse.unquote_plus(s)
    except Exception:
        s1 = s
    try:
        s2 = html.unescape(s1)
    except Exception:
        s2 = s1
    return s2

# ---------------- Transformers ----------------
class TextExtractor(BaseEstimator, TransformerMixin):
    def __init__(self, field='input_text'):
        self.field = field
    def fit(self, X, y=None): return self
    def transform(self, X):
        texts = X[self.field].astype(str).apply(decode_input).str.lower()
        return texts.values

class HandcraftedFeatures(BaseEstimator, TransformerMixin):
    def __init__(self, field='input_text'):
        self.field = field
        self.patterns = {
            'has_script': re.compile(r'<\s*script', re.I),
            'has_close_script': re.compile(r'</\s*script', re.I),
            'has_on_event': re.compile(r'on\w+\s*=', re.I),
            'has_javascript_colon': re.compile(r'javascript\s*:', re.I),
            'has_eval': re.compile(r'\beval\s*\(', re.I),
            'has_alert': re.compile(r'\balert\s*\(', re.I),
            'has_doc_cookie': re.compile(r'document\.cookie', re.I),
            'has_window_location': re.compile(r'window\.location', re.I),
            'has_iframe': re.compile(r'<\s*iframe', re.I),
            'has_img': re.compile(r'<\s*img', re.I),
            'has_src': re.compile(r'\ssrc\s*=', re.I),
            'has_html_entity': re.compile(r'&#x|&#\d+', re.I),
            'has_pct_encoding': re.compile(r'%[0-9a-fA-F]{2}'),
            'has_hex_escape': re.compile(r'\\x[0-9A-Fa-f]{2}'),
        }
    def fit(self, X, y=None): return self
    def _entropy(self, s):
        if not s: return 0.0
        counts = {}
        for ch in s:
            counts[ch] = counts.get(ch,0) + 1
        L = len(s)
        ent = 0.0
        for c in counts.values():
            p = c / L
            ent -= p * math.log2(p)
        return ent
    def transform(self, X):
        texts = X[self.field].astype(str).apply(decode_input)
        rows = []
        for t in texts:
            t_low = t.lower()
            row = [int(bool(pat.search(t_low))) for pat in self.patterns.values()]
            row.append(len(t))               # length
            row.append(len(t.split()))      # token count
            non_alnum = sum(1 for ch in t if not ch.isalnum())
            row.append(non_alnum / (len(t) + 1))  # non-alnum ratio
            row.append(self._entropy(t))    # entropy
            max_seq = max((len(seq) for seq in re.findall(r'\S+', t)), default=0)
            row.append(max_seq)
            rows.append(row)
        return np.array(rows)

# ---------------- pipeline builder ----------------
def build_pipeline(char_ngram_range=(3,6), char_max_features=20000, word_max_features=10000):
    char_vect = Pipeline([
        ('extract', TextExtractor('input_text')),
        ('tfidf', TfidfVectorizer(analyzer='char', ngram_range=char_ngram_range, max_features=char_max_features))
    ])
    word_vect = Pipeline([
        ('extract', TextExtractor('input_text')),
        ('tfidf', TfidfVectorizer(analyzer='word', ngram_range=(1,2), max_df=0.95, min_df=2, max_features=word_max_features))
    ])
    hc = Pipeline([
        ('hc', HandcraftedFeatures('input_text')),
        ('scale', StandardScaler())
    ])
    features = FeatureUnion([('char', char_vect), ('word', word_vect), ('hc', hc)], n_jobs=1)
    pipeline = Pipeline([('features', features),
                         ('rf', RandomForestClassifier(n_estimators=300, n_jobs=-1, class_weight='balanced', random_state=42))])
    return pipeline

# ---------------- main ----------------
def main(args):
    data_path = maybe_extract_csv(args.data)
    print("Using data file:", data_path)
    df = pd.read_csv(data_path)
    print("Columns found:", df.columns.tolist())

    # Accept 'Sentence'/'Label' or 'input_text'/'label'
    if 'Sentence' in df.columns and 'Label' in df.columns:
        df = df.rename(columns={'Sentence': 'input_text', 'Label': 'label'})
    elif 'input_text' in df.columns and 'label' in df.columns:
        pass
    else:
        raise ValueError("CSV must contain either ('Sentence','Label') or ('input_text','label') columns.")

    # Clean and map labels
    df['input_text'] = df['input_text'].fillna('').astype(str)
    # If labels already numeric 0/1, leave; else try mapping common names.
    if not np.issubdtype(df['label'].dtype, np.number):
        mapping = {}
        unique = df['label'].unique().tolist()
        for v in unique:
            s = str(v).strip().lower()
            if s in ['1','malicious','xss','attack','true','yes','positive','1.0']:
                mapping[v] = 1
            elif s in ['0','benign','normal','good','negative','no','false','0.0']:
                mapping[v] = 0
        if mapping:
            df['label'] = df['label'].map(mapping)
        else:
            try:
                df['label'] = df['label'].astype(int)
            except Exception:
                raise ValueError("Couldn't map label column to binary 0/1. Values: " + str(df['label'].unique()))
    else:
        df['label'] = df['label'].astype(int)

    # Basic stats
    n = len(df)
    pos = int(df['label'].sum())
    neg = n - pos
    print(f"Dataset size: {n}  Positives: {pos}  Negatives: {neg}")

    # Duplicate check
    dup_counts = df['input_text'].duplicated().sum()
    print("Duplicate input_text rows:", dup_counts)
    # if many duplicates, show top duplicates
    if dup_counts > 0:
        top_dups = df['input_text'].value_counts().head(5)
        print("Top duplicated strings (count):")
        print(top_dups)

    # Build pipeline
    pipeline = build_pipeline(char_ngram_range=(3,6),
                              char_max_features=args.char_max_features,
                              word_max_features=args.word_max_features)

    # train/test split
    X = df[['input_text']]
    y = df['label'].values
    X_train, X_test, y_train, y_test = train_test_split(X, y, stratify=y, test_size=args.test_size, random_state=args.seed)
    print("Train size:", len(X_train), "Test size:", len(X_test))

    # Optionally check for exact duplicates between train/test (leakage)
    train_set = set(X_train['input_text'].tolist())
    test_set = set(X_test['input_text'].tolist())
    leak = len(train_set.intersection(test_set))
    print("Identical strings in both train and test (possible leakage):", leak)
    if leak > 0:
        print("Consider removing duplicates or using grouped splitting to avoid leakage.")

    # Fit
    print("Fitting model...")
    pipeline.fit(X_train, y_train)

    # Predict and evaluate
    print("Evaluating on train and test sets...")
    try:
        y_train_proba = pipeline.predict_proba(X_train)[:,1]
        y_test_proba = pipeline.predict_proba(X_test)[:,1]
    except Exception:
        # fallback to predict
        y_train_proba = pipeline.predict(X_train)
        y_test_proba = pipeline.predict(X_test)

    y_train_pred = (y_train_proba >= args.threshold).astype(int)
    y_test_pred = (y_test_proba >= args.threshold).astype(int)

    print("Train accuracy:", accuracy_score(y_train, y_train_pred))
    print("Test accuracy :", accuracy_score(y_test, y_test_pred))
    print("\nTest classification report:\n", classification_report(y_test, y_test_pred, digits=4))
    try:
        print("Test ROC AUC:", roc_auc_score(y_test, y_test_proba))
    except Exception:
        print("ROC AUC: could not compute (maybe constant predictions).")
    try:
        print("Test PR AUC (avg precision):", average_precision_score(y_test, y_test_proba))
    except Exception:
        print("PR AUC: could not compute.")

    # Optional: k-fold cross-validated probabilities on whole dataset (slow)
    if args.cv and args.cv > 1:
        print(f"Running {args.cv}-fold stratified cross-validation (probabilities)...")
        skf = StratifiedKFold(n_splits=args.cv, shuffle=True, random_state=args.seed)
        try:
            cv_probas = cross_val_predict(pipeline, X, y, cv=skf, method='predict_proba', n_jobs=1)[:,1]
            print(f"CV PR AUC: {average_precision_score(y, cv_probas):.6f}")
        except Exception as e:
            print("Cross-val predict_proba failed:", e)

    # Save pipeline
    print("Saving pipeline to:", args.out)
    joblib.dump(pipeline, args.out)

    # Save test predictions CSV if requested
    if args.preds:
        test_df = X_test.copy()
        test_df['label'] = y_test
        test_df['proba'] = y_test_proba
        test_df['pred'] = y_test_pred
        test_df.to_csv(args.preds, index=False)
        print("Saved test predictions to:", args.preds)

    print("Done.")

# ---------------- CLI ----------------
if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Train XSS detector pipeline from CSV/ZIP")
    p.add_argument('--data', required=True, help='Path to CSV or ZIP with CSV')
    p.add_argument('--out', required=True, help='Path to save trained pipeline (joblib)')
    p.add_argument('--preds', default=None, help='Optional path to save test predictions CSV')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--test-size', type=float, default=0.2)
    p.add_argument('--threshold', type=float, default=0.5, help='Probability threshold for positive class')
    p.add_argument('--cv', type=int, default=0, help='If >1, run cross-validated predict_proba with this many folds')
    p.add_argument('--char-max-features', type=int, default=20000)
    p.add_argument('--word-max-features', type=int, default=10000)
    args = p.parse_args()
    main(args)
