"""Search terms of each search campaign, with what the numbers alone can say.

The report does not decide what a search means. It gives each term its cost,
its leads, the leads it should have had at its campaign's rate and how
likely it is to have so few by chance. Reading the search is left to the
reader: that is the part a table cannot do, and the part that needs the
language.

Called with `--negatives`, it adds up what a list of negative keywords would
block, so that nobody has to sum a column by hand, and it names every search
each one would block, so that a negative that also blocks a buyer is seen
before it is applied.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from .data import Data, arguments, eur, load, monday, pct, poisson_at_most, table

WEEKS = 13
FLOOR = 5  # clicks in the window below which a term is not listed on its own
WORD_TERMS = 3  # a word is listed when at least this many terms hold it...
WORD_SHARE = 0.005  # ...and they took at least this share of the listed cost
WORD_ROWS = 40


def window(as_of: date, weeks: int = WEEKS) -> tuple[date, date]:
    """Monday of the first week and Sunday of the last: full weeks ended by `as_of`."""
    last = monday(as_of + timedelta(days=1)) - timedelta(days=7)
    return last - timedelta(days=7 * (weeks - 1)), last + timedelta(days=6)


def words_of(term: str) -> list[str]:
    return term.lower().split()


def blocks(negative: str, term: str) -> bool:
    """Whether a negative keyword stops a search.

    `[exact]` stops that search only. `broad:words` stops any search that
    holds all those words, in any order. Anything else is phrase match: the
    words of the negative, in order and together, somewhere in the search.
    Negatives match the words as typed: no plurals, no accent variants.
    """
    negative = negative.strip().lower()
    if negative.startswith("[") and negative.endswith("]"):
        return words_of(negative[1:-1]) == words_of(term)
    if negative.startswith("broad:"):
        return set(words_of(negative[len("broad:") :])) <= set(words_of(term))
    want, have = words_of(negative), words_of(term)
    return any(have[i : i + len(want)] == want for i in range(len(have) - len(want) + 1))


def _shortfall(leads: int, clicks: int, total: dict) -> tuple[float, float | None]:
    """Leads the clicks should have brought at the rate of the campaign's other clicks."""
    other_clicks = total["clicks"] - clicks
    rate = (total["leads"] - leads) / other_clicks if other_clicks > 0 else 0.0
    expected = clicks * rate
    return expected, poisson_at_most(leads, expected) if leads < expected else None


def review(data: Data, market: str | None = None, weeks: int = WEEKS) -> list[dict]:
    """One entry per search campaign that has listed terms in the window."""
    start, end = window(data.as_of, weeks)
    earlier = start - timedelta(days=7 * weeks)  # the window before, to show what has grown
    by_campaign = defaultdict(list)
    prior = defaultdict(lambda: defaultdict(int))
    for row in data.terms:
        if start <= row["week"] <= end:
            by_campaign[row["campaign_id"]].append(row)
        elif earlier <= row["week"] < start:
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
        if total["clicks"] == 0:
            continue
        before = prior[campaign_id]
        before_total = sum(before.values())
        listed = []
        for term, cell in terms.items():
            expected, chance = _shortfall(cell["leads"], cell["clicks"], total)
            listed.append(
                dict(
                    term=term,
                    clicks=cell["clicks"],
                    cost=cell["cost"],
                    leads=cell["leads"],
                    expected=expected,
                    chance=chance,
                    share=cell["clicks"] / total["clicks"],
                    share_before=before[term] / before_total if before_total else None,
                    new=bool(before_total) and term not in before,
                )
            )
        listed.sort(key=lambda t: (-t["cost"], t["term"]))
        spent = sum(
            r["cost"]
            for r in data.daily
            if r["campaign_id"] == campaign_id and start <= r["date"] <= end
        )
        out.append(
            dict(
                campaign_id=campaign_id,
                market=campaign["market"],
                channel=campaign["channel"],
                total=total,
                listed_share=total["cost"] / spent if spent else 0.0,
                terms=listed,
                words=_words(listed, total, before, before_total),
            )
        )
    return sorted(out, key=lambda c: -c["total"]["cost"])


def _words(listed: list, total: dict, before: dict, before_total: int) -> list[dict]:
    """Words and runs of two or three words that recur, with everything typed around them."""
    groups = defaultdict(lambda: dict(terms=set(), clicks=0, cost=0.0, leads=0))
    for t in listed:
        tokens = words_of(t["term"])
        grams = {w for w in tokens if len(w) > 2}
        for size in (2, 3):
            grams |= {" ".join(tokens[i : i + size]) for i in range(len(tokens) - size + 1)}
        for gram in grams:
            cell = groups[gram]
            cell["terms"].add(t["term"])
            for key in ("clicks", "cost", "leads"):
                cell[key] += t[key]
    out = []
    for gram, cell in groups.items():
        if len(cell["terms"]) < WORD_TERMS or cell["cost"] < WORD_SHARE * total["cost"]:
            continue
        expected, chance = _shortfall(cell["leads"], cell["clicks"], total)
        earlier = sum(clicks for term, clicks in before.items() if blocks(gram, term))
        out.append(
            dict(
                word=gram,
                terms=len(cell["terms"]),
                clicks=cell["clicks"],
                cost=cell["cost"],
                leads=cell["leads"],
                expected=expected,
                chance=chance,
                share=cell["clicks"] / total["clicks"],
                share_before=earlier / before_total if before_total else None,
            )
        )
    # A longer run that holds exactly the same searches as a shorter one adds nothing:
    # the shorter root is kept, because it also catches the variants not typed yet.
    seen, kept = set(), []
    for row in sorted(out, key=lambda w: (-w["cost"], len(w["word"]), w["word"])):
        key = (row["terms"], row["clicks"], round(row["cost"], 2))
        if key not in seen:
            seen.add(key)
            kept.append(row)
    return kept[:WORD_ROWS]


def _row(x: dict, name: str) -> list:
    return [
        name,
        f"{x['clicks']:,}",
        eur(x["cost"]),
        x["leads"],
        f"{x['expected']:.1f}",
        "" if x["chance"] is None else pct(x["chance"]),
        pct(x["share"], 1),
        "" if x["share_before"] is None else pct(x["share_before"], 1),
    ]


def render(data: Data, market: str | None = None, weeks: int = WEEKS) -> str:
    if not data.terms:
        return "No search_terms.csv in the data folder, so there is nothing to review."
    start, end = window(data.as_of, weeks)
    out = [
        f"# Search terms, {weeks} weeks from {start} to {end}",
        "",
        'Each campaign\'s terms, most expensive first. "Leads expected" is what the clicks '
        "would have brought at the rate of the campaign's other clicks. \"Chance of so "
        'few" is how often clicks that good would show this few leads: near 0%, the '
        "shortfall is not luck; above 20%, the numbers alone prove nothing; blank, there "
        'is no shortfall. "Share of clicks" is the part of the listed clicks, now and in '
        f"the {weeks} weeks before, to show what is growing. Leads are the ones the "
        "platform credits to the search: the CRM does not know which search a lead "
        "typed, so what those leads became is not in this report. The numbers do not "
        "say what a search means.",
        "",
    ]
    header = [
        "Search term",
        "Clicks",
        "Cost",
        "Leads",
        "Leads expected",
        "Chance of so few",
        "Share of clicks",
        f"In the {weeks} weeks before",
    ]
    for c in review(data, market, weeks):
        t = c["total"]
        per_lead = eur(t["cost"] / t["leads"]) if t["leads"] else "no leads"
        big = [x for x in c["terms"] if x["clicks"] >= FLOOR]
        small = [x for x in c["terms"] if x["clicks"] < FLOOR]
        out += [
            f"## {c['campaign_id']}",
            "",
            f"Market {c['market']}, {c['channel'].replace('_', ' ')}. Listed terms: "
            f"{t['clicks']:,} clicks, {eur(t['cost'])}, {t['leads']} leads, {per_lead} per "
            f"lead, in {len(c['terms'])} different searches. They cover "
            f"{pct(c['listed_share'])} of what the campaign spent in those weeks; the "
            "platform does not list the rest.",
            "",
        ]
        out += table(header, [_row(x, x["term"] + (" (new)" if x["new"] else "")) for x in big])
        if small:
            out += [
                f"{len(small)} more searches had fewer than {FLOOR} clicks each: "
                f"{sum(x['clicks'] for x in small):,} clicks, "
                f"{eur(sum(x['cost'] for x in small))}, {sum(x['leads'] for x in small)} "
                f"leads, {sum(x['new'] for x in small)} of them not seen in the {weeks} "
                "weeks before. They are too small to read one by one, and they are counted "
                "in the table of words below.",
                "",
            ]
        if c["words"]:
            out += [
                "Words and runs of two or three words that recur, with every search that "
                "holds them added up, small ones included. A search counts under each of its "
                "words, "
                "so the rows overlap and do not add up.",
                "",
            ]
            out += table(
                ["Word", "Searches", *header[1:]],
                [[w["word"], w["terms"], *_row(w, "")[1:]] for w in c["words"]],
            )
    return "\n".join(out)


def render_negatives(data: Data, negatives: list[str], market: str | None, weeks: int) -> str:
    """What a list of negative keywords would have blocked, campaign by campaign."""
    start, end = window(data.as_of, weeks)
    out = [
        f"# What these negative keywords would have blocked, {start} to {end}",
        "",
        "Phrase match unless written `[like this]`, which is exact. A negative stops the "
        "words as typed: it does not cover plurals or a word with its accent left out, "
        "so each form seen in the report needs its own (Google does cover misspellings). "
        "Read the list of searches each "
        "one blocks before applying it.",
        "",
    ]
    for c in review(data, market, weeks):
        rows, blocked = [], {}
        for negative in negatives:
            hit = [t for t in c["terms"] if blocks(negative, t["term"])]
            if not hit:
                continue
            blocked |= {t["term"]: t for t in hit}
            names = ", ".join(t["term"] for t in hit[:12])
            rows.append(
                [
                    negative,
                    len(hit),
                    f"{sum(t['clicks'] for t in hit):,}",
                    eur(sum(t["cost"] for t in hit)),
                    sum(t["leads"] for t in hit),
                    names + (f", and {len(hit) - 12} more" if len(hit) > 12 else ""),
                ]
            )
        if not rows:
            continue
        cost = sum(t["cost"] for t in blocked.values())
        out += [f"## {c['campaign_id']}", ""]
        out += table(["Negative", "Searches", "Clicks", "Cost", "Leads", "Searches blocked"], rows)
        out += [
            f"Together, counting each search once: {len(blocked)} searches, "
            f"{sum(t['clicks'] for t in blocked.values()):,} clicks, {eur(cost)}, "
            f"{sum(t['leads'] for t in blocked.values())} leads. That is "
            f"{pct(cost / c['total']['cost'], 1)} of the {eur(c['total']['cost'])} of listed "
            "spend in this campaign.",
            "",
        ]
    if not any(line.startswith("## ") for line in out):
        out += ["None of them matches a listed search.", ""]
    return "\n".join(out)


def main() -> None:
    parser = arguments(__doc__.splitlines()[0])
    parser.add_argument("--weeks", type=int, default=WEEKS, help="length of the window")
    parser.add_argument(
        "--negatives",
        help='negative keywords separated by "|", to add up what they would block',
    )
    args = parser.parse_args()
    data = load(args.data, args.as_of)
    if args.negatives:
        negatives = [n.strip() for n in args.negatives.split("|") if n.strip()]
        print(render_negatives(data, negatives, args.market, args.weeks))
    else:
        print(render(data, args.market, args.weeks))


if __name__ == "__main__":
    main()
