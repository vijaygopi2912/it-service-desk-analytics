# Business summary: why support tickets miss their deadlines

*Personal project on a public, anonymised ServiceNow incident log (UCI). Sample of 5,000 tickets;
key rates match the full 24,918 within one percentage point.*

## The answer

**About a third of routine tickets (36% of Moderate and Low priority) miss their deadline.** The
misses are concentrated in tickets that were **handed over**, **waited on the user**, or **sat in
`New` for over a day**. 57% of tickets have at least one of these; they hold 87% of the misses.

| Problem | Missed with it | Missed without it | Like-for-like gap |
|---|---|---|---|
| 3+ handovers (vs none) | 74% | 21% | +27 pts |
| Waited on the user | 70% | 27% | +29 pts |
| Over a day in `New` | 68% | 27% | +18 pts |

Tickets that met the deadline were resolved in a median of **1.4 hours**; missed ones took
**210 hours** (about 9 days). In missed tickets, **64%** of that time was spent outside `Active` work.

## What to fix first

| Rank | Action | Missed deadlines avoided per year | Why this rank |
|---|---|---|---|
| 1 | **Route right first time**: better triage rules and assignment at logging | 383 - 1,065 (central 687, ~8% of misses) | Affects the most tickets (46% have a handover) |
| 2 | **Chase user info faster**: reminders and a clear auto-close rule | 359 - 888 (central 598, ~7%) | Biggest effect per ticket |
| 3 | **Pick up within a day**: a triage target for tickets in `New` | 217 - 594 (central 382, ~4%) | Smaller effect, similar volume to #2 |

Out of about 8,703 missed deadlines a year. Ranges assume each fix reaches 25-50% of affected
tickets. The three overlap, so the total is less than the sum.

## How sure are we?

- These are **links, not proof**. The like-for-like model controls for priority, team, category
  and the other problems, but not for how hard a ticket was.
- Critical and High tickets are excluded: their target can't be read from this data.
- **Next step:** pilot fix #1 in two or three teams for a month and compare their miss rate with
  similar teams.

Details: [`README.md`](../README.md), workbook [`reports/what_if_fixes.xlsx`](../reports/what_if_fixes.xlsx).
