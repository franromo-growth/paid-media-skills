"""The reports against the planted answers. No model is involved here: these
check that the arithmetic puts what was planted where a reader can see it."""

import json
import subprocess
import sys
import unittest
from datetime import date

from paid_media import creatives, terms, weekly
from paid_media.data import DATA_DIR, ROOT, load, poisson_at_least, poisson_at_most, signed

TRUTH = json.loads((DATA_DIR / "ground_truth.json").read_text(encoding="utf-8"))


class Helpers(unittest.TestCase):
    def test_poisson_tails(self):
        self.assertAlmostEqual(poisson_at_most(0, 2.0), 0.1353, places=4)
        self.assertAlmostEqual(poisson_at_least(1, 2.0), 0.8647, places=4)
        self.assertEqual(poisson_at_least(0, 2.0), 1.0)

    def test_no_minus_zero(self):
        self.assertEqual(signed(-0.001), "+0%")

    def test_as_of_hides_the_future(self):
        data = load(as_of=date(2026, 3, 31))
        self.assertLessEqual(max(r["date"] for r in data.daily), date(2026, 3, 31))
        self.assertLessEqual(max(x["date"] for x in data.leads), date(2026, 3, 31))
        self.assertLessEqual(max(r["week"] for r in data.terms), date(2026, 3, 25))
        self.assertLessEqual(max(data.mql_at.values()), date(2026, 3, 31))


class SearchTerms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()
        cls.review = {c["campaign_id"]: c for c in terms.review(cls.data)}
        cls.truth = TRUTH["search_terms"]

    def test_every_search_campaign_is_reviewed(self):
        self.assertEqual(set(self.review), set(self.truth["wasted_share_of_listed_cost"]))

    def test_planted_growth_shows_in_the_share_of_clicks(self):
        new = self.truth["new_waste"]
        listed = self.review[new["campaign_id"]]["terms"]
        grown = [t for t in listed if self.truth["terms"][t["term"]]["category"] == new["category"]]
        self.assertGreaterEqual(len(grown), 3)
        now = sum(t["share"] for t in grown)
        before = sum(t["share_before"] for t in grown)
        self.assertGreater(now, 2 * before)

    def test_numbers_alone_do_not_find_the_waste(self):
        # The reason the reading is left to a model: most wasted terms are too
        # small for their missing leads to prove anything.
        wasted = [
            t
            for c in self.review.values()
            for t in c["terms"]
            if self.truth["terms"][t["term"]]["waste"]
        ]
        proven = [t for t in wasted if t["chance"] < 0.05]
        self.assertGreater(len(wasted), 100)
        self.assertLess(len(proven) / len(wasted), 0.1)

    def test_listed_terms_cover_part_of_the_spend(self):
        for c in self.review.values():
            self.assertGreater(c["listed_share"], 0.6)
            self.assertLess(c["listed_share"], 0.95)


class Weekly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()

    def moved(self, day):
        r = weekly.review(load(as_of=day))
        return {c["campaign_id"]: c for c in r["campaigns"] if c["moves"] or c["days"]}

    def test_week_is_the_last_full_one(self):
        self.assertEqual(weekly.last_full_week(date(2026, 6, 14)), date(2026, 6, 8))
        self.assertEqual(weekly.last_full_week(date(2026, 6, 13)), date(2026, 6, 1))

    def test_capped_budget_is_listed_by_its_days(self):
        moved = self.moved(date(2026, 6, 14))
        days = [d[0] for d in moved["fr_google_pmax"]["days"]]
        self.assertEqual(days, [date(2026, 6, d) for d in (8, 9, 10, 11)])

    def test_price_jump_is_listed_in_both_weeks(self):
        for day in (date(2026, 6, 21), date(2026, 6, 28)):
            moves = self.moved(day)["de_google_search_generic"]["moves"]
            self.assertEqual([m["measure"] for m in moves], ["Cost per click"])
            self.assertGreater(moves[0]["change"], 0.25)

    def test_a_week_with_nothing_lists_nothing(self):
        self.assertEqual(self.moved(date(2026, 6, 7)), {})
        self.assertIn("None of the 37 campaigns", weekly.render(load(as_of=date(2026, 6, 7))))

    def test_report_counts_its_own_usual_lines(self):
        usual = weekly.usual_lines(self.data, date(2026, 6, 22))
        self.assertIsNotNone(usual)
        self.assertGreater(usual, 0)

    def test_month_is_set_against_the_plan(self):
        month = weekly.review(load(as_of=date(2026, 6, 14)))["month"]
        self.assertEqual(len(month), 6)
        for m in month:
            self.assertAlmostEqual(m["elapsed"], 14 / 30)
            self.assertLess(abs(m["cost"] / (m["budget"] * m["elapsed"]) - 1), 0.1)


class Creatives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ads = {a["ad_id"]: a for c in creatives.review(load()) for a in c["ads"]}
        cls.campaigns = {c["campaign_id"]: c for c in creatives.review(load())}
        cls.planted = {
            kind: [k for k, v in TRUTH["meta_ads"]["ads"].items() if v["planted"] == kind]
            for kind in ("false_winner", "fatigued", "too_new")
        }

    def test_false_winners_are_cheap_and_weak(self):
        for ad_id in self.planted["false_winner"]:
            ad = self.ads[ad_id]
            total = self.campaigns[ad_id.rsplit("_", 1)[0]]["total"]
            self.assertLess(ad["cost"] / ad["leads"], total["cost"] / total["leads"])
            self.assertGreater(ad["free"] / ad["leads"], 0.5)
            self.assertLess(ad["qualified"] / ad["judged"], total["qualified"] / total["judged"])

    def test_fatigued_ads_lose_click_through(self):
        for ad_id in self.planted["fatigued"]:
            self.assertLess(self.ads[ad_id]["click_through_change"], -0.12)
        others = [
            a["click_through_change"]
            for k, a in self.ads.items()
            if k not in self.planted["fatigued"] and a["click_through_change"] is not None
        ]
        self.assertGreater(min(others), -0.08)

    def test_new_ads_have_nothing_to_judge(self):
        for ad_id in self.planted["too_new"]:
            ad = self.ads[ad_id]
            self.assertLessEqual(ad["days_running"], 21)
            self.assertIsNone(ad["click_through_change"])
            self.assertLess(ad["judged"], 3)


class Skills(unittest.TestCase):
    NAMES = ("search-term-review", "weekly-account-note", "meta-creative-review")

    def test_each_skill_is_read_only_and_runs(self):
        for name in self.NAMES:
            folder = ROOT / "skills" / name
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"name: {name}", text)
            self.assertIn("disallowed-tools: Write Edit NotebookEdit", text)
            self.assertLess(len(text.splitlines()), 500)
            out = subprocess.run(
                [sys.executable, str(folder / "scripts" / "report.py"), "--market", "ES"],
                capture_output=True,
                text=True,
                cwd="/",
                check=True,
            )
            self.assertTrue(out.stdout.startswith("# "))

    def test_reports_say_so_when_a_table_is_missing(self):
        data = load()
        data.terms, data.ads = [], {}
        self.assertIn("nothing to review", terms.render(data))
        self.assertIn("nothing to review", creatives.render(data))

    def test_plugin_manifest(self):
        manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(manifest["name"], "paid-media-skills")


if __name__ == "__main__":
    unittest.main()
