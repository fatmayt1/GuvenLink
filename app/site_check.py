import re
from urllib.parse import urlparse

import db

SECOND_LEVEL = {"com", "net", "org", "gov", "edu", "co", "ac", "gen", "biz",
                "info", "k12", "bel", "av", "web", "tv", "pol", "tsk", "name"}

SUSPICIOUS_WORDS = {"login", "giris", "signin", "secure", "guvenli", "guvenlik",
                    "verify", "dogrulama", "update", "guncelle", "account", "hesap",
                    "destek", "support", "odeme", "payment", "kampanya", "indirim",
                    "hediye", "bonus", "iade", "online"}

SIMILARITY_LIMIT = 0.55
IP_PATTERN = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def get_host(url):
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def domain_name(host):
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in SECOND_LEVEL and len(parts[-1]) == 2:
        return parts[-3]
    if len(parts) >= 2:
        return parts[-2]
    return parts[0]


def check_site(url):
    host = get_host(url)
    result = {"domain": host, "known": None, "lookalike": None}
    if not host or "." not in host or IP_PATTERN.match(host):
        return result

    parts = host.split(".")
    candidates = [".".join(parts[i:]) for i in range(len(parts) - 1)]
    known = db.find_popular_domain(candidates)
    if known:
        result["known"] = known
        return result

    name = domain_name(host)
    words = [w for w in name.split("-") if w]

    if any(w in SUSPICIOUS_WORDS for w in words):
        brands = [w for w in words if w not in SUSPICIOUS_WORDS and len(w) >= 5]
        brand = db.find_brand(brands) if brands else None
        if brand:
            result["lookalike"] = {**brand, "reason": "brand"}
            return result

    similar = db.find_similar_domain(name.replace("-", ""), SIMILARITY_LIMIT)
    if similar:
        result["lookalike"] = {**similar, "reason": "similar"}
    return result
