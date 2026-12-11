"""Each Meta ad, judged on what its leads become and not only on what they cost.

An account of this size gives an ad a handful of leads a month, so everything
is read over thirteen weeks: what the ad cost, what its leads cost, how many
are on a company address and how many marketing went on to qualify. An ad can
win on cost and lose on what its leads become. The trend sets the last four
weeks against the twelve before.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from .data import Data, arguments, eur, gap_by_luck, load, monday, pct, signed, table

RECENT_DAYS = 28
QUALITY_DAYS = 91
MQL_DAYS = 14  # a lead is given this long to qualify before it counts
BASE_DAYS = 84  # the trend sets the last four weeks against the twelve before
# name -> (youngest, oldest) age in days of what the window holds
WINDOWS = {
    "recent": (0, RECENT_DAYS),
    "quality": (0, QUALITY_DAYS),
    "judged": (MQL_DAYS, QUALITY_DAYS),
    "base": (RECENT_DAYS, RECENT_DAYS + BASE_DAYS),
}


def _windows(age: int):
    return (name for name, (low, high) in WINDOWS.items() if low <= age < high)


def review(data: Data, market: str | None = None) -> list[dict]:
    """One entry per Meta campaign, with every ad that spent in the last four weeks."""
    spend = defaultdict(lambda: defaultdict(lambda: dict(cost=0.0, clicks=0, impressions=0)))
    first_day = {}
    for row in data.ads_daily:
        first_day[row["ad_id"]] = min(first_day.get(row["ad_id"], row["date"]), row["date"])
        for name in _windows((data.as_of - row["date"]).days):
            cell = spend[row["ad_id"]][name]
            for key in cell:
                cell[key] += row[key]
    leads = defaultdict(lambda: defaultdict(list))
    for lead in data.leads:
        if lead["ad_id"]:
            for name in _windows((data.as_of - lead["date"]).days):
                leads[lead["ad_id"]][name].append(lead)

    def qualified(found: list) -> int:
        return sum(
            x["lead_id"] in data.mql_at and (data.mql_at[x["lead_id"]] - x["date"]).days <= MQL_DAYS
            for x in found
        )

    def change(ad_id: str, value) -> float | None:
        now = value(spend[ad_id]["recent"], leads[ad_id]["recent"])
        before = value(spend[ad_id]["base"], leads[ad_id]["base"])
        return now / before - 1 if now is not None and before else None

    def click_through(cell: dict, _found: list) -> float | None:
        return cell["clicks"] / cell["impressions"] if cell["impressions"] else None

    def leads_per_euro(cell: dict, found: list) -> float | None:
        return len(found) / cell["cost"] if cell["cost"] else None

    campaigns = defaultdict(list)
    for ad_id, ad in data.ads.items():
        campaign = data.campaigns[ad["campaign_id"]]
        if spend[ad_id]["recent"]["cost"] <= 0 or (market and campaign["market"] != market):
            continue
        campaigns[ad["campaign_id"]].append(
            dict(
                ad_id=ad_id,
                format=ad["format"],
                angle=ad["angle"],
                days_running=(data.as_of - first_day[ad_id]).days + 1,
                recent_cost=spend[ad_id]["recent"]["cost"],
                cost=spend[ad_id]["quality"]["cost"],
                leads=len(leads[ad_id]["quality"]),
                free=sum(x["email_type"] == "free" for x in leads[ad_id]["quality"]),
                judged=len(leads[ad_id]["judged"]),
                qualified=qualified(leads[ad_id]["judged"]),
                judged_cost=spend[ad_id]["judged"]["cost"],
                click_through_change=change(ad_id, click_through),
                leads_per_euro_change=change(ad_id, leads_per_euro),
                base_leads=len(leads[ad_id]["base"]),
            )
        )
    out = []
    for campaign_id, ads in campaigns.items():
        keys = ("cost", "leads", "judged", "qualified", "judged_cost")
        total = {key: sum(a[key] for a in ads) for key in keys}
        for a in ads:
            # Each ad is set against the other ads of its campaign, itself left out.
            rest = {key: total[key] - a[key] for key in keys}
            a["rest"] = rest
            a["gap_by_luck"] = gap_by_luck(
                a["qualified"], a["judged"], rest["qualified"], rest["judged"]
            )
        out.append(
            dict(
                campaign_id=campaign_id,
                market=data.campaigns[campaign_id]["market"],
                delivery=_delivery(data, campaign_id),
                total=total,
                ads=sorted(ads, key=lambda a: -a["recent_cost"]),
            )
        )
    return sorted(out, key=lambda c: -c["total"]["cost"])


def _delivery(data: Data, campaign_id: str) -> dict | None:
    """Frequency and audience reached, as the platform gives them for the campaign."""
    week = monday(data.as_of + timedelta(days=1)) - timedelta(days=7)
    now = data.delivery.get((week, campaign_id))
    before = data.delivery.get((week - timedelta(days=BASE_DAYS), campaign_id))
    if not now or not now.get("frequency_7d"):
        return None
    return dict(
        frequency=float(now["frequency_7d"]),
        reached=float(now["audience_reached_share"]),
        frequency_before=float(before["frequency_7d"]) if before else None,
    )


def render(data: Data, market: str | None = None) -> str:
    if not data.ads or not data.ads_daily:
        return "No meta_ads.csv or meta_ads_daily.csv in the data folder: nothing to review."
    out = [
        f"# Meta ads, as of {data.as_of}",
        "",
        f'Everything is the last {QUALITY_DAYS} days unless it says otherwise. "Qualified" '
        f"is the share of leads that marketing qualified within {MQL_DAYS} days, counting "
        "only leads old enough to have had that time, and the cost of a qualified lead "
        'counts the spend of those same days. "The other ads" are the rest of the '
        'campaign with that ad left out. "Gap by luck" is the chance of a difference in '
        "qualified share at least this large between the ad and the other ads if their "
        "leads were really alike. Under 5%, luck alone would rarely give it, though with "
        "several ads in a campaign one of them can cross that line by chance. Above 20%, "
        f"these counts cannot tell them apart. The trend sets the last {RECENT_DAYS} days "
        f"against the {BASE_DAYS // 7} weeks before. Leads are the CRM's, by the ad "
        "recorded on the landing page.",
        "",
    ]
    for c in review(data, market):
        t = c["total"]
        out += [
            f"## {c['campaign_id']}",
            "",
            f"Market {c['market']}. The ads below: {eur(t['cost'])}, {t['leads']} leads, "
            f"{eur(t['cost'] / t['leads']) if t['leads'] else 'no leads'} per lead. "
            f"{pct(t['qualified'] / t['judged']) if t['judged'] else 'None'} of their leads "
            "qualified and a qualified lead cost "
            f"{eur(t['judged_cost'] / t['qualified']) if t['qualified'] else 'nothing yet'}."
            + _delivery_line(c["delivery"]),
            "",
        ]
        rows = []
        for a in c["ads"]:
            trend, rest = "", a["rest"]
            if a["leads_per_euro_change"] is not None:
                trend = f"{signed(a['leads_per_euro_change'])} (from {a['base_leads']} leads)"
            rows.append(
                [
                    a["ad_id"],
                    f"{a['format']}, {a['angle'].replace('_', ' ')}",
                    a["days_running"],
                    eur(a["recent_cost"]),
                    eur(a["cost"]),
                    a["leads"],
                    eur(a["cost"] / a["leads"]) if a["leads"] else "",
                    f"{pct(a['free'] / a['leads'])} of {a['leads']}" if a["leads"] else "",
                    f"{pct(a['qualified'] / a['judged'])} of {a['judged']}" if a["judged"] else "",
                    _per_qualified(a) if a["judged"] else "",
                    f"{pct(rest['qualified'] / rest['judged'])} of {rest['judged']}"
                    if rest["judged"]
                    else "",
                    _per_qualified(rest) if rest["judged"] else "",
                    "" if a["gap_by_luck"] is None else pct(a["gap_by_luck"]),
                    "" if a["click_through_change"] is None else signed(a["click_through_change"]),
                    trend,
                ]
            )
        out += table(
            [
                "Ad",
                "Format and angle",
                "Days running",
                f"Cost, last {RECENT_DAYS} days",
                "Cost",
                "Leads",
                "Cost per lead",
                "On free email",
                "Qualified",
                "Cost per qualified lead",
                "Qualified, the other ads",
                "Cost per qualified lead, the other ads",
                "Gap by luck",
                "Click-through, trend",
                "Leads per euro, trend",
            ],
            rows,
        )
    return "\n".join(out)


def _per_qualified(cell: dict) -> str:
    if cell["qualified"]:
        return eur(cell["judged_cost"] / cell["qualified"])
    return f"none in {eur(cell['judged_cost'])}"


def _delivery_line(d: dict | None) -> str:
    if not d:
        return ""
    before = f" ({d['frequency_before']:.1f} twelve weeks earlier)" if d["frequency_before"] else ""
    return (
        f" The platform gives the campaign a frequency of {d['frequency']:.1f} a week{before} "
        f"and {pct(d['reached'])} of its audience reached. It does not give them by ad."
    )


def main() -> None:
    args = arguments(__doc__.splitlines()[0]).parse_args()
    print(render(load(args.data, args.as_of), args.market))


if __name__ == "__main__":
    main()
