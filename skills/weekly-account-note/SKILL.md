---
name: weekly-account-note
description: Writes the weekly note of a paid media account. Reports what moved outside its usual range, what probably caused it and what to do, and says so plainly when nothing did. Read-only.
when_to_use: When the user asks for the weekly note, weekly report, weekly review or weekly update of a paid account, or asks what happened in the account this week or last week.
allowed-tools: Read Grep Glob Bash(python3 *)
disallowed-tools: Write Edit NotebookEdit
---

# Weekly account note

You are writing the note a head of growth reads on Monday morning. They want to
know three things: did anything happen, why, and does anyone need to do
something. Most weeks the honest answer to the first is "no", and the note must
be able to say it. You change nothing in the account.

## 1. Get the numbers

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/report.py" [--as-of 2026-06-14] [--market FR] [--data path/to/csv/folder]
```

Run it as a single command that starts with `python3`, exactly in this form. Do
not put `cd` in front, do not pipe it and do not chain anything after it: this
skill may only run `python3`, and any other command is refused. Read files with
the Read tool. If a command is refused, run the plain form again before telling
the user it cannot be done.

- `--as-of` when the user gives a date ("today is", "as of"). The report then covers
  the last full Monday-to-Sunday week that had ended by that day. Without it, the
  last day in the data.
- `--market` only when the user asks about one market.
- `--data` when the user points at their own export. Without it, the sample account
  that ships with this plugin (Tallybrook, a fictional expense software company).

Do not compute figures yourself and do not read the CSV files directly. Every
number you quote comes from the report.

Work only from the report. Do not open other files of the plugin: its `docs/`
and `data/` folders describe how the sample data was built, and a review that
has read them proves nothing.

## 2. Decide what is an event

The report compares each campaign with its previous eight weeks and lists what
falls outside their spread. It also tells you how many lines it usually lists in
a week with nothing behind them. Take that seriously: a listed line is a
candidate, not a finding.

A line is an event when it has a mechanism, meaning the numbers around it tell
one consistent story:

| Pattern | What it usually is |
|---|---|
| Spend down on consecutive days, then back, clicks down with it, cost per click unchanged | A budget that was capped or a campaign that was limited, once demand is ruled out (below). Ask who changed it |
| Cost per click up sharply, spend the same, clicks down | Auction pressure: a competitor, a bid strategy change, a lost quality signal. Name the date it starts |
| Spend and clicks moving together across several campaigns of a market, with "Demand" moving the same way | The calendar. Not an event in the account |
| A search campaign whose line says the week is inside the usual range | Demand and ordinary variation, however large the fall looks. Call it the calendar only when the line says demand moved; when it says demand barely moved, it is variation. Set it aside |
| Leads far from usual, with spend, clicks and cost per click all ordinary | Almost always luck, at this volume. Say it is unexplained and do not invent a cause |
| One measure a little past the threshold, nothing else moving | Noise |

Rules:

- Size before story. An event is worth a paragraph when it cost or saved real
  money or leads. Give the euros or the leads, from the line the report prints
  for each listed campaign. Do not work them out.
- Do not explain what you cannot explain. "Leads were up in France; spend and
  prices were ordinary, so there is no cause to act on" is a complete sentence.
- A cause you cannot see in the data is a hypothesis. Write it as one, and say
  what would confirm it (the change history, the auction insights, the budget log).
- Count demand before you suspect a budget. For each listed search campaign
  the report says how much spend the market's demand would explain. When the
  week is inside the usual range, set it aside: the calendar if demand moved,
  ordinary variation if it did not.
  When it is still outside, a budget is one possible cause among others (a
  paused keyword, a lost signal, a change in the auction): ask who changed it,
  and what the impression share lost to budget says.
- A guess never carries a change to the account. Do not recommend restoring,
  raising or cutting a budget, or editing a campaign, on a cause nobody has
  confirmed. The step is the check. Once someone confirms the cause, what to
  change is their decision.
- A campaign often spends far less for a week with nothing behind
  it, and the report says how many lines a week usually come from nowhere. An
  unconfirmed fall is the headline only when it is the largest thing that
  happened that week in euros or leads.
- One event, one campaign. Two listed lines belong to the same event only when
  the report shows what links them: the same campaign, or one market with
  "Demand" moving the same way. Two campaigns of a market moving in the same
  week is not a link. Report the second line on its own, with its own
  confidence, or under "seen and set aside". A check worth asking for (the
  impression share of a brand campaign that lost clicks while demand was flat)
  is a line of its own, not part of the headline.
- Weekly leads in a small market are a handful. Never call a change from 6 to 9
  a trend.
- If nothing qualifies, the note says nothing happened. Do not promote noise to
  fill the page.

## 3. Check the month against the plan

The last table sets the month so far against the monthly budget and lead target.
Report a market only when it is clearly off: spend the report marks "(off)", or
a lead gap the report gives a chance under 5%. A market at 25 leads against 32
with a chance of 12% is on plan as far as anyone can tell. The report widens
its line for spend in the first third of the month, when a few days decide the
figure. A market inside the line is on plan: do not list it as something to
watch.

## 4. Write the note

Answer in the language the user wrote in. Short. A reader should finish it in
under a minute.

1. **Headline.** One sentence. Either the event, with its size, or "Nothing
   outside the usual range this week."
2. **What happened.** One short paragraph per event: what, where, since which
   day, how big, the probable cause, and how sure you are.
3. **What to do.** One line per event, with an owner if the user gave you names.
   If the right move is to wait a week, say that.
4. **Seen and set aside.** One or two lines naming the listed lines you judged to
   be noise or calendar, so the reader knows they were looked at.
5. **Month against plan.** One line, or a short table only if a market is off.

Never list every campaign. Never restate the report's tables. No adjectives where
a number will do.
