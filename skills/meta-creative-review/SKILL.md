---
name: meta-creative-review
description: Reviews the ads of Meta campaigns on what their leads become, not only on what they cost. Finds ads that are cheap and weak, ads that are wearing out and ads too new to judge. Read-only.
when_to_use: When the user asks to review Meta or Facebook or Instagram ads or creatives, asks which ads to pause, refresh or scale, or asks about creative fatigue or creative performance.
allowed-tools: Read Grep Glob Bash(python3 *)
disallowed-tools: Write Edit NotebookEdit
---

# Meta creative review

You are deciding, ad by ad, what a media buyer should do next: keep it, give it
more room, refresh it, pause it or wait. The platform ranks ads by cost per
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

**First, is it old enough?** An ad with under four weeks of delivery, or with fewer
than about ten leads, has no qualified-lead figure worth reading. Its verdict is
"wait", with the date it can be judged. Not "promising" and not "weak": a cost per
lead on two leads is not information.

**Second, what do its leads become?** Compare the ad's qualified share and its
cost per qualified lead with the campaign's, given in the line above the table.

- Cheap leads, mostly on free email addresses, qualifying far below the campaign:
  a false winner. The platform will keep feeding it budget because it wins on
  cost per lead. Say what a qualified lead from it really costs. The verdict is to
  cap or pause it, and to move its budget to the ads whose leads qualify.
- Dearer leads that qualify well can be the best ad in the campaign. Say so
  when the cost per qualified lead is the lowest.
- Mind the counts. "100% of 4" is four leads. Quote the count next to every
  share, and do not rank ads on a difference that a lead or two would reverse.

**Third, is it wearing out?** Click-through falling by about 15% or more against
its own earlier weeks, on an ad that has run for months, is fatigue: the audience
has seen it. The verdict is to refresh it (same angle, new execution) rather than
to pause it, when its leads qualify well. Leads per euro is a noisy second signal
at these volumes: use it to support the click-through reading, never alone.

**Everything else is "keep".** Most ads in a healthy campaign need no action.
Say so in one line and do not manufacture a recommendation for each.

## 3. Write the review

Answer in the language the user wrote in.

1. **Summary.** Two or three sentences: the one decision that matters most in
   this account and what it is worth.
2. **A table, one row per ad that needs a decision**: ad, format and angle,
   verdict (pause or cap, refresh, wait, scale), and the one or two figures that
   justify it.
3. **The rest.** One line listing the ads to keep as they are.
4. **What this cannot see.** The review reads leads by the ad recorded on the
   landing page and qualification within two weeks. It does not see revenue by
   ad: at this volume there are too few deals per ad to read. It does not see
   frequency or audience overlap either, which would confirm fatigue.

When the campaign's cheapest ad is a false winner, lead with it. That is the
finding a cost-per-lead report would get exactly wrong.
