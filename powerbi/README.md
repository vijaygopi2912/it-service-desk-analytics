# Service Desk Control: dashboard guide

Three pages on why tickets miss their deadline. Built from a public incident log.

## Use it

1. Download [service_desk_dashboard.pbix](service_desk_dashboard.pbix) and open it in Power BI Desktop (free, Windows). The data is already inside.
2. Change pages with the menu at the top. In Power BI Desktop, hold **Ctrl** while you click a menu or clear button. Option boxes need only a plain click.
3. Click several options in a box to combine them. Click one again to remove it. **Clear all** resets the page.

## Pages

| Page | Question it answers | What you can click |
|---|---|---|
| Deadline health | How many tickets miss, and what those tickets have in common | Filter by priority, handovers, waiting, pick-up time, outcome and team |
| Where time goes | Which stage uses the hours, and which teams miss most | The same filters, or click a team's dot |
| Fix planner | How many missed deadlines each of three fixes could avoid | Click how much of its tickets each fix will reach, from 10% to 75% |

## Check your numbers

With nothing chosen, you should see:

| Number | Should show |
|---|---|
| Tickets | 4,880 |
| Missed deadline | 36% |
| Missed with none of the three problems | 11% |
| Missed at 0 / 1 / 2 / 3+ handovers | 21% / 43% / 59% / 74% |
| Typical hours to solve | 23.4 |
| Avoided by each fix at 37.5% reach | 594 / 563 / 402 |

## Refresh it on another computer

Choose **Transform data > Edit parameters**, set `DataFolder` to your own copy of `powerbi\data`, then press **Refresh**.

## How it is built

- The first two pages use the 5,000-ticket sample, Moderate and Low priority only. Critical and High targets cannot be read from this data.
- The fix planner covers the full log of about 24,900 tickets. Its ranges are narrower than the report's, because the report also moves the reach from 25% to 50%.
- Fixes overlap, so do not add them together.
- Months, teams and categories with very few tickets are left out of some charts.
- All measures are in [measures.dax](measures.dax). The reach options are a small table stored inside the dashboard file.
