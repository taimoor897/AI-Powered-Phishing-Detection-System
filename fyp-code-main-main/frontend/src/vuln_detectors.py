# vuln_detectors.py
import re

_RE_SQL_KEYWORDS = re.compile(r'\b(select|union|insert|update|delete|drop|where|from|and|or|alter|benchmark|sleep)\b', re.I)
_RE_SQL_SPECIAL = re.compile(r"(--|;|/\*|\*/|')")

def heuristic_sqli_score(s: str) -> float:
    if not s:
        return 0.0
    score = 0.0
    if _RE_SQL_KEYWORDS.search(s):
        score += 0.55
    if _RE_SQL_SPECIAL.search(s):
        score += 0.35
    if len(s) > 100:
        score += 0.05
    return min(1.0, score)
