"""Niche definitions: seed keywords and competitor search terms per language."""

NICHES = {
    "ai_keyboard": {
        "seeds": {
            "en": [
                "keyboard", "ai keyboard", "emoji keyboard", "gif keyboard",
                "grammar", "spell check", "autocorrect", "translate keyboard",
                "writing assistant", "chatgpt keyboard", "smart keyboard",
                "predictive keyboard", "swipe keyboard", "voice keyboard",
            ],
            "de": [
                "tastatur", "ki tastatur", "emoji tastatur", "rechtschreibung",
                "autokorrektur", "grammatik", "schreibassistent",
                "tastatur mit ki", "intelligente tastatur", "übersetzer tastatur",
            ],
            "fr": [
                "clavier", "clavier ia", "clavier emoji", "correcteur",
                "correcteur orthographe", "grammaire", "clavier intelligent",
                "assistant écriture", "clavier traduction", "clavier ai",
            ],
            "it": ["tastiera", "tastiera ia", "correttore", "grammatica"],
            "es": ["teclado", "teclado ia", "corrector", "gramatica"],
            "nl": ["toetsenbord", "ai toetsenbord", "spellingcontrole"],
        },
        # Used to discover top competitor apps via iTunes Search API.
        "competitor_search_terms": {
            "en": ["keyboard", "ai keyboard"],
            "de": ["tastatur", "ki tastatur"],
            "fr": ["clavier", "clavier ia"],
            "it": ["tastiera"],
            "es": ["teclado"],
            "nl": ["toetsenbord"],
        },
        # Brand names worth bidding on defensively / offensively.
        "competitor_brands": [
            "grammarly", "swiftkey", "gboard", "fleksy", "typewise",
            "wordtune", "deepl", "notta",
        ],
    },
}


# Map storefront country -> primary language(s) for seed selection.
COUNTRY_LANGS = {
    "us": ["en"],
    "gb": ["en"],
    "de": ["de", "en"],
    "at": ["de", "en"],
    "ch": ["de", "fr", "en"],
    "fr": ["fr", "en"],
    "be": ["fr", "nl", "en"],
    "ca": ["en", "fr"],
    "nl": ["nl", "en"],
    "it": ["it", "en"],
    "es": ["es", "en"],
}


def seeds_for_country(niche: str, country: str) -> list[str]:
    n = NICHES[niche]
    langs = COUNTRY_LANGS.get(country, ["en"])
    out: list[str] = []
    for lang in langs:
        out.extend(n["seeds"].get(lang, []))
    # dedupe, preserve order
    seen = set()
    result = []
    for s in out:
        k = s.lower().strip()
        if k and k not in seen:
            seen.add(k)
            result.append(k)
    return result


def competitor_terms_for_country(niche: str, country: str) -> list[str]:
    n = NICHES[niche]
    langs = COUNTRY_LANGS.get(country, ["en"])
    out: list[str] = []
    for lang in langs:
        out.extend(n["competitor_search_terms"].get(lang, []))
    seen = set()
    return [t for t in out if not (t in seen or seen.add(t))]
