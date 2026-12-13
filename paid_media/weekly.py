"""The last full week of the account, set against what is usual for it.

For each campaign the report compares the week with the eight before it and
says how far outside their spread it falls. Most weeks nothing does, and the
report says so: a note that finds a story every week is not reading the data.
"""

from __future__ import annotations

import calendar
import statistics
from collections import defaultdict
from datetime import date, timedelta

from .data import (
    Data,
    arguments,
    eur,
    load,
    monday,
    pct,
    poisson_at_least,
    poisson_at_most,
    signed,
    table,
)

BASE_WEEKS = 8
FAR = 4.0  # spreads away from the usual before a number is listed
SMALL = 0.15  # ...and a change smaller than this is never listed
QUIET_DEMAND = 0.05  # demand that moved less than this explains nothing
RARE = 0.005  # chance below which a count of leads is listed
LOW_DAY = 0.6  # a day that spends under this share of its usual weekday...
LOW_DAYS = 2  # ...is listed when the week has at least this many
HISTORY_WEEKS = 26  # how far back the report counts its own lines
PACE = 0.10  # spend this far from the budget to date is worth a look...
EARLY, EARLY_PACE = 1 / 3, 0.20  # ...and twice as far in the first third of the month


def last_full_week(as_of: date) -> date:
    """Monday of the last week that had ended by `as_of`."""
    start = monday(as_of)
    return start if as_of - start >= timedelta(days=6) else start - timedelta(days=7)


def _weeks(data: Data, week: date) -> dict:
    """campaign_id -> list of weekly totals, oldest first, ending with `week`."""
    first = week - timedelta(days=7 * BASE_WEEKS)
    cells = defaultdict(
        lambda: [dict(cost=0.0, clicks=0, impressions=0, leads=0) for _ in range(BASE_WEEKS + 1)]
    )
    for row in data.daily:
        index = (row["date"] - first).days // 7
        if 0 <= index <= BASE_WEEKS and row["date"] >= first:
            cell = cells[row["campaign_id"]][index]
            for key in ("cost", "clicks", "impressions"):
                cell[key] += row[key]
    for lead in data.leads:
        index = (lead["date"] - first).days // 7
        if 0 <= index <= BASE_WEEKS and lead["date"] >= first and lead["campaign_id"]:
            cells[lead["campaign_id"]][index]["leads"] += 1
    return cells


def _distance(now: float | None, before: list) -> tuple:
    """Usual value, change against it and how many spreads away the week is."""
    before = [x for x in before if x is not None]
    if now is None or len(before) < 4:
        return None, None, None
    # Median and median deviation: one odd week among the eight does not move
    # the usual value, or widen the spread until the next odd week hides in it.
    usual = statistics.median(before)
    if not usual:
        return usual, None, None
    spread = 1.4826 * statistics.median(abs(x - usual) for x in before)
    # A floor: eight quiet weeks should not make 3% look like an event.
    spread = max(spread, 0.04 * abs(usual))
    return usual, now / usual - 1, (now - usual) / spread


def _spread(before: list) -> float:
    """The same spread as `_distance`, for a usual value set some other way."""
    usual = statistics.median(before)
    spread = 1.4826 * statistics.median(abs(x - usual) for x in before)
    return max(spread, 0.04 * abs(usual))


def review(data: Data, market: str | None = None, week: date | None = None) -> dict:
    week = week or last_full_week(data.as_of)
    cells = _weeks(data, week)
    campaigns = []
    for campaign_id, weeks in cells.items():
        campaign = data.campaigns[campaign_id]
        if market and campaign["market"] != market:
            continue
        now, before = weeks[-1], weeks[:-1]

        def cpc(cell: dict) -> float | None:
            return cell["cost"] / cell["clicks"] if cell["clicks"] else None

        def ctr(cell: dict) -> float | None:
            return cell["clicks"] / cell["impressions"] if cell["impressions"] else None

        measures = {
            "Spend": (now["cost"], [w["cost"] for w in before], eur),
            "Clicks": (now["clicks"], [w["clicks"] for w in before], lambda v: f"{v:,.0f}"),
            "Cost per click": (cpc(now), [cpc(w) for w in before], lambda v: eur(v, 2)),
            "Click-through rate": (ctr(now), [ctr(w) for w in before], lambda v: pct(v, 2)),
        }
        moves = []
        for name, (value, history, show) in measures.items():
            usual, change, distance = _distance(value, history)
            if distance is not None and abs(distance) >= FAR and abs(change) >= SMALL:
                moves.append(
                    dict(
                        measure=name,
                        now=show(value),
                        usual=show(usual),
                        change=change,
                        distance=distance,
                    )
                )
        usual_leads = statistics.fmean(w["leads"] for w in before)
        chance = (
            poisson_at_most(now["leads"], usual_leads)
            if now["leads"] < usual_leads
            else poisson_at_least(now["leads"], usual_leads)
        )
        # A campaign with no leads in eight weeks has no usual count to be far from.
        if usual_leads > 0 and chance < RARE:
            moves.append(
                dict(
                    measure="Leads",
                    now=str(now["leads"]),
                    usual=f"{usual_leads:.1f}",
                    change=now["leads"] / usual_leads - 1 if usual_leads else None,
                    chance=chance,
                )
            )
        campaigns.append(
            dict(
                campaign_id=campaign_id,
                market=campaign["market"],
                now=now,
                usual_cost=statistics.median(w["cost"] for w in before),
                cost_spread=_spread([w["cost"] for w in before]),
                search=campaign["campaign_type"].startswith("search"),
                usual_leads=usual_leads,
                moves=moves,
                days=_low_days(data, campaign_id, week),
                clicks=(now["clicks"], statistics.median(w["clicks"] for w in before)),
                cpc=(cpc(now), statistics.median([c for w in before if (c := cpc(w))] or [0.0])),
            )
        )
    markets = defaultdict(lambda: dict(cost=0.0, leads=0, usual_cost=0.0, usual_leads=0.0))
    for c in campaigns:
        cell = markets[c["market"]]
        cell["cost"] += c["now"]["cost"]
        cell["leads"] += c["now"]["leads"]
        cell["usual_cost"] += c["usual_cost"]
        cell["usual_leads"] += c["usual_leads"]
    demand = {}
    for name in markets:
        before = [
            data.demand.get((week - timedelta(days=7 * back), name))
            for back in range(1, BASE_WEEKS + 1)
        ]
        now = data.demand.get((week, name))
        if now is not None and all(before):
            demand[name] = now / statistics.median(before) - 1
    return dict(
        week=week,
        demand=demand,
        campaigns=sorted(campaigns, key=lambda c: -c["now"]["cost"]),
        markets=dict(markets),
        month=_month(data, week + timedelta(days=6), market),
    )


def _with_demand(c: dict, demand: float | None) -> str:
    """For search, how much of a change in spend the market's demand explains."""
    if not c["search"] or demand is None or not c["usual_cost"]:
        return ""
    expected = c["usual_cost"] * (1 + demand)
    gap = c["now"]["cost"] - expected
    away = gap / c["cost_spread"]
    inside = abs(away) < FAR or abs(gap) < SMALL * c["usual_cost"]
    return (
        f" Search spend follows demand, and {c['market']} demand moved "
        f"{signed(demand)}: following it, about {eur(expected)} was to be expected. "
        f"The week is {eur(abs(gap))} {'below' if gap < 0 else 'above'} that, "
        + (
            f"{abs(away):.1f} spreads away even once demand is counted."
            if not inside
            else "inside the usual range once demand is counted: the calendar and "
            "ordinary variation."
            if abs(demand) >= QUIET_DEMAND
            else "inside the usual week-to-week range. Demand barely moved, so this is "
            "ordinary variation, not the calendar."
        )
    )


def _low_days(data: Data, campaign_id: str, week: date) -> list:
    """Days of the week that spent far less than the same weekday usually does."""
    first = week - timedelta(days=7 * BASE_WEEKS)
    by_weekday = defaultdict(list)
    this_week = {}
    for row in data.daily:
        if row["campaign_id"] != campaign_id or row["date"] < first:
            continue
        if row["date"] >= week and row["date"] < week + timedelta(days=7):
            this_week[row["date"]] = row["cost"]
        elif row["date"] < week:
            by_weekday[row["date"].weekday()].append(row["cost"])
    low = []
    for day in sorted(this_week):
        usual = statistics.median(by_weekday[day.weekday()]) if by_weekday[day.weekday()] else 0.0
        if usual and this_week[day] < LOW_DAY * usual:
            low.append((day, this_week[day], usual))
    return low if len(low) >= LOW_DAYS else []


def lines(r: dict) -> int:
    """How many lines a review lists: its measures, and its campaigns with low days."""
    return sum(len(c["moves"]) + bool(c["days"]) for c in r["campaigns"])


def usual_lines(data: Data, week: date, market: str | None = None) -> float | None:
    """Median number of lines the report listed over the weeks before `week`."""
    first = min(r["date"] for r in data.daily) + timedelta(days=7 * (BASE_WEEKS + 1))
    counts = []
    for back in range(1, HISTORY_WEEKS + 1):
        earlier = week - timedelta(days=7 * back)
        if earlier >= first:
            counts.append(lines(review(data, market, earlier)))
    return statistics.median(counts) if len(counts) >= 8 else None


def _month(data: Data, day: date, market: str | None) -> list:
    """Month to `day` against the monthly plan, market by market."""
    key = day.strftime("%Y-%m")
    days_in_month = calendar.monthrange(day.year, day.month)[1]
    elapsed = day.day / days_in_month
    out = []
    for (month, name), (budget, target) in sorted(data.targets.items()):
        if month != key or (market and name != market):
            continue
        cost = sum(
            r["cost"]
            for r in data.daily
            if r["date"].strftime("%Y-%m") == key
            and r["date"] <= day
            and data.campaigns[r["campaign_id"]]["market"] == name
        )
        leads = sum(
            1
            for x in data.leads
            if x["date"].strftime("%Y-%m") == key
            and x["date"] <= day
            and x["market"] == name
            and x["campaign_id"]
        )
        expected = target * elapsed
        out.append(
            dict(
                market=name,
                elapsed=elapsed,
                budget=budget,
                cost=cost,
                target=target,
                leads=leads,
                pace=cost / (budget * elapsed) - 1 if budget and elapsed else 0.0,
                chance=poisson_at_most(leads, expected)
                if leads < expected
                else poisson_at_least(leads, expected),
            )
        )
    return out


def render(data: Data, market: str | None = None) -> str:
    r = review(data, market)
    week, end = r["week"], r["week"] + timedelta(days=6)
    out = [
        f"# Week of {week} to {end}",
        "",
        f'Each number is set against the {BASE_WEEKS} weeks before. "Spreads away" is the '
        "distance from the usual value measured in the usual week-to-week variation: "
        f"below {FAR:.0f}, or a change under {pct(SMALL)}, is an ordinary week and is not "
        "listed. Leads are counts, so they "
        "get the chance of a week this far from usual happening by luck, and are listed "
        f"under {pct(RARE, 1)}. Leads are the CRM's paid leads by the day they were created. "
        "Usual spend is the median of the eight weeks, usual leads their average.",
        "",
        '"Demand" is the week\'s unpaid clicks on the brand name against the same eight '
        "weeks: it moves with the calendar and not with the ads.",
        "",
        "## Markets",
        "",
    ]
    rows = []
    for name, m in sorted(r["markets"].items(), key=lambda kv: -kv[1]["cost"]):
        rows.append(
            [
                name,
                eur(m["cost"]),
                signed(m["cost"] / m["usual_cost"] - 1) if m["usual_cost"] else "",
                m["leads"],
                f"{m['usual_leads']:.0f}",
                eur(m["cost"] / m["leads"]) if m["leads"] else "",
                eur(m["usual_cost"] / m["usual_leads"]) if m["usual_leads"] else "",
                signed(r["demand"][name]) if name in r["demand"] else "",
            ]
        )
    out += table(
        [
            "Market",
            "Spend",
            "Against usual",
            "Leads",
            "Usual leads",
            "Cost per lead",
            "Usual",
            "Demand",
        ],
        rows,
    )
    moved = [c for c in r["campaigns"] if c["moves"] or c["days"]]
    out += ["## Campaigns outside their usual range", ""]
    if not moved:
        out += [f"None of the {len(r['campaigns'])} campaigns.", ""]
    else:
        rows = []
        for c in moved:
            for move in c["moves"]:
                rows.append(
                    [
                        c["campaign_id"],
                        move["measure"],
                        move["now"],
                        move["usual"],
                        "" if move["change"] is None else signed(move["change"]),
                        f"{move['distance']:+.1f}" if "distance" in move else "",
                        pct(move["chance"], 1) if "chance" in move else "",
                    ]
                )
        if rows:
            out += table(
                ["Campaign", "Measure", "This week", "Usual", "Change", "Spreads away", "Chance"],
                rows,
            )
        days = [(c["campaign_id"], d) for c in moved for d in c["days"]]
        if days:
            out += [
                f"Campaigns with {LOW_DAYS} or more days under {pct(LOW_DAY)} of what that "
                "weekday usually spends:",
                "",
            ]
        if days:
            out += table(
                ["Campaign", "Day", "Spend", "Usual for that weekday"],
                [[name, f"{d[0]} ({d[0]:%a})", eur(d[1]), eur(d[2])] for name, d in days],
            )
        out += ["Each of these campaigns over the whole week, so nothing has to be added up:", ""]
        for c in moved:
            if not c["cpc"][0]:
                continue
            price = c["clicks"][0] * (c["cpc"][0] - c["cpc"][1])
            out += [
                f"- {c['campaign_id']}: {eur(c['now']['cost'])} spent against a usual "
                f"{eur(c['usual_cost'])}, {c['clicks'][0]:,} clicks against "
                f"{c['clicks'][1]:,.0f}, {eur(c['cpc'][0], 2)} per click against "
                f"{eur(c['cpc'][1], 2)}, {c['now']['leads']} leads against a usual "
                f"{c['usual_leads']:.1f}. At the usual price its clicks would have cost "
                f"{eur(abs(price))} {'less' if price > 0 else 'more'}."
                + _with_demand(c, r["demand"].get(c["market"]))
            ]
        out += [""]
    usual = usual_lines(data, week, market)
    out += [
        f"The other {len(r['campaigns']) - len(moved)} campaigns are inside their usual range."
        if moved
        else "",
        f"This report lists {lines(r)} line{'' if lines(r) == 1 else 's'} this week. "
        f"Over the {HISTORY_WEEKS} weeks before "
        f"it listed a median of {usual:.0f} a week, so that many are to be expected with "
        "nothing behind them."
        if usual is not None
        else "",
        "",
    ]
    if r["month"]:
        share = r["month"][0]["elapsed"]
        line = EARLY_PACE if share < EARLY else PACE
        out += [
            f"## Month to {end} against the plan",
            "",
            f'{pct(share)} of the month has passed. The plan is monthly, so "expected by '
            'now" spreads it evenly over the days, which a month that starts on a weekend '
            f"or holds a holiday does not do. Spend within {pct(line)} of the budget to date "
            "is on plan at this point of the month"
            + (
                f": in the first third a few days decide the figure, and the line is "
                f"{pct(PACE)} after that."
                if share < EARLY
                else "."
            ),
            "",
        ]
        out += table(
            [
                "Market",
                "Spend",
                "Budget by now",
                "Spend against budget",
                "Leads",
                "Target by now",
                "Chance of this gap",
            ],
            [
                [
                    m["market"],
                    eur(m["cost"]),
                    eur(m["budget"] * m["elapsed"]),
                    signed(m["pace"]) + ("" if abs(m["pace"]) <= line else " (off)"),
                    m["leads"],
                    f"{m['target'] * m['elapsed']:.0f}",
                    pct(m["chance"]),
                ]
                for m in r["month"]
            ],
        )
    elif "targets_monthly.csv" in data.missing:
        out += [
            "No targets_monthly.csv in the data folder, so there is no plan to compare with.",
            "",
        ]
    return "\n".join(out)


def main() -> None:
    args = arguments(__doc__.splitlines()[0]).parse_args()
    print(render(load(args.data, args.as_of), args.market))


if __name__ == "__main__":
    main()
