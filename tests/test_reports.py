"""The reports against the planted answers. No model is involved here: these
check that the arithmetic puts what was planted where a reader can see it."""

import json
import subprocess
import sys
import unittest
from datetime import date

from paid_media import creatives, terms, weekly
from paid_media.data import (
    DATA_DIR,
    ROOT,
    gap_by_luck,
    load,
    poisson_at_least,
    poisson_at_most,
    signed,
)

TRUTH = json.loads((DATA_DIR / "ground_truth.json").read_text(encoding="utf-8"))


class Helpers(unittest.TestCase):
    def test_poisson_tails(self):
        self.assertAlmostEqual(poisson_at_most(0, 2.0), 0.1353, places=4)
        self.assertAlmostEqual(poisson_at_least(1, 2.0), 0.8647, places=4)
        self.assertEqual(poisson_at_least(0, 2.0), 1.0)

    def test_poisson_holds_for_a_large_account(self):
        # exp(-mean) alone is zero from a mean of about 745.
        self.assertAlmostEqual(poisson_at_most(2000, 2000.0), 0.506, places=3)
        self.assertAlmostEqual(poisson_at_least(2000, 2000.0), 0.503, places=3)
        self.assertLess(poisson_at_most(1800, 2000.0), 1e-5)
        self.assertLess(poisson_at_least(2200, 2000.0), 1e-5)
        self.assertAlmostEqual(poisson_at_least(11, 3.5), 0.00102, places=5)
        self.assertEqual(poisson_at_least(1, 0.0), 0.0)

    def test_gap_by_luck_is_the_exact_test(self):
        self.assertAlmostEqual(gap_by_luck(7, 34, 11, 26), 0.0912, places=4)
        self.assertAlmostEqual(gap_by_luck(4, 33, 2, 12), 0.6503, places=4)
        self.assertAlmostEqual(gap_by_luck(3, 10, 3, 10), 1.0)
        self.assertIsNone(gap_by_luck(0, 0, 3, 10))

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
        proven = [t for t in wasted if t["chance"] is not None and t["chance"] < 0.05]
        self.assertGreater(len(wasted), 100)
        self.assertLess(len(proven) / len(wasted), 0.1)

    def test_listed_terms_cover_the_planted_share_of_the_spend(self):
        # The same weeks on both sides, whatever day of the week the review runs.
        for day in (date(2026, 6, 28), date(2026, 6, 30), date(2026, 6, 24)):
            for c in terms.review(load(as_of=day)):
                self.assertAlmostEqual(
                    c["listed_share"], self.truth["listed_share_of_clicks"], delta=0.01
                )

    def test_window_is_thirteen_full_weeks(self):
        for day in (date(2026, 6, 28), date(2026, 6, 30)):
            start, end = terms.window(day)
            self.assertEqual((start, end), (date(2026, 3, 30), date(2026, 6, 28)))
            weeks = {r["week"] for r in load(as_of=day).terms if start <= r["week"] <= end}
            self.assertEqual(len(weeks), 13)

    def test_a_term_that_beats_its_expected_leads_has_no_shortfall(self):
        for c in self.review.values():
            for t in c["terms"]:
                self.assertEqual(t["chance"] is None, t["leads"] >= t["expected"], t["term"])

    def test_long_tail_is_rolled_up_by_word(self):
        new = self.truth["new_waste"]
        c = self.review[new["campaign_id"]]
        small = [t for t in c["terms"] if t["clicks"] < terms.FLOOR]
        self.assertGreater(len(small), 50)
        text = terms.render(self.data, "FR")
        self.assertIn(f"{len(small)} more searches had fewer than", text)
        for t in small[:20]:
            self.assertNotIn(f"| {t['term']} |", text)
        # The planted growth shows on the word its searches share.
        word = next(w for w in c["words"] if w["word"] == "modèle")
        self.assertGreater(word["share"], 2 * word["share_before"])

    def test_negatives_match_as_the_platform_does(self):
        self.assertTrue(terms.blocks("offre emploi", "offre emploi comptable paris"))
        self.assertFalse(terms.blocks("offre emploi", "emploi offre comptable"))
        self.assertFalse(terms.blocks("modèle", "modèles note de frais"))
        self.assertTrue(terms.blocks("[tallybrook app]", "tallybrook app"))
        self.assertFalse(terms.blocks("[tallybrook app]", "tallybrook app login"))
        self.assertTrue(terms.blocks("broad:modèle gratuit", "gratuit modèle note de frais"))
        self.assertFalse(terms.blocks("broad:modèle gratuit", "modèle note de frais"))

    def test_negatives_are_added_up_once_and_show_what_they_block(self):
        c = self.review["fr_google_search_generic"]
        hit = {t["term"]: t for t in c["terms"] if terms.blocks("gratuit", t["term"])} | {
            t["term"]: t for t in c["terms"] if terms.blocks("modèle", t["term"])
        }
        text = terms.render_negatives(self.data, ["gratuit", "modèle"], "FR", terms.WEEKS)
        cost = sum(t["cost"] for t in hit.values())
        self.assertIn(f"Together, counting each search once: {len(hit)} searches", text)
        self.assertIn(f"€{cost:,.0f}", text)
        # "gratuit" blocks the free trial too, and the report names it.
        self.assertIn("essai gratuit", text)
        self.assertIn("None of them matches", terms.render_negatives(self.data, ["zzz"], "FR", 13))

    def test_a_campaign_with_rows_and_no_clicks_does_not_break_it(self):
        data = load()
        for row in data.terms:
            if row["campaign_id"] == "nl_google_search_brand":
                row["clicks"] = 0
        self.assertNotIn("nl_google_search_brand", {c["campaign_id"] for c in terms.review(data)})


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
        text = weekly.render(load(as_of=date(2026, 6, 7)))
        self.assertIn("None of the 37 campaigns", text)
        self.assertIn("listed under 0.5%", text)
        # Early in the month the line for spend is wider, and nobody is off.
        self.assertIn("Spend within 20% of the budget to date", text)
        self.assertNotIn("(off)", text)

    def test_listed_campaigns_come_with_their_euros(self):
        text = weekly.render(load(as_of=date(2026, 6, 21)))
        self.assertIn("- de_google_search_generic: €1,469 spent against a usual €1,195", text)
        self.assertIn("At the usual price its clicks would have cost €389 less.", text)

    def test_search_spend_is_set_against_demand(self):
        # August: Belgian generic search spends half, and demand explains it.
        text = weekly.render(load(as_of=date(2025, 8, 11)))
        line = next(x for x in text.splitlines() if x.startswith("- be_google_search_generic"))
        self.assertIn("BE demand moved -19%", line)
        self.assertIn("inside the usual range once demand is counted", line)
        # Performance Max is not search: its budget is set, not driven by searches.
        text = weekly.render(load(as_of=date(2026, 6, 14)))
        line = next(x for x in text.splitlines() if x.startswith("- fr_google_pmax"))
        self.assertNotIn("demand", line)
        # May: French generic search falls far more than demand explains.
        text = weekly.render(load(as_of=date(2026, 5, 18)))
        line = next(x for x in text.splitlines() if x.startswith("- fr_google_search_generic"))
        self.assertIn("spreads away even once demand is counted", line)

    def test_a_campaign_with_no_usual_leads_is_not_listed_for_one_lead(self):
        data = load(as_of=date(2026, 6, 21))
        week = weekly.last_full_week(data.as_of)
        data.leads = [
            x for x in data.leads if x["campaign_id"] != "nl_linkedin" or x["date"] >= week
        ]
        review = weekly.review(data)
        nl = next(c for c in review["campaigns"] if c["campaign_id"] == "nl_linkedin")
        self.assertEqual(nl["usual_leads"], 0)
        self.assertEqual([m for m in nl["moves"] if m["measure"] == "Leads"], [])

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

    def test_false_winners_cost_more_per_qualified_lead_than_the_other_ads(self):
        # The point of the plant: cheap by the lead, dear by the qualified lead,
        # against the other ads of the campaign with the ad itself left out.
        for ad_id in self.planted["false_winner"]:
            ad, rest = self.ads[ad_id], self.ads[ad_id]["rest"]
            self.assertLess(ad["cost"] / ad["leads"], rest["cost"] / rest["leads"])
            theirs = rest["judged_cost"] / rest["qualified"]
            ours = ad["judged_cost"] / ad["qualified"] if ad["qualified"] else float("inf")
            self.assertGreater(ours, 1.5 * theirs, ad_id)
            self.assertLess(ad["gap_by_luck"], 0.06, ad_id)

    def test_most_ads_cannot_be_told_apart_on_quality(self):
        ordinary = [
            a
            for k, a in self.ads.items()
            if TRUTH["meta_ads"]["ads"][k]["planted"] is None and a["gap_by_luck"] is not None
        ]
        unclear = [a for a in ordinary if a["gap_by_luck"] > 0.2]
        self.assertGreater(len(unclear) / len(ordinary), 0.6)

    def test_campaign_frequency_is_shown(self):
        text = creatives.render(load(), "ES")
        self.assertIn("frequency of 3.7 a week", text)
        self.assertIn("It does not give them by ad.", text)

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
