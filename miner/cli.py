"""Command-line entry point: python -m miner.cli --niche ai_keyboard --countries de,fr"""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .mine import mine_country, write_csv
from .niches import NICHES


def main() -> None:
    p = argparse.ArgumentParser(description="Free Apple Search Ads keyword miner.")
    p.add_argument("--niche", required=True, choices=list(NICHES.keys()))
    p.add_argument("--countries", required=True,
                   help="Comma-separated country codes, e.g. de,fr,at,ch")
    p.add_argument("--depth", type=int, default=2,
                   help="Autosuggest recursion depth (default 2)")
    p.add_argument("--out", default="./out", help="Output directory")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    out_dir = Path(args.out)
    countries = [c.strip().lower() for c in args.countries.split(",") if c.strip()]

    all_hits: dict[str, list] = {}
    for c in countries:
        print(f"\n=== Mining {c.upper()} ===")
        hits = mine_country(args.niche, c, depth=args.depth)
        path = out_dir / f"keywords_{c}.csv"
        write_csv(hits, path)
        all_hits[c] = hits
        print(f"  -> {len(hits)} keywords written to {path}")
        print("  top 10:")
        for h in hits[:10]:
            print(f"    {h.score:>6}  {h.keyword}  [{'|'.join(sorted(h.sources))}]")

    # Cross-country summary: which keywords appear in multiple markets.
    cross: dict[str, set[str]] = {}
    for c, hits in all_hits.items():
        for h in hits[:200]:
            cross.setdefault(h.keyword, set()).add(c)
    shared = sorted(
        ((kw, cs) for kw, cs in cross.items() if len(cs) > 1),
        key=lambda x: (-len(x[1]), x[0]),
    )
    if shared:
        summary = out_dir / "cross_country_overlap.csv"
        with summary.open("w", encoding="utf-8") as f:
            f.write("keyword,countries\n")
            for kw, cs in shared:
                f.write(f"\"{kw}\",{'|'.join(sorted(cs))}\n")
        print(f"\nCross-country overlap: {len(shared)} keywords -> {summary}")


if __name__ == "__main__":
    main()
