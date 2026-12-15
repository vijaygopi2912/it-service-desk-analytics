# Why do IT support tickets miss their deadlines?

A personal portfolio project on a public dataset: an anonymous IT company's ServiceNow incident log
(UCI, CC BY 4.0). It asks one question: **why do support tickets miss their deadlines, and what
should be fixed first?**

## The finding

**36% of Moderate and Low priority tickets miss their deadline. Most of the miss is linked to three
things the desk can control: handovers between teams, waiting on the user, and tickets left in `New`
for over a day.** 57% of tickets have at least one of these, and those tickets account for 87% of
missed deadlines.

![Every handover is linked to more missed deadlines](docs/images/missed_by_handovers.png)

- Each handover is linked to a higher miss rate: **21%** with none, **74%** with three or more.
  Comparing like with like (same priority, team, category, month and other problems), it is still
  **29% vs 54%**.
- Tickets that waited on the user missed **70%** of the time vs **27%** (adjusted: **56% vs 30%**).
- In tickets that missed, **64%** of the time before resolution was spent outside `Active` work:
  28% waiting on the user and 27% still in `New`.
- Tickets opened in March 2016 missed **59%** of the time, against about **21%** in April and May.
  The data doesn't say why, so the model compares like with like on month too.

### Fix first (estimated missed deadlines avoided, out of about 8,703 in the log)

| Rank | Fix | Range | Central |
|---|---|---|---|
| 1 | Route tickets to the right team first time | 327 - 957 | 594 |
| 2 | Chase missing user information faster | 331 - 833 | 563 |
| 3 | Pick up new tickets within a day | 229 - 621 | 402 |

Assumes a fix reaches 25-50% of the affected tickets; the drop per ticket comes from the adjusted
model with a 95% range. Fixes 1 and 2 are close: their ranges overlap almost entirely. The fixes
overlap, so don't add them up. The log holds about 3 months of tickets (98% opened March-May 2016),
so these counts are per 3 months, not per year. Live formulas:
[`reports/what_if_fixes.xlsx`](reports/what_if_fixes.xlsx).
One-page version: [`docs/business-summary.md`](docs/business-summary.md).

## Method

```
raw event log (1 row per update)  ->  dbt: clean, model, test  ->  Python: rates, adjusted model, what-if  ->  CSVs for Power BI
```

1. **Check the data first** (`scripts/data_checks.py`). The key one: `made_sla = true` means the
   target was **met**. It only ever flips true to false, it flips at closure, and slow tickets are
   false while fast ones are true. Details: [`docs/data-decisions.md`](docs/data-decisions.md).
2. **Sample** 5,000 complete incidents (all their events) with a fixed seed. Key rates are within
   one point of the full data.
3. **Model in dbt** (DuckDB): `stg_incident_events` -> `fct_incident_events` (time in each state) and
   `fct_incidents` (one tested row per ticket) -> three small marts for Power BI. 41 data tests.
4. **Analyse in Python** (`analysis/analyse.py`): miss rate by priority, category, team, handovers,
   reopening and waiting, with 95% ranges; where time builds up by state; a logistic regression to
   compare like with like, with bootstrap ranges.
5. **Size the fixes** (`analysis/build_what_if.py`) into an Excel workbook with live formulas.

Metric definitions: [`docs/metrics.md`](docs/metrics.md). Study guide with diagrams:
[`docs/project-manual.md`](docs/project-manual.md). Interview Q&A:
[`docs/interview-prep.md`](docs/interview-prep.md).

### dbt in 60 seconds

dbt is a tool that runs a folder of SQL `select` files in the right order and turns each into a table
in the database. `ref('fct_incidents')` means "the table made by `fct_incidents.sql`", which is how
dbt knows the order. Tests are short YAML lines (`unique`, `not_null`) or SQL files that must return
zero rows. `dbt build` = build every table and run every test. Here the database is DuckDB: a single
file on your laptop, no server or cloud account.

## How to run

Needs Python 3.11 or newer (tested on 3.13). From the repository folder:

```bash
pip install -r requirements.txt
```

```bash
python run_all.py
```

That builds the dbt models, runs all tests, the analysis and the what-if, and writes the Power BI
CSVs. About two minutes. Outputs go to `reports/`, `docs/images/` and `powerbi/data/`.

Optional, full data (44 MB, not committed):

```bash
python scripts/download_full_data.py
```

```bash
python scripts/make_sample.py
```

```bash
python scripts/data_checks.py --full
```

GitHub Actions runs `dbt build` (all models and tests) on every push.

## Dashboard

Two pages in Power BI, built from `powerbi/data/`:
[`powerbi/service_desk_dashboard.pbix`](powerbi/service_desk_dashboard.pbix).
Build guide: [`powerbi/README.md`](powerbi/README.md); DAX measures: [`powerbi/measures.dax`](powerbi/measures.dax).

![Dashboard page 1: where deadlines are missed](docs/images/powerbi_page1.png)

From June 2016 each month has fewer than 25 tickets, so ignore the swings in the monthly line after May.

![Dashboard page 2: where time builds up and what to fix](docs/images/powerbi_page2.png)

*This screenshot shows the fix estimates from before month was added as a control, with a "per year"
title. The current figures are in the "Fix first" table above. To update: open the .pbix,
Home > Refresh, retitle the chart "... avoided (about 3 months of tickets)", and retake the screenshot.*

## Repository map

| Folder | What's in it |
|---|---|
| `data/sample/` | the 5,000-incident sample (gzipped CSV) |
| `scripts/` | download, sample, data checks, Power BI export |
| `dbt/` | dbt project: models, tests, custom test macro |
| `analysis/` | analysis and what-if scripts |
| `reports/` | generated tables, `results.json`, data checks, Excel what-if |
| `powerbi/` | dashboard file, CSVs, DAX, build guide |
| `docs/` | summary, decisions, metrics, manual, interview prep, charts |

## Limits

- **Linked to, not caused by.** Observational data. Harder tickets may both need more handovers and
  take longer; ticket difficulty isn't recorded.
- **Critical and High** tickets are almost all marked missed even when fixed in under 4 hours, so
  their target can't be read from this data. They are excluded from the model (2.4% of tickets).
- **No staff hours or client names**, so this shows where delays build up, not how many people to hire.
- The real SLA targets, and whether the clock pauses while waiting on users, are unknown.
- The `knowledge` flag (UCI: "a knowledge base document was used to resolve the incident") is
  strongly linked to missing (odds ratio 3.9). It may simply mark harder tickets, so it is used only
  as a control, not as a finding.
- The log is about 3 months of tickets: 98% were opened March-May 2016 (dates run to Feb 2017, but
  later months have only a handful of tickets). What-if counts scale the sample to the full log.
- March 2016 misses about three times as often as April and May, and the data doesn't say why
  (a backlog, a system change?). Month is a control in the model.
- Team, category and people are anonymised codes ("Group 70"), so fixes are about process, not names.

## Data credit

Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched event log*
[Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C57S4H.
Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The sample in `data/sample/`
is a subset of this dataset; no values were changed.
