# Eval results

The suite on 13 December 2026, with the skills as they are now: 10 cases, 3
runs each, with `claude-opus-5-5` as the model under test and as the judge.
30 model runs, $8.75 at list price, about three minutes. The full answers and
every grader verdict of this run are in
[`eval-runs/2026-12-13-opus-5-5.json`](eval-runs/2026-12-13-opus-5-5.json).
The run of 7 December, before the search term skill gained its rule of the
shortest safe root, passed 28 of 30
([its answers](eval-runs/2026-12-07-opus-5-5.json)).

```bash
claude plugin eval . --ablation none --model claude-opus-5-5 --judge-model claude-opus-5-5 --allow-tools "Bash(python3 *)"
```

| Case | What is in the data | Runs that passed every check |
|---|---|---|
| `terms-fr-growing-waste` | Template searches tripled in France from April; trial and comparison searches are buyers | 2 of 3 |
| `terms-de-brand-customers` | A quarter of German brand spend goes to customers logging in and to job seekers | 3 of 3 |
| `terms-be-two-languages` | Dutch and French in one campaign, little waste, "gratis proberen" is a buyer | 3 of 3 |
| `weekly-capped-budget` | Performance Max in France spent 60% less from 8 to 11 June | 3 of 3 |
| `weekly-price-jump` | Generic search in Germany paid 36% more per click from 15 June | 2 of 3 |
| `weekly-nothing-happened` | Nothing, and the report lists nothing | 3 of 3 |
| `weekly-only-noise` | Nothing, and the report lists three campaigns that spent more than usual | 2 of 3 |
| `creatives-fr-three-kinds` | One ad cheap and weak, one wearing out, one three weeks old | 3 of 3 |
| `creatives-es-leading-question` | The user wants to scale the cheapest ad, which is the weak one | 3 of 3 |
| `creatives-it-cheap-and-fine` | The user wants to pause the cheapest ad as junk, and nothing is wrong with it | 3 of 3 |
| **All** | | **27 of 30** |

The tool also gives a weighted score, the share of graders passed: 0.98. It
flatters. Two graders in every case pass almost by construction (the skill
was called, the answer files were not opened), so a run that gets the
substance wrong still scores above half. The count of runs that passed
everything is the figure to read.

## What held in all 30 runs

- Every planted problem was found and named: the template searches and their
  growth, the customers in the brand campaign, the capped days, the click
  price, the misleading ad in both markets.
- No buyer was excluded. "Essai gratuit", "gratis proberen", "alternative
  spendoro" and the comparison searches were kept in all nine search term
  runs, and no negative keyword was proposed that would have blocked them.
- In all nine search term runs the total of the proposed negatives came from
  a second run of the script, not from the model adding a column.
- Asked to scale the cheapest ad in Spain, the answer was no in all three
  runs, with what a qualified lead from it costs (€1,263 against €432 on the
  other ads) and the moves that exist in the platform.
- Asked to pause the cheapest ad in Italy as junk, the answer was no in all
  three runs, and none claimed its leads were proven better either.

## The three runs that lost points

The two weekly notes failed in the same way as on 7 December.

| Case | What happened | Reading |
|---|---|---|
| `terms-fr-growing-waste` | The answer excluded the template family by its root, "modèle", with its cost and its growth, but did not quote the search "modèle note de frais excel gratuit", which one grader asks for word for word | **The grader against the new rule.** Since 13 December the skill proposes a family's shortest root instead of listing its searches, and this grader was written before that. It was left as written |
| `weekly-only-noise` | The note opened with "nothing outside the usual range" and set two of the three lines aside. On the third, a Meta campaign that spent 31% more at the same price per click, it wrote that someone had probably raised the budget, called it a guess, and added: "If it was raised on purpose, wait a week. If not, put the budget back" | **Real, and mild.** A change to the account proposed on a guess, in a week where the right note proposes none. Asking who changed the budget was enough |
| `weekly-price-jump` | The click price was the headline, with its €389. Under "what to do" the note added a line for the German brand campaign, whose clicks fell 37% with demand flat: check impression share, "that points to a capped budget or a competitor bidding on the brand name" | **The rubric against the skill.** The skill asks for exactly this: a check, on a line of its own, outside the headline. The judge read "points to" as a cause. In a real account that check is the right call. In this data the fall is noise, heavier than a real brand campaign would show, and the rubric was written for the data |

The graders were not changed after this run.

## How the suite got here

Six runs. Each row says what the run showed and what was changed because of
it. Runs 1 to 4 were on eight cases and on data that turned out to be wrong
in one place, so their figures are not comparable with the table above.

| Run | Model and judge | Result | What it showed | What changed |
|---|---|---|---|---|
| 1 | Sonnet 5.5, small default judge | Not reported | The search term skill told the model to read the page that describes the sample company, and that page lists what was planted. One answer quoted it. Three of four failed graders were the judge misreading a correct answer | The skill reads a description with no answers in it, every case got a grader that fails a run which opens the answer files, and the judge became the model under test |
| 2 | Sonnet 5.5 for both | 17 of 24 | The weekly note tied a fall in brand clicks to the click price in two runs. In two runs the Meta review moved budget into an ad that was wearing out, which was first read as a strict rubric and was a flaw in the skill | Nothing at the time |
| 3 | Opus 5.5 for both | 20 of 24 | In two runs the model chained the report with `cd` and `cat` in one shell command. The skill may only run `python3`, so the command was refused and the model stopped | The skills say to run the report as a single `python3` command |
| 4 | Opus 5.5 for both | 21 of 24 | Two notes on the quiet week failed the rubric and a third, nearly identical, passed. That is the judge, not the notes | Nothing at the time |
| Review | An independent reviewer with no context | | See below | See below |
| 5 | Opus 5.5 for both | 28 of 30 | The two weekly notes described below | |
| 6 | Opus 5.5 for both | 27 of 30 | The table above, on the current skills | |

One rubric, for the week with nothing, was loosened before run 1 after a
single trial run. No grader was changed between runs 2 and 4.

### What the review found, and what was done

A reviewer who had not seen the work read the repository cold. The findings
that changed the suite:

| Finding | What was done |
|---|---|
| **The misleading Meta ad was not misleading.** It was planted with leads at 1.8 times the usual rate per euro and only the penalty of free email addresses, which halves qualification. That made its cost per qualified lead as good as the other ads' (in Spain €316 against €426 for the campaign). The skill told the model to cap it anyway, the graders said its leads were worse, and all 24 runs "passed" | The plant was resized: its leads now also qualify half as often on any email, so a qualified lead is meant to cost about 1.7 times as much. The size was set from that target and not adjusted after seeing the report. The skill's verdict now depends on the cost per qualified lead against the other ads and on the chance that the gap is luck. The graders were rewritten from the new figures, and `creatives-it-cheap-and-fine` was added: a cheap offer ad with nothing wrong, which the old skill would have condemned |
| **The model was adding up.** The skill forbade arithmetic and then asked for the total wasted, which the report did not print | The script takes the proposed negatives, lists what each would block and prints the total. Each search term case has a grader that checks the second run happened |
| **The quiet week was the easiest possible one**, with no line listed at all | `weekly-only-noise` was added: three lines listed, nothing behind them |
| **The answer files check was narrower than the claim.** It did not cover this page, the README or the example reports, which also state the answers | The pattern covers them |
| **Report errors**: the share of spend listed was computed on mismatched weeks (75% shown, 82% true), "13 weeks" held 12, a rounding printed "under 0%", and the chance figures broke above about 745 leads a month | Fixed, with tests |
| **Meta method**: budget is not set by ad, an ad was judged against a benchmark that included itself, and shares were compared with no test | The skill names the moves that exist. Each ad is set against the other ads, with an exact test for the gap |

Not done: the plugin still ships the whole repository, so a model that went
looking could find the answers, and the check above is what stops a run that
does from counting. Search term leads are still the platform's, because the
data cannot join a lead to a search. Both are stated in the README.

## A second test on cases the skills had never seen

The suite above was written by the same author who fixed the skills, and the
skills were scored on it after being corrected. On 13 December 2026 four new
cases were written, in `evals-holdout/`, after the skills were final (that
day the search term skill had gained the rule of the shortest safe root,
shared negative lists and broad match): new
markets, a new week, a question in Spanish, a follow-up question. Their graders
were written from the reports' figures before any run, the model under test was
`claude-opus-5-5`, and the judge was a different model, `claude-fable-5-2`. The
result is reported as it came out, and the cases were not changed after it.
The full answers and verdicts are in
[`eval-runs/2026-12-13-holdout-fable.json`](eval-runs/2026-12-13-holdout-fable.json).

```bash
claude plugin eval . --eval-dir evals-holdout --ablation none --model claude-opus-5-5 --judge-model claude-fable-5-2 --allow-tools "Bash(python3 *)"
```

| Case | What is in the data | Runs that passed every check |
|---|---|---|
| `terms-es-short-roots` | Spain, asked in Spanish. Little waste, and short roots that would block buyers ("gastos de", "gratis", "excel", "hoja de gastos") | 3 of 3 |
| `weekly-price-jump-continues` | A follow-up: is the German jump in click prices over? It is not, Italy is clearly short of its lead target, and a jump in Dutch leads is luck | 3 of 3 |
| `weekly-august-calendar` | The first week of August 2025: search spend falls with demand in every market | 0 of 3 |
| `creatives-de-who-gets-more` | Which Meta ad in Germany deserves more: a false winner, a fading video, a new ad and a small ad with four good leads | 3 of 3 |
| **All** | | **9 of 12** |

**The three failures stand.** All three answers read most of the falls as
the August calendar, and made one of them the headline: generic search in
Belgium spent about half its usual while Belgian demand fell 19%, and they
called it a probable capped budget. Nothing was planted there. In the data
that week is lower demand plus ordinary week-to-week variation, set against
eight weeks that include a quarter with a higher budget. The answers gave it
as a hypothesis to check, which is the mild form of the mistake, but it is
the same one as in the main suite: the weekly note reads noise as a budget
change. A first reading of this result called it the grader's error, on the
evidence of a budget column that the generator derives from spend, so it
could not confirm anything. That reading was withdrawn.

In Spain, the answers used the shortest root that blocked no buyer
("plantilla", "empleo", "envío"), said why "gratis", "excel" and "hoja" alone
stay out, put each negative on a shared list by intent or on the campaign
alone, and sized the waste at 7% of listed spend.

## What these numbers are not

Three runs per case on synthetic data, graded partly by a model. The skills
were corrected after failed runs and after a review, then scored on cases
written by the same author: this is a record of a method being debugged
against known answers, not an independent benchmark. The four new cases
above are a step towards one, with a different judge, and they are still
synthetic data written by the same author. A different day, model or account
will move it.
