# Power BI: build the 2-page dashboard (Windows, Power BI Desktop)

The finished dashboard is `service_desk_dashboard.pbix`. This guide rebuilds it from `powerbi/data/`.
To refresh it on another computer, choose **Transform data > Edit parameters** and set `DataFolder` to your copy of `powerbi\data`.

Time needed: about 45-60 minutes the first time.

## Files

| File | One row is | Used for |
|---|---|---|
| `data/incidents.csv` | one ticket | cards, handovers, priority, teams |
| `data/state_time.csv` | one state x outcome x scope | where time builds up |
| `data/monthly.csv` | one month x scope | trend line |
| `data/missed_by_segment.csv` | one driver value x scope | optional: any driver in one visual |
| `data/fixes.csv` | one recommended fix | the three fixes |
| `measures.dax` | - | all DAX measures, copy-paste |

## Step 1. Load the data

1. Open Power BI Desktop. **Home > Get data > Text/CSV**.
2. Pick `powerbi/data/incidents.csv`, click **Transform Data** (not Load).
3. In Power Query check the column types (icon left of each header):
   - `opened_at`, `resolved_at`, `closed_at`: **Date/Time**. `opened_month`: **Date**.
   - `is_in_scope_priority`, `met_deadline`, `was_reopened`, `ever_awaiting_user`, `waited_over_day_in_new`: **True/False**.
   - `missed_deadline`, `handovers`, `reopen_count`: **Whole number**. `hours_*`: **Decimal number**.
   - `handover_band`: **Text** (it has the value `3+`).
   - If a date column shows errors, select it, **Transform > Data type > Using locale...** and choose English (United States). The files use `YYYY-MM-DD`.
4. **Home > Close & Apply**.
5. Repeat for `state_time.csv`, `monthly.csv` and `fixes.csv`. Do the same type checks.

No relationships are needed: each visual uses one table.

## Step 2. Add the measures

Open `measures.dax`. For each measure: right-click the table named in the comment > **New measure**, paste one line (or block), Enter.
Format `Missed Rate`, `Share ...` and `State Hours Share` as **Percentage, 0 decimals** (Measure tools ribbon).

## Step 3. Page 1 "Where deadlines are missed"

Add a page-level filter: **Filters pane > Filters on this page > is_in_scope_priority = True** (explain why in a text box: Critical/High targets can't be read from this data).

| Visual | Fields | Notes |
|---|---|---|
| Card | `Tickets` | |
| Card | `Missed Rate` | |
| Card | `Median Hours to Resolve` | |
| Card | `Missed Rate No Problems` | the baseline |
| Clustered bar chart | Y: `handover_band`, X: `Missed Rate` | Sort by `handover_band` ascending. Data labels on. Title: "Every handover is linked to more missed deadlines" |
| Clustered bar chart | Y: `ever_awaiting_user`, X: `Missed Rate` | Title: "Tickets that waited on the user miss far more often" |
| Line chart | X: `opened_month` (monthly.csv), Y: sum of `missed` / sum of `incidents`* | *or add a measure `Monthly Missed Rate = DIVIDE(SUM(monthly[missed]), SUM(monthly[incidents]))`. Filter `monthly[is_in_scope_priority] = True` |
| Slicer | `assignment_group` | so viewers can check one team |

## Step 4. Page 2 "Where time builds up and what to fix"

| Visual | Fields | Notes |
|---|---|---|
| Stacked bar chart | Y: `incident_state`, X: `State Hours`, Legend: `deadline_outcome` (state_time) | Visual filter `is_in_scope_priority = True`. Title: "Missed tickets lose most time outside Active work" |
| Table | `assignment_group`, `Tickets`, `Missed Rate`, `Small Group Warning` (incidents) | Filter: `Tickets` is greater than or equal to 30. Conditional formatting > Background color on `Missed Rate` |
| Clustered bar chart | Y: `name`, X: `Avoided Low`, `Avoided Central`, `Avoided High` (fixes) | Sort by `rank`. Title: "Three fixes, ranked by missed deadlines avoided (about 3 months of tickets)" |
| Text box | "Ranges assume a fix reaches 25-50% of affected tickets. Fixes overlap: do not add them up. See reports/what_if_fixes.xlsx." | |

## Step 5. Check your numbers

With the in-scope filter on, your cards should show **4,880** tickets and a missed rate of **36%**.
The handover bars should read **21% / 43% / 59% / 74%** for 0 / 1 / 2 / 3+.
If they differ, check the filter and the column types.

## Step 6. Save and screenshot

1. **File > Save as** `powerbi/service_desk_dashboard.pbix`.
2. Take a screenshot of each page (Windows: `Win + Shift + S`), save as
   `docs/images/powerbi_page1.png` and `docs/images/powerbi_page2.png`.
3. Add them to the README under "Dashboard" and commit.
