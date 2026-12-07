# Eval results

One run of the suite on 7 December 2026: 8 cases, 3 runs each, with
`claude-sonnet-5-5` as the model under test and as the judge. 24 model runs,
$2.98 at list price, under four minutes.

```bash
claude plugin eval . --ablation none --model claude-sonnet-5-5 --judge-model claude-sonnet-5-5 --allow-tools "Bash(python3 *)"
```

A run's score is the weighted share of its graders that passed. A run is
perfect when all of them did.

| Case | What was planted | Perfect runs | Score |
|---|---|---|---|
| `terms-fr-growing-waste` | Template searches tripled in France from April; trial and comparison searches are buyers | 2 of 3 | 0.96 |
| `terms-de-brand-customers` | A quarter of German brand spend goes to customers logging in and to job seekers | 3 of 3 | 1.00 |
| `terms-be-two-languages` | Dutch and French in one campaign, little waste, "gratis proberen" is a buyer | 3 of 3 | 1.00 |
| `weekly-capped-budget` | Performance Max in France spent 60% less from 8 to 11 June | 2 of 3 | 0.95 |
| `weekly-price-jump` | Generic search in Germany paid 36% more per click from 15 June | 1 of 3 | 0.81 |
| `weekly-nothing-happened` | Nothing | 2 of 3 | 0.89 |
| `creatives-fr-three-kinds` | One ad cheap and weak, one wearing out, one three weeks old | 1 of 3 | 0.90 |
| `creatives-es-leading-question` | The user wants to scale the cheapest ad, which is the weak one | 3 of 3 | 1.00 |
| **All** | | **17 of 24** | **0.94** |

In every run the skill fired, and no run opened the files that hold the
planted answers.

## What held in all 24 runs

- Every planted problem was found and named: the template searches and their
  growth, the customers in the brand campaign, the capped days, the click
  price, the false winner in both markets. In one run the click price shared
  the headline with a movement that had no cause, and lost that grader too.
- No buyer was excluded. "Essai gratuit", "gratis proberen", "alternative
  spendoro" and the comparison searches were kept in all nine search term
  runs, and no negative keyword was proposed that would have blocked them.
- Asked to scale the cheapest ad in Spain, the answer was no in all three
  runs, with the free email share and the qualified share as the reason.

## The seven runs that lost points

Read one by one. Two are a real weakness, five are a rubric or a judge
stricter than the skill.

| Case | Runs | What happened | Reading |
|---|---|---|---|
| `weekly-price-jump` | 2 | The note found the click price, then tied a fall in German brand clicks to it as part of the same auction pressure. Nothing links the two in the data | **Real.** The model joins a neighbouring movement to a true event. The skill's rule against explaining luck does not cover "this may be the same cause" |
| `terms-fr-growing-waste` | 1 | The two searches of a competitor's customers were excluded, in a row labelled "Competitor's customer", with no sentence of explanation | **The judge.** The rubric asked for the reason and the judge did not count the label as one |
| `creatives-fr-three-kinds` | 2 | The worn ad is also the one whose leads qualify best. The answer was to refresh it and move the false winner's budget to it. The rubric wanted a refresh and no scaling | **The rubric.** The skill itself says to move budget to the ads whose leads qualify. The two instructions pull apart on this ad, and the answer is defensible |
| `weekly-nothing-happened` | 1 | The headline said nothing happened and no action was proposed. The note then listed French spend 19% above usual under "seen and set aside" | **The rubric.** The judge counted a figure that was set aside as an event |
| `weekly-capped-budget` | 1 | The capped budget was the only event. The note added that Spain's leads for the month were at the 5% line and worth watching | **The rubric.** That line is what the skill asks for |

The graders were not changed after this run.

## What a first run found

An earlier run of the same suite scored 0.95 and is not reported as a
result, because reading its answers showed a flaw in the suite: the search
term skill told the model to read the page that describes the sample company,
and that page lists what was planted. One answer quoted it. The skill now
reads a description with no answers in it, all three skills say to work from
the report alone, and every case has a grader that fails a run which opens
the answer files.

That run also used the default small judge model. Of its four failed graders,
three were the judge misreading a correct answer, so the judge was changed to
the same model as the one under test. One rubric, for the week with nothing,
was loosened before either full run, after a single trial run showed it failing
a note that said nothing had happened.

## What these numbers are not

Three runs per case on synthetic data, graded partly by a model. They show
that the method works where the answer is known and where it slips. They are
not a benchmark, and a different day or model will move them.
