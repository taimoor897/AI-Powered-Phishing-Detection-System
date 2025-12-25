import pandas as pd
import re
from urllib.parse import urlparse

SUSPICIOUS_KEYWORDS = [
    "login", "secure", "account", "update", "verify", "confirm",
    "bank", "ebay", "paypal", "signin", "security", "support"
]

def extract_domain_features(domain):
    parsed = urlparse(domain if domain.startswith("http") else "http://" + domain)
    host = parsed.netloc or parsed.path

    # Calculate some real numeric features
    features = {
        'ranking': len(host),
        'mld_res': host.count('.'),
        'mld.ps_res': 1 if '-' in host else 0,
        'card_rem': sum(c.isdigit() for c in host),
        'ratio_Rrem': host.count('.') / len(host),
        'ratio_Arem': host.count('-') / len(host),
        'jaccard_RR': 1 if re.search(r'\d', host) else 0,
        'jaccard_RA': 1 if any(k in host.lower() for k in SUSPICIOUS_KEYWORDS) else 0,
        'jaccard_AR': 1 if '@' in host else 0,
        'jaccard_AA': 1 if host.startswith("www") else 0,
        'jaccard_ARrd': len(host),
        'jaccard_ARrem': len(set(host)) / len(host)
    }

    return pd.DataFrame([features])
