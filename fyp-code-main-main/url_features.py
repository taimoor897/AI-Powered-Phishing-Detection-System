# url_features.py
import re
import tldextract
from urllib.parse import urlparse

def extract_features_from_url(url):
    features = {}
    parsed = urlparse(url)
    ext = tldextract.extract(url)

    domain = ext.domain
    subdomain = ext.subdomain
    suffix = ext.suffix
    path = parsed.path

    # Basic counts
    features['length_url'] = len(url)
    features['length_hostname'] = len(parsed.hostname) if parsed.hostname else 0
    features['nb_dots'] = url.count('.')
    features['nb_hyphens'] = url.count('-')
    features['nb_at'] = url.count('@')
    features['nb_qm'] = url.count('?')
    features['nb_eq'] = url.count('=')
    features['nb_and'] = url.count('&')
    features['nb_or'] = url.count('|')
    features['nb_slash'] = url.count('/')
    features['nb_underscore'] = url.count('_')
    features['nb_percent'] = url.count('%')
    features['nb_star'] = url.count('*')
    features['nb_colon'] = url.count(':')
    features['nb_comma'] = url.count(',')
    features['nb_semicolumn'] = url.count(';')
    features['nb_dollar'] = url.count('$')
    features['nb_space'] = url.count(' ')

    # Keyword checks
    keywords = ['login', 'secure', 'account', 'bank', 'paypal', 'update', 'free', 'bonus']
    features['phish_hints'] = sum(1 for word in keywords if word in url.lower())

    # Suspicious TLD
    sus_tlds = ['tk', 'ml', 'ga', 'cf', 'gq']
    features['suspecious_tld'] = 1 if suffix in sus_tlds else 0

    # HTTPS present
    features['https_token'] = 1 if 'https' in url.lower() else 0

    # Digits ratio
    digits = sum(c.isdigit() for c in url)
    features['ratio_digits_url'] = digits / len(url) if len(url) > 0 else 0

    # IP in domain
    features['ip'] = 1 if re.match(r'^\d{1,3}(\.\d{1,3}){3}$', parsed.hostname or '') else 0

    # Prefix-suffix check
    features['prefix_suffix'] = 1 if '-' in ext.domain else 0

    # Number of subdomains
    features['nb_subdomains'] = len(subdomain.split('.')) if subdomain else 0

    # Is URL shortened
    shorteners = ['bit.ly', 'tinyurl', 'goo.gl', 'shorte.st', 't.co', 'ow.ly']
    features['shortening_service'] = 1 if any(s in url for s in shorteners) else 0

    # Domain length
    features['domain_length'] = len(domain)

    # Ratio of special chars
    specials = sum(1 for c in url if not c.isalnum())
    features['ratio_special_chars'] = specials / len(url) if len(url) > 0 else 0

    return features
