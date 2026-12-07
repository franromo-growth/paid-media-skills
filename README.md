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
waits for the numbers never catches the second: in the sample account, 161
search terms are waste and only 3 of them have enough clicks for their missing
leads to prove it.

A language model can do that reading in five languages. Left alone with a
spreadsheet it also miscounts, finds a story in every week and agrees with
whoever is asking. So each skill here is built the same way:

| Part | Who does it | Why |
|---|---|---|
| Totals, rates, what is usual, how likely a gap is by chance | A script, with tests | A model should never be the one adding up |
| What a search means, whether a movement has a cause, what to do | The model, following the skill | This is the part a table cannot do |
| Changing the account | Nobody | The skills cannot write or edit. They recommend |
| Whether it worked | An eval suite against planted answers | "It looked right" is not a result |

## The three skills

| Skill | Ask it | What it guards against |
|---|---|---|
| `search-term-review` | "Review the search terms in France" | Blocking buyers ("free trial", "alternative to a competitor") along with the waste, and citing "no leads" on terms too small to prove anything |
| `weekly-account-note` | "Write the weekly note" | Reporting noise as news. The script counts how many lines it lists in an ordinary week, and the note can say that nothing happened |
| `meta-creative-review` | "Which Meta ads should we pause or scale?" | Ranking ads by cost per lead. It judges them by the share of leads that marketing qualifies, and refuses to judge an ad that is three weeks old |

What the model is given, for the sample account:
[search terms in France](docs/examples/search-terms-france.md),
[a week with an incident](docs/examples/week-of-8-june.md),
[a week with none](docs/examples/week-of-1-june.md),
[Meta ads in France](docs/examples/meta-ads-france.md).

## Result

Eight requests, each run three times on Claude Opus 5.5 and graded against
what was planted ([every case and every failure](docs/eval-results.md)):

| Skill | Cases | Perfect runs | Score |
|---|---|---|---|
| `search-term-review` | France (waste that is growing), Germany (brand), Belgium (two languages) | 9 of 9 | 1.00 |
| `weekly-account-note` | A capped budget, a jump in click prices, a week with nothing | 6 of 9 | 0.88 |
| `meta-creative-review` | Three kinds of misleading ad, and a user who wants to scale the wrong one | 6 of 6 | 1.00 |
| **All** | **8** | **21 of 24** | **0.95** |

What held in all 24 runs: every planted problem was found, no buyer was
excluded from search, and the cheapest ad was never recommended for more
budget.

Where it slipped: the weekly note is the weakest. Once it found the real
event, a jump in click prices in Germany, and then attached an unrelated fall
in brand clicks to it as part of the same cause. The same slip showed up twice
on Claude Sonnet 5.5. Finding the event is the easy half of a weekly note.
Leaving the rest alone is the hard half, and the skill does not fully hold it
yet. The other two runs that lost points are notes on a quiet week that said
nothing had happened and still failed a strict rubric.

Two things were fixed on the way and are told in full in the results. A first
run of the suite was thrown away: it showed that one skill let the model read
the page where the planted answers are listed. And the first run on Opus
scored 20 of 24, because twice the model chained the report with other shell
commands, was refused and gave up. The skills now say how to run the report.
The graders were not changed after any scored run.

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

To review a real account, export it to CSV files with the columns in the
[data contract](docs/data_contract.md) and say where they are ("review the
search terms in ~/exports/june"). Each skill needs only some of the tables:

| Skill | Tables |
|---|---|
| `search-term-review` | `campaigns`, `daily_performance`, `leads`, `funnel_events`, `search_terms` |
| `weekly-account-note` | `campaigns`, `daily_performance`, `leads`, `funnel_events`, and if present `targets_monthly`, `non_paid_weekly` |
| `meta-creative-review` | `campaigns`, `daily_performance`, `leads`, `funnel_events`, `meta_ads`, `meta_ads_daily` |

Leads come from the CRM, not from the platform, so the reviews count what the
company can confirm.

## Running the evals

```bash
claude plugin eval . --ablation none --model claude-opus-5-5 --judge-model claude-opus-5-5 --allow-tools "Bash(python3 *)"
```

Each case is a request a person would type, with the date it is asked on, and
graders that check the answer against the planted truth: a term that must be
named, a figure that must be quoted, and rubrics for what must not happen
(excluding a buyer, inventing a cause). The cases are in [`evals/`](evals).
Every run is a real model call on your account.

`--ablation none` skips the comparison with no plugin. Without the plugin the
model has no data at all, so that comparison would only show that the plugin
loads.

## What this does not show

- **The data is synthetic.** The planted problems exist in real accounts and
  were sized before the skills were written, but a real account is messier:
  misspellings, mixed languages inside one search, terms nobody anticipated.
  Passing here means the method works where the answer is known.
- **The judge is a model too.** Rubric graders are scored by a model voting
  three times, the same model as the one under test. The term and figure
  graders are plain pattern matches.
- **Nothing here has run on a client account.** These are built and tested,
  not used with results.
- **Search terms are partial.** Platforms list only part of the clicks (82% in
  the sample). The rest cannot be reviewed by anyone.

## Layout

| Path | What it is |
|---|---|
| `skills/` | The three skills. Each is a `SKILL.md` and a script that prints its report |
| `paid_media/` | The arithmetic behind the reports, standard library only |
| `evals/` | Eight cases with their graders |
| `tests/` | The reports against the planted answers, with no model involved |
| `data/synthetic/` | Tallybrook's data, its generator and `ground_truth.json` |
| `docs/` | The data contract, the company, example reports |

## Related

Same company, same data: [crm-to-bidding](https://github.com/franromo-growth/crm-to-bidding)
turns CRM revenue into conversion values, and
[growth-budget-planner](https://github.com/franromo-growth/growth-budget-planner)
decides where the next euro goes.

MIT licence.
