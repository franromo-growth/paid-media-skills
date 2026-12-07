"""Read the contract's CSV files as they stood on a given day.

Every review is run "as of" a date and sees only what existed then, so it can
be run on the past and checked against what happened next.
"""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "synthetic"


def read(folder: Path, name: str) -> list[dict]:
    path = folder / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def monday(day: date) -> date:
    return day - timedelta(days=day.weekday())


@dataclass
class Data:
    as_of: date
    campaigns: dict  # campaign_id -> row
    daily: list  # date, campaign_id, impressions, clicks, cost
    leads: list  # date, market, campaign_id, ad_id, click_id, email_type, lead_id
    mql_at: dict  # lead_id -> date it became an MQL
    terms: list = field(default_factory=list)
    ads: dict = field(default_factory=dict)
    ads_daily: list = field(default_factory=list)
    targets: dict = field(default_factory=dict)  # (month, market) -> budget, leads
    demand: dict = field(default_factory=dict)  # (week, market) -> organic brand clicks
    missing: list = field(default_factory=list)


def load(folder: Path = DATA_DIR, as_of: date | None = None) -> Data:
    folder = Path(folder)
    daily = [
        dict(
            date=date.fromisoformat(r["date"]),
            campaign_id=r["campaign_id"],
            impressions=int(r["impressions"]),
            clicks=int(r["clicks"]),
            cost=float(r["cost_eur"]),
        )
        for r in read(folder, "daily_performance.csv")
    ]
    if not daily:
        raise SystemExit(f"No daily_performance.csv in {folder}")
    as_of = as_of or max(r["date"] for r in daily)
    end = datetime.combine(as_of, datetime.max.time())

    def when(stamp: str) -> datetime:
        return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")

    leads = [
        dict(
            lead_id=r["lead_id"],
            date=when(r["created_at"]).date(),
            market=r["market"],
            campaign_id=r["campaign_id"],
            ad_id=r.get("ad_id", ""),
            click_id=bool(r["click_id"]),
            email_type=r["email_type"],
        )
        for r in read(folder, "leads.csv")
        if when(r["created_at"]) <= end
    ]
    mql_at = {
        r["lead_id"]: when(r["occurred_at"]).date()
        for r in read(folder, "funnel_events.csv")
        if r["stage"] == "mql" and when(r["occurred_at"]) <= end
    }
    data = Data(
        as_of=as_of,
        campaigns={r["campaign_id"]: r for r in read(folder, "campaigns.csv")},
        daily=[r for r in daily if r["date"] <= as_of],
        leads=leads,
        mql_at=mql_at,
    )
    # A week or a month counts once it has started; its rows are what was known.
    data.terms = [
        dict(
            week=date.fromisoformat(r["week_start"]),
            campaign_id=r["campaign_id"],
            term=r["search_term"],
            impressions=int(r["impressions"]),
            clicks=int(r["clicks"]),
            cost=float(r["cost_eur"]),
            leads=int(r["leads"]),
        )
        for r in read(folder, "search_terms.csv")
        if date.fromisoformat(r["week_start"]) + timedelta(days=6) <= as_of
    ]
    data.ads = {r["ad_id"]: r for r in read(folder, "meta_ads.csv")}
    data.ads_daily = [
        dict(
            date=date.fromisoformat(r["date"]),
            ad_id=r["ad_id"],
            impressions=int(r["impressions"]),
            clicks=int(r["clicks"]),
            cost=float(r["cost_eur"]),
        )
        for r in read(folder, "meta_ads_daily.csv")
        if date.fromisoformat(r["date"]) <= as_of
    ]
    data.targets = {
        (r["month"], r["market"]): (float(r["budget_eur"]), int(r["target_leads"]))
        for r in read(folder, "targets_monthly.csv")
    }
    data.demand = {
        (date.fromisoformat(r["week_start"]), r["market"]): int(r["organic_brand_clicks"])
        for r in read(folder, "non_paid_weekly.csv")
        if date.fromisoformat(r["week_start"]) + timedelta(days=6) <= as_of
    }
    for name, value in (
        ("search_terms.csv", data.terms),
        ("meta_ads.csv", data.ads),
        ("meta_ads_daily.csv", data.ads_daily),
        ("targets_monthly.csv", data.targets),
        ("non_paid_weekly.csv", data.demand),
    ):
        if not value:
            data.missing.append(name)
    return data


def arguments(description: str) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--data", type=Path, default=DATA_DIR, help="folder with the CSV files")
    parser.add_argument("--as-of", type=date.fromisoformat, help="run as if on this day")
    parser.add_argument("--market", help="one market only, such as FR")
    return parser


def poisson_at_most(k: int, mean: float) -> float:
    """Chance of k or fewer events when `mean` are expected."""
    if mean <= 0:
        return 1.0
    term = total = math.exp(-mean)
    for i in range(1, k + 1):
        term *= mean / i
        total += term
    return min(total, 1.0)


def poisson_at_least(k: int, mean: float) -> float:
    return 1.0 if k <= 0 else max(0.0, 1.0 - poisson_at_most(k - 1, mean))


def eur(amount: float, digits: int = 0) -> str:
    return f"{'-' if amount < 0 else ''}€{abs(amount):,.{digits}f}"


def pct(share: float, digits: int = 0) -> str:
    return f"{100 * share:.{digits}f}%"


def signed(share: float) -> str:
    return f"{round(100 * share) + 0:+d}%"


def table(header: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return out + [""]
