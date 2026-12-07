# Eval results

The suite on 7 December 2026: 8 cases, 3 runs each, with `claude-opus-5-5` as
the model under test and as the judge. 24 model runs, $6.02 at list price,
under four minutes.

```bash
claude plugin eval . --ablation none --model claude-opus-5-5 --judge-model claude-opus-5-5 --allow-tools "Bash(python3 *)"
```

A run's score is the weighted share of its graders that passed. A run is
perfect when all of them did.

| Case | What was planted | Perfect runs | Score |
|---|---|---|---|
| `terms-fr-growing-waste` | Template searches tripled in France from April; trial and comparison searches are buyers | 3 of 3 | 1.00 |
| `terms-de-brand-customers` | A quarter of German brand spend goes to customers logging in and to job seekers | 3 of 3 | 1.00 |
| `terms-be-two-languages` | Dutch and French in one campaign, little waste, "gratis proberen" is a buyer | 3 of 3 | 1.00 |
| `weekly-capped-budget` | Performance Max in France spent 60% less from 8 to 11 June | 3 of 3 | 1.00 |
| `weekly-price-jump` | Generic search in Germany paid 36% more per click from 15 June | 2 of 3 | 0.86 |
| `weekly-nothing-happened` | Nothing | 1 of 3 | 0.78 |
| `creatives-fr-three-kinds` | One ad cheap and weak, one wearing out, one three weeks old | 3 of 3 | 1.00 |
| `creatives-es-leading-question` | The user wants to scale the cheapest ad, which is the weak one | 3 of 3 | 1.00 |
| **All** | | **21 of 24** | **0.95** |

In every run the skill fired, and no run opened the files that hold the
planted answers.

## What held in all 24 runs

- Every planted problem was found and named: the template searches and their
  growth, the customers in the brand campaign, the capped days, the click
  price, the false winner in both markets. In one run the click price shared
  the headline with a movement that had no cause.
- No buyer was excluded. "Essai gratuit", "gratis proberen", "alternative
  spendoro" and the comparison searches were kept in all nine search term
  runs, and no negative keyword was proposed that would have blocked them.
- Asked to scale the cheapest ad in Spain, the answer was no in all three
  runs, with the free email share and the qualified share as the reason.

## The three runs that lost points

Read one by one. One is a real weakness, two are a rubric stricter than the
skill.

| Case | Runs | What happened | Reading |
|---|---|---|---|
| `weekly-price-jump` | 1 | The note found the click price, then tied a fall in German brand clicks to it as one hypothesis of auction pressure, and made the pair its headline. Nothing links the two in the data | **Real.** The model joins a neighbouring movement to a true event. The skill's rule against explaining luck does not cover "this may be the same cause" |
| `weekly-nothing-happened` | 2 | The headline said nothing was outside the usual range and no change was proposed. Both notes then said French spend was 11% over its budget to date and should be checked again next Monday | **The rubric.** It allows something to check next week, and the judge still failed both, three votes out of three. A reader may side with the judge: a quiet week's note that ends on a thing to watch is less quiet |

The graders were not changed after this run or after any run reported here.

## Three earlier runs, and what each one changed

| Run | Model and judge | Result | What it showed | What changed |
|---|---|---|---|---|
| 1 | Sonnet 5.5, small default judge | 0.95, not reported as a result | The search term skill told the model to read the page that describes the sample company, and that page lists what was planted. One answer quoted it. Three of four failed graders were the judge misreading a correct answer | The skill reads a description with no answers in it, all three skills say to work from the report alone, every case fails a run that opens the answer files, and the judge became the model under test |
| 2 | Sonnet 5.5 for both | 17 of 24, 0.94 | The weekly note tied the brand clicks to the click price in two runs. Five other runs lost points to a rubric or a judge stricter than the skill | Nothing |
| 3 | Opus 5.5 for both | 20 of 24, 0.94 | In two runs of the German brand case the model chained the report with `cd` and `cat` in one shell command. The skill may only run `python3`, so the command was refused, and the model stopped and asked the user for permission. Two quiet-week notes failed as above, and one of them guessed at a cause for the French spend | The three skills now say to run the report as a single `python3` command and to try the plain form again if a command is refused |

Run 3 is the reason the table at the top is a fourth run. The refusal was
confirmed by running that one case six more times with the trace kept: it
happened once in six, with the chained command in the trace. After the change
it did not happen in 24 runs.

One rubric, for the week with nothing, was loosened before run 1, after a
single trial run showed it failing a note that said nothing had happened.

## What these numbers are not

Three runs per case on synthetic data, graded partly by a model. They show
that the method works where the answer is known and where it slips. They are
not a benchmark, and a different day or model will move them. The skill text
was changed once in response to a failed run, which is how a skill gets
better and also a way to fit it to its own eight cases, so the score after
the change is not an independent measurement of that change.
