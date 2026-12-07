"""Each Meta ad, judged on what its leads become and not only on what they cost.

An account of this size gives an ad a handful of leads a month, so everything
is read over thirteen weeks: what the ad cost, what its leads cost, how many
are on a company address and how many marketing went on to qualify. An ad can
win on cost and lose on what its leads become. The trend sets the last four
weeks against the twelve before.
"""

from __future__ import annotations

from collections import defaultdict

from .data import Data, arguments, eur, load, pct, signed, table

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
        out.append(
            dict(
                campaign_id=campaign_id,
                market=data.campaigns[campaign_id]["market"],
                total={key: sum(a[key] for a in ads) for key in keys},
                ads=sorted(ads, key=lambda a: -a["recent_cost"]),
            )
        )
    return sorted(out, key=lambda c: -c["total"]["cost"])


def render(data: Data, market: str | None = None) -> str:
    if not data.ads or not data.ads_daily:
        return "No meta_ads.csv or meta_ads_daily.csv in the data folder: nothing to review."
    out = [
        f"# Meta ads, as of {data.as_of}",
        "",
        f'Everything is the last {QUALITY_DAYS} days unless it says otherwise. "Qualified" '
        f"is the share of leads that marketing qualified within {MQL_DAYS} days, counting "
        "only leads old enough to have had that time, and the cost of a qualified lead "
        f"counts the spend of those same days. The trend sets the last {RECENT_DAYS} days "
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
            f"{eur(t['judged_cost'] / t['qualified']) if t['qualified'] else 'nothing yet'}.",
            "",
        ]
        rows = []
        for a in c["ads"]:
            trend = ""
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
                    eur(a["judged_cost"] / a["qualified"]) if a["qualified"] else "",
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
                "Click-through, trend",
                "Leads per euro, trend",
            ],
            rows,
        )
    return "\n".join(out)


def main() -> None:
    args = arguments(__doc__.splitlines()[0]).parse_args()
    print(render(load(args.data, args.as_of), args.market))


if __name__ == "__main__":
    main()
