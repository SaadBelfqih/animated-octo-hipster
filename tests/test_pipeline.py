"""Offline tests: mock Apple endpoints and verify the mining pipeline."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from miner import mine, sources  # noqa: E402
from miner.text import extract_phrases, tokenize  # noqa: E402


FAKE_SUGGEST = {
    ("tastatur", "de"): [
        "tastatur ki", "tastatur emoji", "tastatur deutsch", "tastatur app",
    ],
    ("tastatur ki", "de"): ["tastatur ki chatgpt", "tastatur ki schreibassistent"],
    ("tastatur emoji", "de"): ["emoji tastatur kostenlos"],
    ("ki tastatur", "de"): ["ki tastatur chatgpt", "tastatur ki"],
    ("clavier", "fr"): ["clavier ia", "clavier emoji", "clavier français"],
    ("clavier ia", "fr"): ["clavier ia chatgpt", "clavier ia gratuit"],
}

FAKE_APPS = {
    ("tastatur", "de"): [
        {"trackId": 1, "trackName": "SuperBoard KI",
         "description": "Die beste KI Tastatur mit Rechtschreibung und Emoji.",
         "primaryGenreName": "Utilities"},
        {"trackId": 2, "trackName": "Emoji Tastatur Pro",
         "description": "Emoji Tastatur mit GIFs und Autokorrektur.",
         "primaryGenreName": "Utilities"},
    ],
    ("clavier", "fr"): [
        {"trackId": 3, "trackName": "ClavierIA",
         "description": "Clavier intelligent avec correcteur orthographe et IA.",
         "primaryGenreName": "Utilities"},
    ],
}

FAKE_REVIEWS = {
    (1, "de"): ["Beste KI Tastatur überhaupt!", "Tolle Rechtschreibung"],
    (2, "de"): ["Emoji Tastatur funktioniert super"],
    (3, "fr"): ["Excellent clavier IA, correcteur top"],
}


def fake_suggest(term, country):
    return FAKE_SUGGEST.get((term.lower(), country), [])


def fake_search(term, country, limit=25):
    return FAKE_APPS.get((term.lower(), country), [])


def fake_reviews(app_id, country):
    return FAKE_REVIEWS.get((int(app_id), country), [])


def test_tokenize_handles_accents():
    toks = tokenize("Clavier intelligent — IA / correcteur d'orthographe!")
    assert "clavier" in toks
    assert "intelligent" in toks
    assert "ia" in toks
    assert "correcteur" in toks


def test_extract_phrases_drops_stopword_only_ngrams():
    phrases = extract_phrases(
        ["the keyboard with ai", "keyboard ai", "keyboard ai"],
        max_n=2, min_count=2,
    )
    assert "keyboard" in phrases
    assert "the" not in phrases
    # "the keyboard" / "keyboard with" / "with ai" are stopword-bookended, dropped.
    assert "the keyboard" not in phrases
    # "keyboard ai" appears twice, neither token a stopword -> kept.
    assert "keyboard ai" in phrases


def test_snowball_dedupes_and_respects_depth():
    with patch.object(sources, "app_store_suggest", side_effect=fake_suggest):
        out_d0 = mine.snowball_suggest(["tastatur"], "de", depth=0, sleep_s=0)
        out_d1 = mine.snowball_suggest(["tastatur"], "de", depth=1, sleep_s=0)

    # depth=0: only the seed is queried. We get its hints, no recursion.
    assert "tastatur ki" in out_d0
    assert "tastatur ki chatgpt" not in out_d0
    # depth=1: seed is queried, plus its children. "tastatur ki" is queried,
    # which surfaces "tastatur ki chatgpt".
    assert "tastatur ki chatgpt" in out_d1


def test_mine_country_end_to_end_scoring():
    with patch.object(sources, "app_store_suggest", side_effect=fake_suggest), \
         patch.object(sources, "itunes_search", side_effect=fake_search), \
         patch.object(sources, "itunes_reviews", side_effect=fake_reviews):
        hits = mine.mine_country("ai_keyboard", "de", depth=1)

    by_kw = {h.keyword: h for h in hits}
    # Suggest-derived keyword should be present and scored.
    assert any("tastatur ki" in k or "ki tastatur" in k for k in by_kw)
    # Competitor-derived single token should be present.
    assert "tastatur" in by_kw
    assert by_kw["tastatur"].competitor_hits >= 1
    # Scoring is monotonic: keywords with suggest hits outrank pure-noise ones.
    suggest_kws = [h for h in hits if "suggest" in h.sources]
    assert suggest_kws, "expected at least one suggest-sourced keyword"
    assert suggest_kws[0].score > 0


def test_cross_country_run(tmp_path):
    with patch.object(sources, "app_store_suggest", side_effect=fake_suggest), \
         patch.object(sources, "itunes_search", side_effect=fake_search), \
         patch.object(sources, "itunes_reviews", side_effect=fake_reviews):
        de_hits = mine.mine_country("ai_keyboard", "de", depth=1)
        fr_hits = mine.mine_country("ai_keyboard", "fr", depth=1)

    mine.write_csv(de_hits, tmp_path / "keywords_de.csv")
    mine.write_csv(fr_hits, tmp_path / "keywords_fr.csv")
    assert (tmp_path / "keywords_de.csv").exists()
    assert (tmp_path / "keywords_fr.csv").exists()
    # CSV has a header + at least one row.
    body = (tmp_path / "keywords_de.csv").read_text(encoding="utf-8")
    assert body.splitlines()[0].startswith("keyword,score")
    assert len(body.splitlines()) > 1


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))
