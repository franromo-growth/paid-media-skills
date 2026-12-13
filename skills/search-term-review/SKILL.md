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

Run the report. It reads the account's CSV files and prints, for every search
campaign, each listed term with its cost, its leads, the leads it should have
had and how its share of clicks has moved. Searches with a handful of clicks
are not listed one by one: they are added up under the words, and runs of two or
three words, that they share, in a
second table.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/report.py" [--market FR] [--as-of 2026-06-30] [--data path/to/csv/folder]
```

Once you know which negative keywords you would propose, run it a second time
with them, separated by `|`. Write exact match as `[the search]`, broad match
as `broad:the words` (all of them, in any order), and anything else is phrase
match:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/report.py" --market FR --as-of 2026-06-30 --negatives "modèle|offre emploi|[spendoro connexion]"
```

It answers two things you must not work out yourself: every search each
negative would block, and the total they would block together, in euros and as
a share of the listed spend.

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
number you quote comes from one of the two runs, totals included. If you need a
sum the report does not print, get it from the second run. Do not add up a
column.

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
- The leads in this report are the ones the platform credits to a search. The
  CRM does not know which search a lead typed, so the report cannot say what
  those leads became. A handful of leads on a doubtful family of searches is a
  reason to ask sales what they were before excluding it, and to say so.

## 5. Look for what is growing

Compare "Share of clicks" with the column for the weeks before, in both tables.
A group of related terms that has doubled or more is news even when each term
is small: something changed (a new keyword, a looser match, a competitor that
stopped bidding). The table of words shows it best: a word whose share has
doubled across all the searches that hold it. Report the group, its cost from
the second run and since when, and put it first.

A word in that table is a lead, not a verdict. "Gratuit" holds the free
template and the free trial. Read the searches behind a word before you
propose it as a negative, and let the second run show you what it would block.

## 6. Write the review

Answer in the language the user wrote in. Keep search terms in their original
language, and gloss in a few words the ones the reader may not understand.

1. **Summary.** Two or three sentences: how much of the listed spend is wasted,
   in euros and as a share, and the one thing to act on first.
2. **Newly growing**, if anything is.
3. **Exclude.** A table: the negative keyword you propose with its match type,
   what it blocks, its cost from the second run, and why (the intent, in a few
   words). Group by intent.
   - **The shortest root that is safe.** Start from the shortest word or run
     of words that carries the unwanted intent ("qu'est-ce" before "qu'est-ce
     qu'une"): it keeps catching the variants nobody has typed yet. Lengthen
     it only when the second run shows it blocks a search you keep ("frais
     de" would block "frais de déplacement", so the negative is "frais de
     notaire"). Use exact match for a single search whose words also appear
     in searches you keep.
   - **Broad match** (`broad:`) when the same words arrive in any order
     ("modèle gratuit", "gratuit modèle"), and only if the second run shows
     it blocks nothing you keep. Broad match negatives are Google's: in
     Microsoft Advertising use phrase or exact.
   - **Shared lists or one campaign.** Say where each negative belongs. An
     intent that is waste in every campaign of the account goes to a shared
     list, named by intent (jobs, templates, information, private persons),
     so one list serves every campaign and new campaigns start with it. An
     intent that is waste only here stays on this campaign: a competitor's
     customers in generic search, the company's own customers in brand
     search. These lists are a starting point: which intents are waste
     depends on what the business sells, and a word that is waste for one
     company is a buyer for another.
   Negatives do not cover close variants. A plural, a synonym or the same
   word with or without its accent is another search to a negative
   ("modèle" does not stop "modèles" or "modele"). Google does cover
   misspellings and capital letters on its own. Add each plural and accent
   form the report shows, and say that new ones will keep appearing.
4. **Keep, though it may look like waste.** The terms a hurried review would
   block, with one line each on why they stay.
5. **Watch.** Unclear terms, and what would settle them.
6. **What this cannot see.** The platform lists only part of the clicks: quote
   the share the report gives. The rest is spent on searches nobody can review.
   The report does not see the account's keywords or its existing negative
   lists either: before applying anything, the user should check each
   proposal against both, so that a negative does not block a keyword the
   account bids on or repeat one that is already there. And it covers search
   campaigns only, not Performance Max.

Do not pad. If a campaign has nothing to exclude, say so in one line.
