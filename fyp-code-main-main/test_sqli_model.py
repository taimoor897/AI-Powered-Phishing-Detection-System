import joblib

# Load trained model and vectorizer
model = joblib.load("models/sqli_rf_model.pkl")
vectorizer = joblib.load("models/sqli_tfidf_vectorizer.pkl")

# Example test inputs (annotated)
# ====== Phishing / SQLi-like examples (should be flagged) ======
test_queries = [
    # benign / normal
    "Hello, I'd like to register an account.",
    "SELECT name FROM products WHERE category = 'books';",
    "user=alice&action=view",
    "id=42&sort=asc",
    "search=python+programming&page=2",
    "order=latest&limit=10",
    "name=O'Reilly Publishing",
    "comment=I loved the article, thanks!",
    "address=221B Baker Street, London",
    "note=Please call me at 0300-1234567",

    # simple SQLi-like / tautology patterns
    "1' OR '1'='1' --",
    "' OR '1'='1'; --",
    "0 OR 1=1",
    "admin' --",

    # UNION / data-exfil patterns (illustrative)
    "' UNION SELECT username, password FROM users --",
    "id=1 UNION SELECT credit_card FROM payments",
    "name=' UNION SELECT NULL, NULL, @@version --",

    # semicolon / stacked queries
    "1; DROP TABLE users;",
    "id=1; DELETE FROM sessions WHERE 1=1;",
    "'; INSERT INTO admins (user) VALUES ('attacker'); --",

    # DROP/ALTER keywords present
    "DROP TABLE customers;",
    "ALTER TABLE users ADD COLUMN hacked INT;",

    # time-based / resource-intensive patterns
    "1 OR SLEEP(5)",
    "benchmark(1000000,md5(1))",

    # encoded / obfuscated variants
    "id=1%20OR%201%3D1",
    "user=alice%27%20OR%20%271%27%3D%271%27",

    # short suspicious fragments
    "';--",
    "' OR 'x'='x",

    # mixed/longer suspicious example
    "name=alice' UNION SELECT password FROM login WHERE 'a'='a' --",

    # legitimate edge-cases (should not flag)
    "This is a long user comment that mentions the word select but is not an attack: please select a date for the meeting.",
    "Order #12345: please ship to 10 Downing St, London",
    "product=Book%20-%20Python%20Cookbook",
    "amount=100&currency=USD",
    "ref=affiliate_12345",
    "notes=Client prefers morning meetings",
]

# Transform text to vector
X_test = vectorizer.transform(test_queries)

# Predict probabilities and labels
probabilities = model.predict_proba(X_test)[:, 1]
predictions = model.predict(X_test)

for query, pred, prob in zip(test_queries, predictions, probabilities):
    label = "🚨 SQLi Detected" if pred == 1 else "✅ Safe"
    print(f"\nQuery: {query}\nPrediction: {label}\nProbability: {prob:.4f}")
