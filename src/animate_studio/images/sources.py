"""
Real images: searches Wikimedia Commons, accepts only public domain or freely licensed files
(CC0, CC BY, CC BY-SA), downloads them and keeps the attribution. Without internet, or when no
suitable image is found, the caller falls back to a placeholder; the video is still produced.
"""
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

from animate_studio.settings import CACHE, ensure_dir

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "animate-studio/0.1 (educational video tool)"}
ACCEPT = ("public domain", "pd", "cc0", "cc by")
REJECT = ("nc", "nd", "fair use", "non-free")


def _strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def _fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def commons_search(query, min_side=700):
    q = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"{query} filetype:bitmap",
         "gsrnamespace": 6, "gsrlimit": 12, "prop": "imageinfo", "iiprop": "url|extmetadata|size",
         "iiurlwidth": 1600}
    data = json.loads(_fetch(API + "?" + urllib.parse.urlencode(q)))
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        license_name = _strip_html(meta.get("LicenseShortName", {}).get("value", ""))
        low = license_name.lower()
        if not any(k in low for k in ACCEPT) or any(r in low.replace("cc by", "") for r in REJECT):
            continue
        if min(ii.get("width", 0), ii.get("height", 0)) < min_side:
            continue
        return {"url": ii.get("thumburl") or ii.get("url"), "page": ii.get("descriptionurl"),
                "title": p.get("title", "").replace("File:", ""), "license": license_name,
                "author": _strip_html(meta.get("Artist", {}).get("value", ""))[:80]}
    return None


def find(query):
    """{path, license, author, page, title} or None. Results are cached."""
    target = ensure_dir(CACHE, "images")
    key = hashlib.sha1(query.encode()).hexdigest()[:12]
    meta_path = os.path.join(target, key + ".json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            return json.load(f)
    try:
        hit = commons_search(query)
        if not hit:
            return None
        path = os.path.join(target, key + ".jpg")
        with open(path, "wb") as f:
            f.write(_fetch(hit["url"], 60))
        hit["path"] = path
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(hit, f, ensure_ascii=False)
        return hit
    except Exception as e:
        print(f"  image search failed ({query}): {e.__class__.__name__}")
        return None
