"""Search terms of each search campaign, with what the numbers alone can say.

The report does not decide what a search means. It gives each term its cost,
its leads, the leads it should have had at its campaign's rate and how
likely it is to have so few by chance. Reading the search is left to the
reader: that is the part a table cannot do, and the part that needs the
language.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from .data import Data, arguments, eur, load, pct, poisson_at_most, table

WINDOW_DAYS = 91  # thirteen weeks


def review(data: Data, market: str | None = None, days: int = WINDOW_DAYS) -> list[dict]:
    """One entry per search campaign that has listed terms in the window."""
    start = data.as_of - timedelta(days=days)
    earlier = start - timedelta(days=days)  # the window before, to show what has grown
    by_campaign = defaultdict(list)
    prior = defaultdict(lambda: defaultdict(int))
    for row in data.terms:
        if row["week"] > start:
            by_campaign[row["campaign_id"]].append(row)
        elif row["week"] > earlier:
            prior[row["campaign_id"]][row["term"]] += row["clicks"]
    out = []
    for campaign_id, rows in by_campaign.items():
        campaign = data.campaigns[campaign_id]
        if market and campaign["market"] != market:
            continue
        total = dict(clicks=0, cost=0.0, leads=0)
        terms = defaultdict(lambda: dict(clicks=0, cost=0.0, leads=0))
        for row in rows:
            cell = terms[row["term"]]
            for key in total:
                total[key] += row[key]
                cell[key] += row[key]
        before = prior[campaign_id]
        before_total = sum(before.values())
        rate = total["leads"] / total["clicks"]
        listed = []
        for term, cell in terms.items():
            expected = cell["clicks"] * rate
            listed.append(
                dict(
                    term=term,
                    clicks=cell["clicks"],
                    cost=cell["cost"],
                    leads=cell["leads"],
                    expected=expected,
                    chance=poisson_at_most(cell["leads"], expected),
                    share=cell["clicks"] / total["clicks"],
                    share_before=before[term] / before_total if before_total else None,
                    new=bool(before_total) and term not in before,
                )
            )
        listed.sort(key=lambda t: -t["cost"])
        spent = sum(
            r["cost"] for r in data.daily if r["campaign_id"] == campaign_id and r["date"] > start
        )
        out.append(
            dict(
                campaign_id=campaign_id,
                market=campaign["market"],
                channel=campaign["channel"],
                total=total,
                listed_share=total["cost"] / spent if spent else 0.0,
                terms=listed,
            )
        )
    return sorted(out, key=lambda c: -c["total"]["cost"])


def render(data: Data, market: str | None = None, days: int = WINDOW_DAYS) -> str:
    if not data.terms:
        return "No search_terms.csv in the data folder, so there is nothing to review."
    campaigns = review(data, market, days)
    weeks = days // 7
    out = [
        f"# Search terms, last {weeks} weeks to {data.as_of}",
        "",
        'Each campaign\'s terms, most expensive first. "Leads expected" is what the term '
        "would have brought at its campaign's own rate of leads per click. \"Chance of so "
        'few" is how often a term that good would show this few leads: near 0%, the '
        'shortfall is not luck; above 20%, the numbers alone prove nothing. "Share of '
        f"clicks\" is the term's part of the listed clicks, now and in the {weeks} weeks "
        "before, to show what is growing. The numbers do not say what a search means.",
        "",
    ]
    for c in campaigns:
        t = c["total"]
        per_lead = eur(t["cost"] / t["leads"]) if t["leads"] else "no leads"
        out += [
            f"## {c['campaign_id']}",
            "",
            f"Market {c['market']}, {c['channel'].replace('_', ' ')}. Listed terms: "
            f"{t['clicks']:,} clicks, {eur(t['cost'])}, {t['leads']} leads, {per_lead} per "
            f"lead. They cover {pct(c['listed_share'])} of what the campaign spent; the "
            "platform does not list the rest.",
            "",
        ]
        out += table(
            [
                "Search term",
                "Clicks",
                "Cost",
                "Leads",
                "Leads expected",
                "Chance of so few",
                "Share of clicks",
                f"In the {weeks} weeks before",
            ],
            [
                [
                    x["term"] + (" (new)" if x["new"] else ""),
                    x["clicks"],
                    eur(x["cost"]),
                    x["leads"],
                    f"{x['expected']:.1f}",
                    pct(x["chance"]),
                    pct(x["share"], 1),
                    "" if x["share_before"] is None else pct(x["share_before"], 1),
                ]
                for x in c["terms"]
            ],
        )
    return "\n".join(out)


def main() -> None:
    parser = arguments(__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=WINDOW_DAYS, help="length of the window")
    args = parser.parse_args()
    print(render(load(args.data, args.as_of), args.market, args.days))


if __name__ == "__main__":
    main()
