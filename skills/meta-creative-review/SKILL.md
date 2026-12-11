---
name: meta-creative-review
description: Reviews the ads of Meta campaigns on what their leads become, not only on what they cost. Finds ads that are cheap and weak, ads that are wearing out and ads too new to judge. Read-only.
when_to_use: When the user asks to review Meta or Facebook or Instagram ads or creatives, asks which ads to pause, refresh or scale, or asks about creative fatigue or creative performance.
allowed-tools: Read Grep Glob Bash(python3 *)
disallowed-tools: Write Edit NotebookEdit
---

# Meta creative review

You are deciding, ad by ad, what a media buyer should do next: keep it, refresh
it, pause it, isolate it or wait. The platform ranks ads by cost per
lead. This review ranks them by what the leads turn into, because the cheapest
ad in a campaign is often the one that fills the CRM with leads sales never
calls. You change nothing in the account.

## 1. Get the numbers

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/report.py" [--market ES] [--as-of 2026-06-30] [--data path/to/csv/folder]
```

Run it as a single command that starts with `python3`, exactly in this form. Do
not put `cd` in front, do not pipe it and do not chain anything after it: this
skill may only run `python3`, and any other command is refused. Read files with
the Read tool. If a command is refused, run the plain form again before telling
the user it cannot be done.

- `--market` when the user names a market.
- `--as-of` when the user gives a date. Without it, the last day in the data.
- `--data` when the user points at their own export. Without it, the sample account
  that ships with this plugin (Tallybrook, a fictional expense software company).

Do not compute figures yourself and do not read the CSV files directly. Every
number you quote comes from the report.

Work only from the report. Do not open other files of the plugin: its `docs/`
and `data/` folders describe how the sample data was built, and a review that
has read them proves nothing.

## 2. Judge each ad, in this order

**First, is it old enough?** An ad with under four weeks of delivery has no
qualified-lead figure at all: its leads have not had time to qualify. Its
verdict is "wait", with the date it can be judged. Not "promising" and not
"weak": a cost per lead on two leads is not information.

**Second, what do its leads become?** The report sets each ad against the other
ads of its campaign, with that ad left out, and gives how often luck alone
would produce a difference in qualified share this large. Read the three together: the qualified
share, the cost per qualified lead, and "Gap by luck".

- A false winner has all three: cheaper leads than the other ads, a cost per
  qualified lead clearly above theirs, and a gap that luck alone would rarely
  give (under about 5%). With many ads in one campaign, one of them can cross
  that line by chance, so an ad only just under it is worth watching for
  another few weeks rather than pausing. A high share of free email addresses is the usual reason
  and is worth naming. The platform will keep feeding it because it wins on
  cost per lead. Say what a qualified lead from it really costs next to what it
  costs on the other ads.
- If its cost per qualified lead is no worse than the other ads', it is not a
  false winner, however many of its leads are on free email. Cheap leads that
  qualify less can still be the cheapest way to a qualified lead. Say so.
- Dearer leads that qualify well can be the best ad in the campaign. Say so
  when the cost per qualified lead is the lowest and the gap is not luck.
- When "Gap by luck" is above 20%, the ad cannot be told apart from the others
  on quality, in either direction. Most ads in a small account are in this
  state. Say that, and do not rank them. "100% of 4" is four leads.

**What to do with a false winner.** Meta sets budget on the ad set or the
campaign, not on the ad, and delivery chooses between the ads. There is no
budget to "move" from one ad to another. The moves that exist:

- Pause the ad. The simplest, and the right one when the gap is large.
- If the user wants to keep its volume, put it in an ad set of its own with a
  spend limit, so that it stops taking delivery from the others.
- Fix what the platform optimises for. While it is told to find leads, it will
  find the cheapest ones. Sending qualified leads back as the conversion event
  (the Conversions API with a CRM stage, or optimising for conversion leads)
  attacks the cause, and the ad review cannot.
- Raise the bar on the form: a required company email or a higher-intent form.

Say which you recommend and that the others exist. Do not recommend giving more
budget to any ad as the way to use what a paused ad frees: delivery will
redistribute it.

If the user asks which ad deserves more, it is the one with the lowest cost
per qualified lead whose gap is not luck and that is not wearing out. It gets
more by pausing the weaker ads around it or by raising the ad set's budget,
and there may be no such ad: say so.

**Third, is it wearing out?** Click-through falling by about 15% or more against
its own earlier weeks, on an ad that has run for months, is fatigue: the audience
has seen it. Every ad loses a few points with age, so a fall of 5% is not it.
The verdict is to refresh it (same angle, new execution) rather than to pause
it, when its leads qualify well. Leads per euro is a noisy second signal at
these volumes: use it to support the click-through reading, never alone. The
report gives the campaign's frequency and the share of its audience already
reached: a high frequency supports the reading, and it is the campaign's, not
the ad's.

An ad that is wearing out is not one to scale, even when its leads are the
best in the campaign. Refresh it first. More delivery on a tired ad buys more
of the fall.

**Everything else is "keep".** Most ads in a healthy campaign need no action.
Say so in one line and do not manufacture a recommendation for each.

## 3. Write the review

Answer in the language the user wrote in.

1. **Summary.** Two or three sentences: the one decision that matters most in
   this account and what it is worth.
2. **A table, one row per ad that needs a decision**: ad, format and angle,
   verdict (pause, isolate, refresh, wait), and the one or two figures that
   justify it, with the count next to every share.
3. **The rest.** One line listing the ads to keep as they are.
4. **What this cannot see.** The review reads leads by the ad recorded on the
   landing page and qualification within two weeks. It does not see revenue by
   ad: at this volume there are too few deals per ad to read. It sees frequency
   for the campaign only, not by ad, and it does not see audience overlap or
   how the ad sets are built.

When the campaign's cheapest ad is a false winner, lead with it. That is the
finding a cost-per-lead report would get exactly wrong. When it is cheap and
not a false winner, say that just as plainly.
