"""The mining pipeline: snowball-crawl autosuggest, mine competitors, score."""
from __future__ import annotations

import csv
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import sources
from .niches import seeds_for_country, competitor_terms_for_country
from .text import extract_phrases, normalize

log = logging.getLogger(__name__)


@dataclass
class KeywordHit:
    keyword: str
    suggest_ranks: list[int] = field(default_factory=list)  # 0-indexed positions
    competitor_hits: int = 0
    review_hits: int = 0
    sources: set[str] = field(default_factory=set)
    sample_competitors: list[str] = field(default_factory=list)

    @property
    def suggest_rank_avg(self) -> float:
        return (sum(self.suggest_ranks) / len(self.suggest_ranks)
                if self.suggest_ranks else 999.0)

    @property
    def score(self) -> float:
        # Higher is better. Apple suggest is the strongest signal (it IS demand).
        s = 0.0
        if self.suggest_ranks:
            # Boost for appearing, extra boost for high rank.
            s += 10 * len(self.suggest_ranks)
            s += max(0, 10 - self.suggest_rank_avg)
        s += 3 * self.competitor_hits
        s += 1 * self.review_hits
        return round(s, 2)


def snowball_suggest(
    seeds: list[str],
    country: str,
    depth: int = 2,
    sleep_s: float = 0.2,
) -> dict[str, list[int]]:
    """Recursively expand seeds via Apple's autocomplete.

    Returns {keyword: [ranks_observed_across_queries]}.
    """
    results: dict[str, list[int]] = defaultdict(list)
    queue: list[tuple[str, int]] = [(s, 0) for s in seeds]
    seen_queries: set[str] = set()

    while queue:
        term, d = queue.pop(0)
        term = normalize(term)
        if term in seen_queries or d > depth:
            continue
        seen_queries.add(term)

        hints = sources.app_store_suggest(term, country)
        time.sleep(sleep_s)
        for rank, hint in enumerate(hints):
            kw = normalize(hint)
            if not kw:
                continue
            results[kw].append(rank)
            if d < depth and kw not in seen_queries:
                queue.append((kw, d + 1))

        log.info("suggest[%s] '%s' -> %d hints (depth %d, queue %d)",
                 country, term, len(hints), d, len(queue))

    return dict(results)


def mine_competitors(
    country: str,
    search_terms: list[str],
    per_term_limit: int = 25,
    review_limit_per_app: int = 1,
) -> tuple[dict[str, int], dict[str, int], dict[str, list[str]]]:
    """Search competitor apps, pull their metadata and reviews.

    Returns (phrase->competitor_hits, phrase->review_hits, phrase->sample_apps).
    """
    seen_app_ids: set[str] = set()
    competitor_texts: list[tuple[str, str]] = []  # (text, app_name)
    review_texts: list[str] = []

    for term in search_terms:
        apps = sources.itunes_search(term, country, limit=per_term_limit)
        for app in apps:
            app_id = str(app.get("trackId", ""))
            if not app_id or app_id in seen_app_ids:
                continue
            seen_app_ids.add(app_id)

            name = app.get("trackName", "") or ""
            blob_parts = [
                name,
                app.get("trackCensoredName", "") or "",
                app.get("description", "") or "",
                # iTunes Search API does not return the keywords field, but
                # primaryGenreName and sellerName sometimes leak useful terms.
                app.get("primaryGenreName", "") or "",
            ]
            blob = " ".join(blob_parts)
            competitor_texts.append((blob, name))

            # Light review pull — small to stay polite and fast.
            for _ in range(review_limit_per_app):
                reviews = sources.itunes_reviews(app_id, country)
                review_texts.extend(reviews)
                time.sleep(0.15)

    # Extract phrases from competitor metadata, tracking which apps mention each.
    comp_hits: dict[str, int] = defaultdict(int)
    samples: dict[str, list[str]] = defaultdict(list)
    for blob, name in competitor_texts:
        phrases = extract_phrases([blob], max_n=3, min_count=1)
        for phrase in phrases:
            comp_hits[phrase] += 1
            if len(samples[phrase]) < 3 and name not in samples[phrase]:
                samples[phrase].append(name)

    review_phrases = extract_phrases(review_texts, max_n=3, min_count=2)
    rev_hits = dict(review_phrases)

    log.info("competitors[%s]: %d apps, %d reviews, %d phrases",
             country, len(seen_app_ids), len(review_texts), len(comp_hits))

    return dict(comp_hits), rev_hits, dict(samples)


def mine_country(
    niche: str,
    country: str,
    depth: int = 2,
) -> list[KeywordHit]:
    seeds = seeds_for_country(niche, country)
    comp_terms = competitor_terms_for_country(niche, country)

    log.info("[%s] %d seeds, %d competitor search terms",
             country, len(seeds), len(comp_terms))

    suggest = snowball_suggest(seeds, country, depth=depth)
    comp_hits, rev_hits, samples = mine_competitors(country, comp_terms)

    all_kws: set[str] = set(suggest) | set(comp_hits) | set(rev_hits)
    hits: dict[str, KeywordHit] = {}
    for kw in all_kws:
        h = KeywordHit(keyword=kw)
        if kw in suggest:
            h.suggest_ranks = suggest[kw]
            h.sources.add("suggest")
        if kw in comp_hits:
            h.competitor_hits = comp_hits[kw]
            h.sources.add("competitor")
            h.sample_competitors = samples.get(kw, [])
        if kw in rev_hits:
            h.review_hits = rev_hits[kw]
            h.sources.add("review")
        hits[kw] = h

    ranked = sorted(hits.values(), key=lambda h: h.score, reverse=True)
    return ranked


def write_csv(hits: list[KeywordHit], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "keyword", "score", "sources", "suggest_rank_avg",
            "suggest_appearances", "competitor_hits", "review_hits",
            "sample_competitors",
        ])
        for h in hits:
            w.writerow([
                h.keyword,
                h.score,
                "|".join(sorted(h.sources)),
                f"{h.suggest_rank_avg:.2f}" if h.suggest_ranks else "",
                len(h.suggest_ranks),
                h.competitor_hits,
                h.review_hits,
                " ; ".join(h.sample_competitors[:3]),
            ])
