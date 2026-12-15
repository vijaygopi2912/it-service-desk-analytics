# Interview prep

Likely questions, with short plain-English answers. Every number comes from `reports/`.
This is a personal project on public data, built with AI assistance; be ready to say so and to
explain each decision in your own words.

## The 30-second version

> "I took a public ServiceNow incident log from an anonymous IT company, about 25,000 tickets.
> I asked why tickets miss their deadlines. About a third of routine tickets miss. The misses are
> linked to three things: handovers between teams, waiting on the user, and tickets sitting
> unpicked for over a day. I modelled it in dbt with tests, checked the gaps hold up when you compare
> like with like, and sized three fixes. Routing right first time and chasing users faster come out
> about level: each roughly 300 to 900 fewer missed deadlines over three months, out of about 8,700."

## The data

**Q: What is the dataset?**
An event log from a ServiceNow instance: one row every time a ticket is updated. 141,712 rows,
24,918 tickets. Dates run from Feb 2016 to Feb 2017, but 98% of tickets were opened March-May 2016,
so it's really about 3 months of tickets. Public on UCI under CC BY 4.0. Teams, people
and categories are coded ("Group 70"), and there are no staff hours or client names.

**Q: Why a sample?**
To keep the repo small and fast for anyone to run. I sampled 5,000 ticket numbers with a fixed seed
and kept all their events. Sampling rows would have cut tickets in half. The sample's miss rate is
37.4% vs 36.6% in the full data; every key rate is within one point. The comparison is in
`reports/sample_vs_full.csv`.

**Q: How did you know what `made_sla` meant?**
The documentation was ambiguous: "whether the incident exceeded the target SLA". So I tested it.
It only ever changes true to false, never back. It changes at the Closed event. And for Moderate
tickets, 5.9% of those fixed in under 4 hours are false, against 99.8% of those taking over a week.
So true means "met". I also added a dbt test that fails if it ever goes false to true.

**Q: Which row is the ticket's final state?**
The row with the highest `sys_mod_count`. I checked it's always `Closed`: all 24,918 are. There's
a dbt test for that too.

**Q: Why leave out Critical and High?**
They're marked missed almost every time, even when fixed in under 4 hours: 92% of Critical tickets
fixed that fast are still "missed". So I can't tell what target they're measured against. Rather
than guess, I report their rates and model only Moderate and Low, which is 97.6% of tickets.

**Q: What data problems did you find?**
Unknown values coded as `?` (10% of rows have no team); 6.2% of tickets with no resolved date;
a strange state `-100` on 5 rows; 5 tickets with tied update numbers; and a fixed ~5-day gap
between Resolved and Closed, which is an auto-close rule, so I stop the clock at resolution.
No duplicates and no negative durations.

## dbt and the build

**Q: What is dbt and why use it here?**
It runs SQL select statements in dependency order and saves each as a table, with tests next to the
models. It turns the cleaning into readable, version-controlled steps that anyone can rerun with one
command. Here it runs on DuckDB, a database that's just a file, so there's no server.

**Q: Walk me through the models.**
Staging cleans and types the raw log: one row per event. Then two core tables: `fct_incident_events`
works out how long each ticket sat in each state, and `fct_incidents` has one tested row per ticket.
Three small marts feed Power BI.

**Q: What tests did you write?**
41 in total. Standard ones like unique and not-null on the ticket ID, accepted values for priority
and state. A custom generic test, `non_negative`, for counts and hours. And three custom SQL tests:
`made_sla` never recovers, every final event is `Closed`, and no ticket is lost between staging and
the ticket table. GitHub Actions runs them on every push.

**Q: Why define metrics in dbt and not in Power BI?**
So "missed" means the same thing everywhere. Python and Power BI both read `missed_deadline`; they
don't recalculate it.

## The analysis

**Q: What did you find?**
36% of Moderate and Low tickets miss. Handovers: 21% miss with none, 43% with one, 59% with two,
74% with three or more. Waited on the user: 70% vs 27%. Over a day in `New`: 68% vs 27%. Reopened:
78%, but only 51 tickets, so the range is wide (65% to 88%).

**Q: Isn't that just "slow tickets are slow"?**
Partly, which is why I picked events the desk controls (a handover, a wait, a slow pickup) rather
than total hours. And I adjusted: a logistic regression with priority, team, category, month and the
other problems as controls. The gaps shrink but stay big. 3+ handovers vs none goes from +53 points
raw to +24 adjusted.

**Q: How do you explain "adjusted" to a manager?**
"If every ticket had zero handovers but kept everything else the same, the model predicts 29% would
miss. If every ticket had three or more, 54%." That's a like-for-like comparison.

**Q: How did you show uncertainty?**
95% ranges on every rate (Wilson intervals), a flag on groups under 30 tickets, and bootstrap ranges
(300 resamples) on the adjusted effects.

**Q: Can you say handovers cause misses?**
No. It's historical data. A hard ticket might need more handovers and also take longer, and
difficulty isn't recorded. I say "linked to" and recommend a pilot to test it.

**Q: What about teams?**
Among teams with 100+ tickets, miss rates range from 7.5% to 57%. 8.6% of tickets have no team
recorded and 52% of those miss. Team names are anonymised, so I treat that as a lead for the
operations manager, not a finding about people.

**Q: Where does the time go?**
In tickets that missed, 36% of the time before resolution was in `Active`, 28% waiting on the user,
27% still in `New`, and 7% waiting on a vendor. So most of it is waiting, not working.

## The recommendation

**Q: What should be fixed first and why?**
1. Route right first time: 327 to 957 fewer misses over the ~3 months, central 594.
2. Chase user information faster: 331 to 833, central 563.
3. Pick up new tickets within a day: 229 to 621, central 402.
1 and 2 are nearly level. Handovers edge ahead, though their per-ticket effect is smaller, because
46% of tickets have at least one handover. I'd present them as joint first.

**Q: How did you get those numbers?**
Tickets in the log with the problem, times the share a fix would realistically reach (I assumed 25%
to 50%), times the drop in miss chance from the model (with its 95% range). Low end uses the low
values, high end the high ones. It's all in the Excel workbook with live formulas, so anyone can
change the assumptions.

**Q: Why not add the three up?**
They overlap: one ticket can have a handover and wait on the user. Adding would double-count.

**Q: What would you do next with more data?**
Get the real SLA targets and whether the clock pauses. Add staff hours to size staffing. Run a
pilot of fix 1 in a few teams and compare against similar teams.

## Power BI

**Q: Did you build a dashboard?**
Yes, there is a 2-page dashboard in `powerbi/`, with its data, DAX measures and a build guide.
*(Rebuild it once with the guide, so you can explain every visual and answer "how did you build it?" honestly.)*

**Q: Name a DAX measure you wrote.**
`Missed Rate = DIVIDE([Missed Tickets], [Tickets])`. DIVIDE avoids divide-by-zero errors.
`Missed Rate No Problems` uses CALCULATE with three filters to show the baseline.

## Curveballs

**Q: Why is March so much worse?**
Tickets opened in March 2016 missed 59% of the time; April and May about 21%. March also had more
handovers and slower fixes. The data doesn't say why: maybe a backlog when logging started, or a
process change. I didn't guess. I added month as a control so it can't pass itself off as a handover
effect, and I'd ask the business what happened in March.

**Q: Why not "per year"?**
I first labelled the estimates per year because the dates run to Feb 2017. Then the dashboard's
monthly line showed almost nothing after May. 98% of tickets were opened March-May 2016, so the
estimates are per ~3 months. Checking the time coverage early is a lesson I'd keep.

**Q: What would you do differently?**
Get the SLA definition from the business first instead of inferring it. Check whether the SLA clock
pauses in `Awaiting User Info`, because that changes how fix 2 should be designed.

**Q: Why should we trust the sample?**
It's complete tickets, chosen at random with a fixed seed, and every key rate is within one point of
the full data. Anyone can rerun it with `scripts/make_sample.py`.

**Q: What is the `knowledge` flag?**
UCI says it shows whether a knowledge base document was used. It's strongly linked to missing (odds
ratio 3.9), probably because harder tickets need an article. I kept it as a control, not a finding.
