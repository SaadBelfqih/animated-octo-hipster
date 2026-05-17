# Apple Ads Keyword Miner

A free, no-API-key keyword research tool for Apple Search Ads. Built for indie
developers who want to mine real, niche-specific keywords across multiple
country storefronts without paying for AppTweak / Sensor Tower / Mobile Action.

Works for any niche. Defaults are tuned for an **AI keyboard** app across
**Germany and France** (plus nearby storefronts).

## What it does

Pulls keyword data from free Apple endpoints and combines them:

1. **App Store autocomplete** (per country) — the real queries Apple suggests
   to users typing in the App Store search bar. Snowball-crawled 2 levels deep.
2. **iTunes Search API** — pulls competitor app metadata (title, subtitle,
   description) per country and extracts n-grams.
3. **iTunes RSS top charts** — discovers top apps in the Utilities category
   per country to feed into competitor mining.
4. **App Store reviews RSS** — extracts the words real users use in reviews of
   your top competitors, in-language.

Outputs ranked CSVs per country with scores, sources, and sample competitors.

## Quick start

```bash
pip install -r requirements.txt
python -m miner.cli --niche ai_keyboard --countries de,fr --out ./out
```

Then look at `./out/keywords_de.csv` and `./out/keywords_fr.csv`.

## Configure a new niche

Edit `miner/niches.py` and add a new entry:

```python
"my_niche": {
    "seeds": {
        "en": ["keyword one", "keyword two"],
        "de": ["stichwort eins"],
        "fr": ["mot clé un"],
    },
    "competitor_search_terms": ["keyboard", "tastatur", "clavier"],
}
```

Then run `python -m miner.cli --niche my_niche --countries de,fr,at,ch`.

## Explore new markets cheaply

Run the same tool against more storefronts:

```bash
python -m miner.cli --niche ai_keyboard --countries de,fr,at,ch,be,nl,it,es --out ./out
```

Compare keyword volume, overlap, and competitor density across markets to
decide where to spend your next €5/day Search Match test budget.

## Output

For each country a CSV with:
- `keyword`
- `score` — composite score across sources
- `sources` — which sources surfaced it (suggest / competitor / review)
- `suggest_rank_avg` — average position in Apple's autocomplete (lower = better)
- `competitor_hits` — how many top apps mention it
- `sample_competitors` — up to 3 example apps that rank for it

Use the top of the list as seeds for an ASA Exact Match campaign. Use the long
tail as input for a Broad / Search Match Discovery campaign.

## Why this works

Apple's autocomplete IS Apple's ranked search-demand signal. Every term it
suggests has measurable popularity. Crawling it recursively across storefronts
is the closest thing to a free Apple Search Ads keyword tool that exists.
