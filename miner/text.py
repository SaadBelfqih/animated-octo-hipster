"""Text normalization and n-gram extraction."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

# Stopwords kept tight on purpose: ASA keywords are often short phrases that
# legitimately contain function words ("keyboard with ai", "clavier pour iphone").
# We strip only the most useless tokens.
STOPWORDS = {
    "en": {"the", "a", "an", "of", "and", "or", "to", "in", "on", "for", "is",
           "it", "this", "that", "with", "your", "you", "my", "me", "i", "be",
           "are", "was", "were", "by", "at", "as", "from", "but", "not", "have",
           "has", "had", "do", "does", "did", "so", "if", "then", "than", "very",
           "can", "will", "just", "all", "any", "more", "most", "best", "app",
           "apps", "ios", "iphone", "ipad"},
    "de": {"der", "die", "das", "und", "oder", "ist", "ein", "eine", "einen",
           "für", "mit", "auf", "in", "zu", "von", "den", "dem", "des", "im",
           "am", "ich", "du", "er", "sie", "es", "wir", "ihr", "nicht", "sehr",
           "auch", "noch", "aber", "wie", "was", "wenn", "dann", "kann", "ist",
           "sind", "war", "waren", "app", "apps", "iphone", "ipad", "beste"},
    "fr": {"le", "la", "les", "un", "une", "des", "et", "ou", "est", "de",
           "du", "à", "au", "aux", "en", "dans", "pour", "avec", "sur", "par",
           "ce", "cette", "ces", "je", "tu", "il", "elle", "nous", "vous", "ils",
           "ne", "pas", "mais", "très", "plus", "aussi", "comme", "quand",
           "si", "alors", "peut", "app", "apps", "iphone", "ipad", "meilleur"},
    "it": {"il", "la", "lo", "i", "gli", "le", "un", "una", "e", "o", "è",
           "di", "da", "per", "con", "su", "in", "non", "che", "app", "iphone"},
    "es": {"el", "la", "los", "las", "un", "una", "y", "o", "es", "de",
           "para", "con", "en", "no", "que", "app", "iphone"},
    "nl": {"de", "het", "een", "en", "of", "is", "van", "voor", "met", "op",
           "in", "niet", "app", "iphone"},
}

ALL_STOPS = set().union(*STOPWORDS.values())

TOKEN_RE = re.compile(r"[a-zA-ZäöüÄÖÜßàâçéèêëîïôûùüÿñ0-9'-]+", re.UNICODE)


def normalize(s: str) -> str:
    s = s.lower().strip()
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"\s+", " ", s)
    return s


def tokenize(s: str) -> list[str]:
    return [normalize(t) for t in TOKEN_RE.findall(s) if len(t) > 1]


def ngrams(tokens: list[str], n: int) -> list[str]:
    return [" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def extract_phrases(
    texts: list[str],
    max_n: int = 3,
    min_count: int = 2,
) -> Counter:
    """Extract 1- to max_n-gram phrases from a list of texts, with stopword filter."""
    counter: Counter = Counter()
    for text in texts:
        toks = tokenize(text)
        for n in range(1, max_n + 1):
            for gram in ngrams(toks, n):
                parts = gram.split()
                # drop if every token is a stopword
                if all(p in ALL_STOPS for p in parts):
                    continue
                # drop if first or last token is a stopword (cleaner phrases)
                if n > 1 and (parts[0] in ALL_STOPS or parts[-1] in ALL_STOPS):
                    continue
                # drop single stopwords
                if n == 1 and parts[0] in ALL_STOPS:
                    continue
                # drop pure numbers
                if all(p.isdigit() for p in parts):
                    continue
                counter[gram] += 1
    return Counter({k: v for k, v in counter.items() if v >= min_count})
