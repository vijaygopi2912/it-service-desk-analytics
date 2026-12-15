# Business summary: why support tickets miss their deadlines

*Personal project on a public, anonymised ServiceNow incident log (UCI). Sample of 5,000 tickets;
key rates match the full 24,918 within one percentage point.*

## The answer

**About a third of routine tickets (36% of Moderate and Low priority) miss their deadline.** The
misses are concentrated in tickets that were **handed over**, **waited on the user**, or **sat in
`New` for over a day**. 57% of tickets have at least one of these; they hold 87% of the misses.

| Problem | Missed with it | Missed without it | Like-for-like gap |
|---|---|---|---|
| 3+ handovers (vs none) | 74% | 21% | +24 pts |
| Waited on the user | 70% | 27% | +27 pts |
| Over a day in `New` | 68% | 27% | +18 pts |

Tickets that met the deadline were resolved in a median of **1.4 hours**; missed ones took
**210 hours** (about 9 days). In missed tickets, **64%** of that time was spent outside `Active` work.

## What to fix first

| Rank | Action | Missed deadlines avoided | Why this rank |
|---|---|---|---|
| 1 | **Route right first time**: better triage rules and assignment at logging | 327 - 957 (central 594, ~7% of misses) | Affects the most tickets (46% have a handover) |
| 2 | **Chase user info faster**: reminders and a clear auto-close rule | 331 - 833 (central 563, ~7%) | Biggest effect per ticket |
| 3 | **Pick up within a day**: a triage target for tickets in `New` | 229 - 621 (central 402, ~5%) | Smaller effect, similar volume to #2 |

Out of about 8,703 missed deadlines in the log, which is about 3 months of tickets (March-May 2016).
Ranges assume each fix reaches 25-50% of affected tickets. Fixes 1 and 2 are close; treat them as
joint first. The three overlap, so the total is less than the sum.

## How sure are we?

- These are **links, not proof**. The like-for-like model controls for priority, team, category,
  month and the other problems, but not for how hard a ticket was.
- March 2016 misses 59% against about 21% in April and May, for reasons the data doesn't show.
- Critical and High tickets are excluded: their target can't be read from this data.
- **Next step:** pilot fix #1 in two or three teams for a month and compare their miss rate with
  similar teams.

Details: [`README.md`](../README.md), workbook [`reports/what_if_fixes.xlsx`](../reports/what_if_fixes.xlsx).
