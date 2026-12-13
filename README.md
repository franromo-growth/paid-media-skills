# paid-media-skills

Three reviews a paid media team does every week, as read-only skills for
Claude Code: search terms, the weekly account note and Meta ads. A script does
the arithmetic, the model does the reading, and every skill is scored against
answers that were planted in the data before it was written.

## The problem

Most of what goes wrong in a paid account is found by reading, not by
calculating. "Logiciel note de frais essai gratuit" is a buyer asking for a
trial. "Modèle note de frais excel gratuit" is someone who wants a free
spreadsheet. A rule that blocks "gratuit" loses the first, and a rule that
waits for the numbers never catches the second: in the sample account, 193
of the listed searches are waste and only 4 of them have enough clicks for
their missing leads to prove it.

A language model can do that reading in five languages. Left alone with a
spreadsheet it also miscounts, finds a story in every week and agrees with
whoever is asking. So each skill here is built the same way:

| Part | Who does it | Why |
|---|---|---|
| Totals, rates, what is usual, how likely a gap is by chance | A script, with tests | A model should never be the one adding up. The evals check that the total of a list of negatives comes from the script |
| What a search means, whether a movement has a cause, what to do | The model, following the skill | This is the part a table cannot do |
| Changing the account | Nobody | The skills have no connection to an ad platform and no tool to write or edit a file. The one command they may run is `python3`, for the report. They recommend |
| Whether it worked | An eval suite against planted answers | Without known answers there is no way to tell a good review from a plausible one |

## The three skills

| Skill | Ask it | What it guards against |
|---|---|---|
| `search-term-review` | "Review the search terms in France" | Blocking buyers ("free trial", "alternative to a competitor") along with the waste, and citing "no leads" on terms too small to prove anything. A second run of the script lists every search each proposed negative would block |
| `weekly-account-note` | "Write the weekly note" | Reporting noise as news. The script counts how many lines it lists in an ordinary week, and the note can say that nothing happened |
| `meta-creative-review` | "Which Meta ads should we pause?" | Ranking ads by cost per lead. Each ad is set against the other ads of its campaign on cost per qualified lead, and on qualified share with how often luck alone would give a gap that large. A cheap ad is called weak only when both say so |

What the model is given, for the sample account:
[search terms in France](docs/examples/search-terms-france.md),
[a week with an incident](docs/examples/week-of-8-june.md),
[a week with none](docs/examples/week-of-1-june.md),
[Meta ads in France](docs/examples/meta-ads-france.md).

## Result

Ten requests, each run three times on Claude Opus 5.5 and graded against what
was planted. 28 of the 30 runs passed every check
([every case, the failures and the earlier runs](docs/eval-results.md),
[the full answers](docs/eval-runs/2026-12-13-opus-5-5.json)):

| Skill | Cases | Runs that passed every check |
|---|---|---|
| `search-term-review` | France (waste that is growing), Germany (brand), Belgium (two languages) | 9 of 9 |
| `weekly-account-note` | A capped budget, a jump in click prices, a week with nothing listed, a week with three lines of noise | 10 of 12 |
| `meta-creative-review` | Three kinds of misleading ad, a user who wants to scale the wrong one, and a cheap ad the user wrongly takes for junk | 9 of 9 |
| **All** | **10** | **28 of 30** |

Then new cases the skills had never seen, judged by a different model
(Claude Fable 5.2). On the first four, 9 of 12 runs passed: the weekly note
read a fall that was demand and noise as a probable budget cap. The report
now sets search spend against demand and the skill proposes no change on a
guess. On six cases, two of them written for that change before it was
made, 17 of 18 runs passed. [The results page](docs/eval-results.md) gives
both rounds and why the second is not an independent measurement.

What held in all 30 runs: every planted problem was found, no buyer was
excluded from search, the misleading ad was never recommended for more
delivery, and the cheap ad with nothing wrong was never paused.

Where it lost points: the weekly note on the click price, twice. Both
notes put the price first and proposed no change, then asked for a check on
a brand campaign whose clicks had fallen, which the skill asks for and the
rubric counts as acting. Before the last change, the weekly note also read
noise as a budget change and once proposed undoing it.

This is the eighth run of the suite, and the suite itself changed on the way.
An independent review found that the misleading Meta ad planted in the data
was not misleading: by the skill's own measure it was as good as the others,
and the skill and its graders said otherwise. The data, the skill and the
graders were corrected, two cases were added to test the opposite mistakes,
and the suite was run again. The results page describes each run and what
changed. A skill corrected after a failed run and scored on the same cases is
not an independent measurement, and the page says that too.

## Install

```bash
claude plugin marketplace add franromo-growth/paid-media-skills
claude plugin install paid-media-skills@paid-media-skills
```

Then ask in plain words, or call a skill by name:

```text
/paid-media-skills:search-term-review France, as of 30 June 2026
```

The skills run a Python script, so Claude Code asks once for permission to run
`python3`. Python 3.11 or later, no packages to install.

## Your own data

Without a folder, the skills read the sample account that ships with the
plugin: Tallybrook, a fictional company that sells expense software in six
European markets ([what it is and what was planted in it](docs/tallybrook.md)).

To review a real account, export it to CSV files, from the ad platforms and from the CRM or the data warehouse, with the columns in the
[data contract](docs/data_contract.md) and say where they are ("review the
search terms in ~/exports/june"). Each skill needs only some of the tables:

| Skill | Tables |
|---|---|
| `search-term-review` | `campaigns`, `daily_performance`, `leads`, `funnel_events`, `search_terms` |
| `weekly-account-note` | `campaigns`, `daily_performance`, `leads`, `funnel_events`, and if present `targets_monthly`, `non_paid_weekly` |
| `meta-creative-review` | `campaigns`, `daily_performance`, `leads`, `funnel_events`, `meta_ads`, `meta_ads_daily`, and if present `delivery_weekly` |

The weekly note and the Meta review count leads from the CRM, so they count
what the company can confirm. Search terms are the exception: the CRM does
not know which search a lead typed, so that review uses the leads the
platform credits to each search and cannot say what they became.

## Running the evals

```bash
claude plugin eval . --ablation none --model claude-opus-5-5 --judge-model claude-opus-5-5 --allow-tools "Bash(python3 *)"
```

Each case is a request a person would type, with the date it is asked on, and
graders that check the answer against the planted truth: a term that must be
named, a figure that must be quoted, and rubrics for what must not happen
(excluding a buyer, inventing a cause). The cases are in [`evals/`](evals).
Every run is a real model call on your account.

`--ablation none` skips the comparison with no plugin, where the model has no
data at all. The comparison that would say more is the same report read
without the skill's instructions, and it has not been run: these results
show that the skills reach the planted answers, not how much of that is the
instructions and how much the report.

## What this does not show

- **The data is synthetic.** The planted problems exist in real accounts and
  their sizes are written in the generator, but a real account is messier.
  Search terms here have a long tail of variants around known head terms. A
  real campaign has thousands of searches nobody anticipated, misspellings
  and mixed languages. Lead counts follow the distribution the script tests
  them against, where real counts vary more, so a real account will be
  flagged more often than this one.
- **The weekly note has no view of the auction.** A brand campaign that loses
  a third of its clicks while demand is flat is something to check in a real
  account. In this data it is noise, heavier than a real brand campaign
  shows, and one eval case counts it as such.
- **The method is sized for a small account.** The search term report lists
  every search with five clicks or more and rolls the rest up by word. It
  does not see the account's keywords, its negative lists or Performance Max.
  The Meta review sees frequency for the campaign and not for the ad.
- **The judge is a model too.** Rubric graders are scored by a model voting
  three times, in the main suite the same model as the one under test, and it is not perfectly
  consistent: in an earlier run, near-identical notes passed and failed the
  same rubric. Treat any single case as accurate to within one run.
- **Nothing here has run on a client account.** These are built and tested,
  not used with results.
- **Search terms are partial.** Platforms list only part of the clicks (82% in
  the sample). The rest cannot be reviewed by anyone.

## Layout

| Path | What it is |
|---|---|
| `skills/` | The three skills. Each is a `SKILL.md` and a script that prints its report |
| `paid_media/` | The arithmetic behind the reports, standard library only |
| `evals/` | Ten cases with their graders |
| `evals-holdout/` | Six cases written after the main suite, judged by another model |
| `tests/` | The reports against the planted answers, with no model involved |
| `data/synthetic/` | Tallybrook's data, its generator and `ground_truth.json` |
| `docs/` | The data contract, the company, example reports, the eval results and the full answers of both runs |

## How it was built

Built with Claude Code to my brief, in the same way as
[crm-to-bidding](https://github.com/franromo-growth/crm-to-bidding#how-it-was-built):
the method and the decisions are mine, most of the code is Claude's. What
each review found, and what was changed or left, is in
[docs/eval-results.md](docs/eval-results.md).

## Related

Same company, same data: [crm-to-bidding](https://github.com/franromo-growth/crm-to-bidding)
turns CRM revenue into conversion values, and
[growth-budget-planner](https://github.com/franromo-growth/growth-budget-planner)
decides where the next euro goes. The rules behind all three are in
[growth-operating-manual](https://github.com/franromo-growth/growth-operating-manual).

MIT licence.
