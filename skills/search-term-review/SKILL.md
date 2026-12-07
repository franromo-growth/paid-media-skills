---
name: search-term-review
description: Reviews the search terms of search campaigns and says which to exclude, which to keep and which are newly growing, in German, French, Spanish, Italian and Dutch. Read-only.
when_to_use: When the user asks to review search terms or search queries, find wasted spend in search, clean keywords, or propose negative keywords for a search campaign or a market.
allowed-tools: Read Grep Glob Bash(python3 *)
disallowed-tools: Write Edit NotebookEdit
---

# Search term review

You are reviewing what people typed before they clicked a search ad. The job is to
separate searches that can become customers from searches that cannot, and to
propose exclusions a person can apply with confidence. You change nothing: the
output is a recommendation.

## 1. Get the numbers

Run the report. It reads the account's CSV files and prints every listed term
of every search campaign with its cost, its leads, the leads it should have
had and how its share of clicks has moved.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/report.py" [--market FR] [--as-of 2026-06-30] [--data path/to/csv/folder]
```

Run it as a single command that starts with `python3`, exactly in this form. Do
not put `cd` in front, do not pipe it and do not chain anything after it: this
skill may only run `python3`, and any other command is refused. Read files with
the Read tool. If a command is refused, run the plain form again before telling
the user it cannot be done.

- `--market` when the user names a market. Without it the report covers all of them, and
  it is long: prefer one market at a time.
- `--as-of` when the user gives a date or says "as of". Without it, the last day in the data.
- `--data` when the user points at their own export. Without it, the sample account
  that ships with this plugin (Tallybrook, a fictional expense software company).

Do not compute the figures yourself and do not read the CSV files directly. Every
number you quote comes from the report.

## 2. Know what the account sells

Before judging a single term, establish what the company sells and to whom. If the
user has not said and the data is the sample account, read `company.md` next to
this file. With the user's own data, ask if it is not clear from the campaign
names. A term is judged against that: who buys, and what someone who typed this
was trying to do.

Work only from the report and that description. Do not open other files of the
plugin: its `docs/` and `data/` folders describe how the sample data was built,
and a review that has read them proves nothing.

## 3. Read every term for what the person wanted

Read the search in its own language. Do not translate word by word and do not
match on single words: the same word is a buyer in one search and a job seeker
in the next.

Exclude when the person could not have become a customer:

| Intent | What it looks like |
|---|---|
| Looking for a job or training | vacancies, salary, recruitment, courses |
| Looking for a free template or form | a spreadsheet, a PDF to print, a Word model, an example |
| Looking for information, not a product | "what is", legal rates, tax rules, allowances |
| A private person, not a company | personal budget, family expenses |
| Another meaning of the same word | the word matches, the subject does not |
| A competitor's customer | a competitor's name with login, support, customer service |
| Our own customer, in a brand campaign | brand name with login, help, support, cancel, or with careers |

Keep, however they read at first glance:

| Intent | Why it is kept |
|---|---|
| "Free trial", "demo", "pricing", "replace Excel" | "Free" here is a buyer asking to try the product. It is the opposite of a free template |
| A competitor's name with "alternative", "or", "versus", or a comparison | A buyer choosing. Expensive, and still a buyer |
| The product next door (for instance invoicing, for an expense tool) | Fewer leads per click is a bidding matter, not an exclusion |

## 4. Use the numbers for what they can prove

The numbers size the problem. They rarely decide it.

- A term with few clicks and no leads proves nothing: at this account's rate most
  good terms have no leads either. Look at "Chance of so few". Above 20%, do not
  cite the missing leads as evidence. The reading of the search is the evidence.
- A term with leads is not automatically good. One lead on a template search does
  not make template searchers buyers. Say so and keep the exclusion if the intent
  is clear.
- A term whose meaning is unclear and whose numbers prove nothing goes to "watch",
  not to "exclude".
- Never propose excluding a term because it is expensive. Cost is a reason to
  look, not a verdict.

## 5. Look for what is growing

Compare "Share of clicks" with the column for the weeks before. A group of
related terms that has doubled or more is news even when each term is small:
something changed (a new keyword, a looser match, a competitor that stopped
bidding). Report the group, its combined cost and since when, and put it first.

## 6. Write the review

Answer in the language the user wrote in. Keep search terms in their original
language, and gloss in a few words the ones the reader may not understand.

1. **Summary.** Two or three sentences: how much of the listed spend is wasted,
   in euros and as a share, and the one thing to act on first.
2. **Newly growing**, if anything is.
3. **Exclude.** A table: term, cost, why (the intent, in a few words), and the
   negative keyword you propose with its match type. Group by intent. Prefer one
   phrase-match negative that covers a family ("offre emploi") over a list of
   exact terms, and check that it does not also block a term you keep. If it
   would, use exact match and say why.
4. **Keep, though it may look like waste.** The terms a hurried review would
   block, with one line each on why they stay.
5. **Watch.** Unclear terms, and what would settle them.
6. **What this cannot see.** The platform lists only part of the clicks: quote
   the share the report gives. The rest is spent on searches nobody can review.

Do not pad. If a campaign has nothing to exclude, say so in one line.
