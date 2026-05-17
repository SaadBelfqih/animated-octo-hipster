"""Free Apple data sources. No API keys required."""
from __future__ import annotations

import time
import json
import logging
from typing import Iterable
from urllib.parse import quote_plus

import requests

log = logging.getLogger(__name__)

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15"
TIMEOUT = 15


def _get(url: str, headers: dict | None = None) -> requests.Response | None:
    h = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        h.update(headers)
    for attempt in range(3):
        try:
            r = requests.get(url, headers=h, timeout=TIMEOUT)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 503):
                time.sleep(2 ** attempt)
                continue
            log.debug("GET %s -> %s", url, r.status_code)
            return None
        except requests.RequestException as e:
            log.debug("GET %s failed: %s", url, e)
            time.sleep(2 ** attempt)
    return None


# ---------- App Store autocomplete ----------
# Undocumented but stable hints endpoint used by the App Store search bar.
# Returns the real, ranked suggestions Apple shows users.

HINTS_URL = (
    "https://search.itunes.apple.com/WebObjects/MZSearchHints.woa/wa/hints"
    "?clientApplication=Software&term={term}"
)


def app_store_suggest(term: str, country: str) -> list[str]:
    """Apple App Store autocomplete suggestions for a term in a country."""
    url = HINTS_URL.format(term=quote_plus(term))
    headers = {
        "X-Apple-Store-Front": _storefront_header(country),
        "Accept": "application/json",
    }
    r = _get(url, headers=headers)
    if not r:
        return []
    try:
        data = r.json()
    except json.JSONDecodeError:
        return []
    hints = data.get("hints") or []
    return [h.get("term", "").strip() for h in hints if h.get("term")]


# Storefront IDs are how Apple identifies country stores. These are the IDs
# Apple uses internally; only the digits before the comma matter.
STOREFRONT_IDS = {
    "us": "143441-1,29", "gb": "143444-2,29", "de": "143443-4,29",
    "fr": "143442-3,29", "at": "143445-5,29", "ch": "143459-19,29",
    "be": "143446-6,29", "ca": "143455-15,29", "nl": "143452-12,29",
    "it": "143450-10,29", "es": "143454-14,29",
}


def _storefront_header(country: str) -> str:
    return STOREFRONT_IDS.get(country.lower(), STOREFRONT_IDS["us"])


# ---------- iTunes Search API ----------
# Official, free, no key. Returns app metadata.

ITUNES_SEARCH = (
    "https://itunes.apple.com/search"
    "?term={term}&country={country}&entity=software&limit={limit}"
)
ITUNES_LOOKUP = "https://itunes.apple.com/lookup?id={app_id}&country={country}"


def itunes_search(term: str, country: str, limit: int = 25) -> list[dict]:
    """Search for apps. Returns list of app dicts."""
    url = ITUNES_SEARCH.format(term=quote_plus(term), country=country, limit=limit)
    r = _get(url)
    if not r:
        return []
    try:
        return r.json().get("results", [])
    except json.JSONDecodeError:
        return []


# ---------- App Store reviews RSS ----------
# Free RSS feed of customer reviews per country per app.

REVIEWS_URL = (
    "https://itunes.apple.com/{country}/rss/customerreviews"
    "/page=1/id={app_id}/sortby=mostrecent/json"
)


def itunes_reviews(app_id: str | int, country: str) -> list[str]:
    """Returns review bodies for an app in a country (most recent page)."""
    url = REVIEWS_URL.format(country=country, app_id=app_id)
    r = _get(url)
    if not r:
        return []
    try:
        feed = r.json().get("feed", {})
    except json.JSONDecodeError:
        return []
    entries = feed.get("entry", [])
    # First entry is often the app itself, not a review.
    out = []
    for e in entries:
        content = (e.get("content") or {}).get("label") if isinstance(e, dict) else None
        if content:
            out.append(content)
    return out
