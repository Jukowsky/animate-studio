"""
Candidate real images for a beat, from keyless, free sources, in this order:

1. the named entity: Wikipedia lead image (English, then Turkish) and Wikidata P18, both Commons files,
2. Wikimedia Commons search for each query,
3. Openverse search for each query (CC0, public domain mark, CC BY, CC BY-SA only).

Collection stops once enough licensed candidates are found. Every candidate passes the license filter in
licenses.py and a minimum size. API answers are cached under cache/images/ (empty answers expire after a
week, so a daily job does not repeat failing searches forever); downloads are cached by URL.
"""
import hashlib
import json
import logging
import os
import time
import urllib.parse
import urllib.request

from animate_studio import settings as S
from animate_studio.images import licenses

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKIPEDIA_API = "https://{lang}.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
# Wikimedia asks automated clients for a descriptive User-Agent. The default carries no personal data;
# the operator can add a contact address with images.user_agent in the config (set_user_agent).
USER_AGENT = "animate-studio/0.2 (automatic explainer video tool)"


def set_user_agent(value):
    global USER_AGENT
    if value:
        USER_AGENT = value
MIN_SIDE = 700
ENOUGH = 6
TTL_FOUND = 30 * 24 * 3600
TTL_EMPTY = 7 * 24 * 3600
METADATA = "LicenseShortName|License|NonFree|Artist|ImageDescription|ObjectName"

log = logging.getLogger(__name__)


# ---------------- HTTP, pacing and cache (get_json / get_bytes are patched in tests) ----------------
# Wikimedia API rate limits (2026): 10 requests/minute for clients without contact information in the
# User-Agent, 200/minute with it (https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits). Requests are
# sequential and paced to stay under the applicable limit; a 429 is retried after its Retry-After.
_last_request = {}


def _identified():
    return "@" in USER_AGENT or "http" in USER_AGENT


def _bucket(url):
    host = urllib.parse.urlparse(url).hostname or ""
    if host.endswith(("wikipedia.org", "wikidata.org")) or host == "commons.wikimedia.org":
        return "wikimedia-api", (0.35 if _identified() else 6.2)
    if host.endswith("wikimedia.org"):
        return "wikimedia-media", 1.0
    return host, 0.5


def _throttle(url):
    bucket, interval = _bucket(url)
    wait = _last_request.get(bucket, -1e9) + interval - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_request[bucket] = time.monotonic()


def _open(req, timeout, attempts=3):
    import urllib.error
    for attempt in range(attempts):
        _throttle(req.full_url)
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == attempts - 1:
                raise
            retry_after = e.headers.get("Retry-After", "")
            delay = min(60.0, float(retry_after)) if retry_after.isdigit() else 5.0 * 2 ** attempt
            log.info("HTTP %d from %s, waiting %.0f s", e.code, urllib.parse.urlparse(req.full_url).hostname, delay)
            time.sleep(delay)


def get_json(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with _open(req, 25) as r:
        return json.loads(r.read())


def get_bytes(url, limit=25_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with _open(req, 60) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("image too large")
    return data


def _cache_dir(*parts):
    return S.ensure_dir(S.CACHE, "images", *parts)


def _cached(kind, key, fetch):
    """fetch() -> list, cached per (kind, key); empty results expire sooner."""
    path = os.path.join(_cache_dir("meta"), hashlib.sha1(f"{kind}|{key}".encode()).hexdigest()[:20] + ".json")
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                saved = json.load(f)
            ttl = TTL_FOUND if saved["data"] else TTL_EMPTY
            if time.time() - saved["time"] < ttl:
                return saved["data"]
        except (OSError, ValueError, KeyError):
            pass
    try:
        data = fetch()
    except Exception as e:      # network down, API change: no candidates from this source, not a crash
        log.warning("image source %s failed for %r (%s)", kind, key, e.__class__.__name__)
        return []
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"time": time.time(), "data": data}, f, ensure_ascii=False)
    return data


def download(url):
    """Local path of a downloaded image (cached by URL)."""
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    ext = ext if ext in (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".gif") else ".img"
    path = os.path.join(_cache_dir("files"), hashlib.sha1(url.encode()).hexdigest()[:20] + ext)
    if not os.path.exists(path):
        data = get_bytes(url)
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    return path


# ---------------- Commons ----------------
def _strip(html):
    import re
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def _commons_candidate(page, via, rank):
    ii = (page.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata") or {}
    license_name = licenses.commons(meta)
    width, height = ii.get("width", 0), ii.get("height", 0)
    if not license_name or min(width, height) < MIN_SIDE or not ii.get("url"):
        return None
    big = ii.get("thumburl") or ii["url"]
    thumb = big.replace("/1600px-", "/400px-") if "/1600px-" in big else big
    return {"source": "commons", "via": via, "rank": rank, "title": page.get("title", "").replace("File:", ""),
            "url": big, "thumb": thumb, "page": ii.get("descriptionurl"), "license": license_name,
            "author": _strip((meta.get("Artist") or {}).get("value"))[:80],
            "description": _strip((meta.get("ImageDescription") or {}).get("value"))[:300],
            "width": width, "height": height, "provider": "Wikimedia Commons"}


def _imageinfo_params(**extra):
    return {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|extmetadata|size",
            "iiurlwidth": 1600, "iiextmetadatafilter": METADATA, **extra}


def commons_files(titles, via="entity"):
    """Candidates for given Commons file names."""
    titles = [t if t.startswith("File:") else "File:" + t for t in titles if t]
    if not titles:
        return []
    data = get_json(COMMONS_API, _imageinfo_params(titles="|".join(titles)))
    pages = (data.get("query") or {}).get("pages", {}).values()
    out = [_commons_candidate(p, via, i) for i, p in enumerate(pages)]
    return [c for c in out if c]


def commons_search(query):
    params = _imageinfo_params(generator="search", gsrsearch=f"{query} filetype:bitmap", gsrnamespace=6,
                               gsrlimit=12)
    data = get_json(COMMONS_API, params)
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    out = [_commons_candidate(p, "search", i) for i, p in enumerate(pages)]
    return [c for c in out if c]


# ---------------- entity: Wikipedia and Wikidata ----------------
def wikipedia_image(entity, lang):
    data = get_json(WIKIPEDIA_API.format(lang=lang), {"action": "query", "format": "json", "prop": "pageimages",
                                                      "piprop": "name", "pilicense": "free", "redirects": 1,
                                                      "titles": entity})
    return [p["pageimage"] for p in (data.get("query") or {}).get("pages", {}).values() if p.get("pageimage")]


def wikidata_image(entity, site="enwiki"):
    data = get_json(WIKIDATA_API, {"action": "wbgetentities", "format": "json", "sites": site, "titles": entity,
                                   "props": "claims", "normalize": 1})
    files = []
    for item in (data.get("entities") or {}).values():
        for claim in (item.get("claims") or {}).get("P18", [])[:2]:
            value = ((claim.get("mainsnak") or {}).get("datavalue") or {}).get("value")
            if isinstance(value, str):
                files.append(value)
    return files


def entity_candidates(entity):
    names = []
    for finder in (lambda: wikipedia_image(entity, "en"), lambda: wikidata_image(entity, "enwiki"),
                   lambda: wikipedia_image(entity, "tr")):
        for name in finder():
            name = name.replace("_", " ")
            if name not in names:
                names.append(name)
        if names:          # one lead image is enough; saves requests under the rate limit
            break
    return commons_files(names, "entity")


# ---------------- Openverse ----------------
def openverse_search(query):
    data = get_json(OPENVERSE_API, {"q": query, "license": "cc0,pdm,by,by-sa", "page_size": 12, "mature": "false"})
    out = []
    for i, r in enumerate(data.get("results") or []):
        license_name = licenses.openverse(r.get("license"), r.get("license_version"))
        width, height = r.get("width") or 0, r.get("height") or 0
        if not license_name or min(width, height) < MIN_SIDE or not r.get("url") or r.get("mature"):
            continue
        provider = (r.get("source") or r.get("provider") or "Openverse").replace("_", " ").title()
        out.append({"source": "openverse", "via": "search", "rank": i, "title": (r.get("title") or "")[:120],
                    "url": r["url"], "thumb": r.get("thumbnail") or r["url"], "page": r.get("foreign_landing_url"),
                    "license": license_name, "author": (r.get("creator") or "")[:80], "description": "",
                    "width": width, "height": height, "provider": f"{provider} via Openverse"})
    return out


# ---------------- the chain ----------------
def candidates(queries, entity=None, enough=ENOUGH):
    """Licensed candidates for a beat, most promising sources first, without duplicates."""
    found, seen = [], set()

    def add(items):
        for c in items:
            if c["url"] not in seen:
                seen.add(c["url"])
                found.append(c)

    if entity:
        add(_cached("entity", entity, lambda: entity_candidates(entity)))
    for q in queries:
        if len(found) >= enough:
            break
        add(_cached("commons", q, lambda q=q: commons_search(q)))
    for q in queries:
        if len(found) >= enough:
            break
        add(_cached("openverse", q, lambda q=q: openverse_search(q)))
    return found
