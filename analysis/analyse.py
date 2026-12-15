"""Why do tickets miss their deadlines, and what should be fixed first?

Reads the dbt-built DuckDB file and writes:
  reports/results.json        every headline number used in the docs
  reports/tables/*.csv        the full tables behind each number
  docs/images/*.png           the charts

Scope: Moderate and Low priority tickets (96% of tickets). For Critical and High,
made_sla is false even for tickets fixed within 4 hours, so their target can't be
read from this data (see docs/data-decisions.md). They are shown, not modelled.

Language: we say "linked to", never "caused by". This is observational data.
"""
import json
from pathlib import Path

import duckdb
import matplotlib
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportion_confint

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "service_desk.duckdb"
TABLES = ROOT / "reports" / "tables"
IMAGES = ROOT / "docs" / "images"
SEED, N_BOOT, SMALL_GROUP = 7, 300, 30

# chart style: one blue for data, orange to highlight, grey for context
BLUE, ORANGE, GREY, INK, INK2 = "#257de0", "#f47230", "#b3b3b3", "#191919", "#666666"
plt.rcParams.update({
    "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": GREY, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
})


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    con = duckdb.connect(str(DB), read_only=True)
    inc = con.sql("select * from fct_incidents order by incident_id").df()  # fixed order keeps the bootstrap reproducible
    states = con.sql("select * from mart_state_time order by all").df()
    return inc, states


def rate_table(df: pd.DataFrame, col: str, label: str) -> pd.DataFrame:
    """Missed-deadline rate per group, with a 95% Wilson interval and a small-group flag."""
    g = df.groupby(col, observed=True)["missed_deadline"].agg(incidents="size", missed="sum").reset_index()
    g["missed_rate"] = g["missed"] / g["incidents"]
    lo, hi = proportion_confint(g["missed"], g["incidents"], alpha=0.05, method="wilson")
    g["ci_low"], g["ci_high"] = lo, hi
    g["small_group"] = g["incidents"] < SMALL_GROUP
    g.insert(0, "dimension", label)
    return g.rename(columns={col: "segment"})


def top_n(s: pd.Series, n: int = 10) -> pd.Series:
    keep = s.value_counts().index[:n]
    return s.where(s.isin(keep), "Other")


FORMULA = ("missed_deadline ~ C(handover_band) + ever_awaiting_user + waited_over_day_in_new"
           " + was_reopened + C(priority) + C(team) + C(cat) + C(month) + knowledge_flag")

# The three things a service desk can act on, and how each is switched "off" in the what-if.
FIXES = {
    "handovers": ("Route tickets to the right team first time", lambda d: d["handover_band"] != "0",
                  lambda d: d.assign(handover_band="0")),
    "waiting_on_user": ("Chase missing user information faster", lambda d: d["ever_awaiting_user"],
                        lambda d: d.assign(ever_awaiting_user=False)),
    "slow_pickup": ("Pick up new tickets within a day", lambda d: d["waited_over_day_in_new"],
                    lambda d: d.assign(waited_over_day_in_new=False)),
}


def fit(d: pd.DataFrame):
    return smf.logit(FORMULA, d).fit(disp=0)


def model_effects(m, d: pd.DataFrame) -> dict:
    """Plain-language effects from one fitted model.

    standardised rates: the average predicted miss rate if EVERY ticket had a given value,
    holding all its other features as they are. This is the "adjusted" rate.
    fix reduction: for tickets that have the problem, the average drop in predicted
    miss probability if the problem were removed.
    """
    out = {}
    for band in ["0", "1", "2", "3+"]:
        out[f"adj_rate_handovers_{band}"] = m.predict(d.assign(handover_band=band)).mean()
    for col in ["ever_awaiting_user", "waited_over_day_in_new", "was_reopened"]:
        out[f"adj_rate_{col}_no"] = m.predict(d.assign(**{col: False})).mean()
        out[f"adj_rate_{col}_yes"] = m.predict(d.assign(**{col: True})).mean()
    for key, (_, has_problem, remove) in FIXES.items():
        a = d[has_problem(d)]
        out[f"fix_{key}_reduction"] = (m.predict(a) - m.predict(remove(a))).mean()
    return out


def main() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    inc, states = load()
    res: dict = {}

    # ---------- whole sample ----------
    res["incidents_all"] = len(inc)
    res["missed_rate_all"] = inc["missed_deadline"].mean()
    pr = rate_table(inc, "priority", "Priority")
    pr.round(6).to_csv(TABLES / "missed_by_priority.csv", index=False)
    res["priority"] = pr.set_index("segment")[["incidents", "missed_rate"]].to_dict("index")

    # ---------- in-scope tickets ----------
    d = inc[inc["is_in_scope_priority"]].copy()
    d["team"] = top_n(d["assignment_group"])
    d["cat"] = top_n(d["category"])
    # month opened: March 2016 misses far more than April/May, so compare like with like on month too.
    # 98% of tickets open in March-May 2016; the few other months are grouped.
    d["month"] = d["opened_month"].dt.strftime("%Y-%m").where(
        d["opened_month"].between("2016-03-01", "2016-05-01"), "other")
    res["incidents_in_scope"] = len(d)
    res["share_in_scope"] = len(d) / len(inc)
    res["missed_in_scope"] = int(d["missed_deadline"].sum())
    res["missed_rate_in_scope"] = d["missed_deadline"].mean()
    res["median_hours_to_resolve_met"] = d.loc[d["met_deadline"], "hours_to_resolve"].median()
    res["median_hours_to_resolve_missed"] = d.loc[~d["met_deadline"], "hours_to_resolve"].median()

    d["reopened"] = np.where(d["was_reopened"], "Reopened", "Not reopened")
    d["waited_user"] = np.where(d["ever_awaiting_user"], "Waited on user", "Never waited on user")
    d["slow_new"] = np.where(d["waited_over_day_in_new"], "Over a day in New", "Under a day in New")
    raw = pd.concat([
        rate_table(d, "handover_band", "Handovers"),
        rate_table(d, "reopened", "Reopened"),
        rate_table(d, "waited_user", "Waited on user"),
        rate_table(d, "slow_new", "Over a day in New"),
        rate_table(d, "category", "Category"),
        rate_table(d, "assignment_group", "Team"),
    ])
    raw.round(6).to_csv(TABLES / "missed_by_driver_in_scope.csv", index=False)
    for _, r in raw[raw["dimension"].isin(["Handovers", "Reopened", "Waited on user", "Over a day in New"])].iterrows():
        res[f"raw::{r['dimension']}::{r['segment']}"] = {
            "incidents": int(r["incidents"]), "missed_rate": r["missed_rate"],
            "ci_low": r["ci_low"], "ci_high": r["ci_high"]}

    teams = raw[(raw["dimension"] == "Team")].sort_values("incidents", ascending=False)
    big = teams[teams["incidents"] >= 100]
    res["teams_with_100_plus"] = len(big)
    res["team_rate_range_100_plus"] = [big["missed_rate"].min(), big["missed_rate"].max()]
    res["share_no_team_recorded"] = (d["assignment_group"] == "Unknown").mean()

    # ---------- where waiting time builds up ----------
    s = states[states["is_in_scope_priority"]]
    piv = s.pivot_table(index="incident_state", columns="deadline_outcome", values="total_hours", aggfunc="sum").fillna(0)
    piv["share_of_missed_hours"] = piv["Missed"] / piv["Missed"].sum()
    piv["share_of_met_hours"] = piv["Met"] / piv["Met"].sum()
    piv = piv.sort_values("Missed", ascending=False)
    piv.round(6).to_csv(TABLES / "waiting_hours_by_state.csv")
    res["share_of_missed_hours_by_state"] = piv["share_of_missed_hours"].to_dict()
    res["share_of_missed_hours_not_active"] = 1 - piv.loc["Active", "share_of_missed_hours"]
    res["hours_before_resolution_missed_total"] = piv["Missed"].sum()
    res["hours_before_resolution_met_total"] = piv["Met"].sum()

    # ---------- adjusted model ----------
    m = fit(d)
    res["model_n"] = int(m.nobs)
    res["model_pseudo_r2"] = m.prsquared
    ors = pd.DataFrame({"odds_ratio": np.exp(m.params), "ci_low": np.exp(m.conf_int()[0]),
                        "ci_high": np.exp(m.conf_int()[1]), "p_value": m.pvalues})
    ors.round(6).to_csv(TABLES / "model_odds_ratios.csv", index_label="term")

    point = model_effects(m, d)
    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(N_BOOT):
        b = d.sample(len(d), replace=True, random_state=rng.integers(1 << 31))
        try:
            boots.append(model_effects(fit(b), b))
        except Exception:  # a resample can leave a rare category with no variation
            continue
    boots = pd.DataFrame(boots)
    eff = pd.DataFrame({"estimate": pd.Series(point),
                        "ci_low": boots.quantile(0.025), "ci_high": boots.quantile(0.975)})
    eff.round(6).to_csv(TABLES / "adjusted_effects.csv", index_label="measure")
    res["bootstrap_reps_used"] = len(boots)
    res["adjusted"] = eff.to_dict("index")

    # ---------- inputs for the what-if workbook ----------
    # scale sample counts up to the full log (98% of tickets opened March-May 2016): full in-scope incidents / sample in-scope incidents
    full_in_scope = int(pd.read_csv(ROOT / "reports" / "sample_vs_full.csv", index_col=0)
                        .loc["incidents in scope (Moderate + Low)", "full data"])
    scale = full_in_scope / len(d)
    fixes = []
    for key, (name, has_problem, _) in FIXES.items():
        affected = int(has_problem(d).sum())
        e = eff.loc[f"fix_{key}_reduction"]
        fixes.append({"fix": key, "name": name, "affected_in_sample": affected,
                      "affected_full_data": round(affected * scale),
                      "reduction_low": e["ci_low"], "reduction_mid": e["estimate"], "reduction_high": e["ci_high"]})
    fx = pd.DataFrame(fixes)
    fx.round(6).to_csv(TABLES / "fix_inputs.csv", index=False)
    res["full_data_in_scope_incidents"] = full_in_scope
    res["fix_inputs"] = fx.set_index("fix").to_dict("index")

    # overlap between the three problems (so estimates are not added up)
    flags = pd.DataFrame({k: v[1](d) for k, v in FIXES.items()})
    res["share_with_any_problem"] = flags.any(axis=1).mean()
    res["share_missed_with_any_problem"] = flags[d["missed_deadline"] == 1].any(axis=1).mean()

    (ROOT / "reports" / "results.json").write_text(json.dumps(rounded(res), indent=2))
    charts(d, pr, raw, piv, eff)
    print(json.dumps({k: v for k, v in res.items() if not isinstance(v, dict)}, indent=2, default=float))


def rounded(obj):
    """Round to 6 decimals so reruns give identical files (sums in DuckDB can differ in the last digit)."""
    if isinstance(obj, dict):
        return {k: rounded(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v) for v in obj]
    if isinstance(obj, (float, np.floating)):
        return round(float(obj), 6)
    if isinstance(obj, np.integer):
        return int(obj)
    return obj


def pct(x: float) -> str:
    return f"{x:.0%}"


def bar_with_ci(ax, labels, rates, lo, hi, colors, ns):
    y = np.arange(len(labels))[::-1]
    ax.barh(y, rates, color=colors, height=0.6)
    ax.errorbar(rates, y, xerr=[rates - lo, hi - rates], fmt="none", ecolor=INK2, capsize=3, lw=1)
    for yi, r, h, n in zip(y, rates, hi, ns):
        ax.text(h + 0.015, yi, f"{pct(r)}  (n={n:,})", va="center", color=INK, fontsize=10)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 1.15)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.grid(axis="x", color="#eeeeee")
    ax.set_axisbelow(True)


def charts(d, pr, raw, piv, eff) -> None:
    # 1. headline: handovers
    h = raw[raw["dimension"] == "Handovers"].set_index("segment").loc[["0", "1", "2", "3+"]]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    bar_with_ci(ax, [f"{s} handover{'s' if s != '1' else ''}" for s in h.index], h["missed_rate"].values,
                h["ci_low"].values, h["ci_high"].values, [GREY, BLUE, BLUE, ORANGE], h["incidents"].values)
    ax.set_title("Every handover is linked to more missed deadlines")
    ax.set_xlabel("Share of tickets that missed their deadline (bars: 95% range)")
    fig.text(0.01, 0.01, "Moderate and Low priority tickets, sample of 5,000 incidents. UCI incident event log.",
             fontsize=8, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(IMAGES / "missed_by_handovers.png", dpi=150)
    plt.close(fig)

    # 2. by priority
    p = pr.set_index("segment").sort_index()
    fig, ax = plt.subplots(figsize=(8, 3.2))
    bar_with_ci(ax, p.index, p["missed_rate"].values, p["ci_low"].values, p["ci_high"].values,
                [ORANGE, ORANGE, BLUE, BLUE], p["incidents"].values)
    ax.set_title("Almost every Critical and High ticket is marked as missed")
    ax.set_xlabel("Share of tickets that missed their deadline (bars: 95% range)")
    fig.tight_layout()
    fig.savefig(IMAGES / "missed_by_priority.png", dpi=150)
    plt.close(fig)

    # 3. where time builds up (missed tickets)
    w = piv[piv["share_of_missed_hours"] >= 0.005].sort_values("share_of_missed_hours")
    fig, ax = plt.subplots(figsize=(8, 3.4))
    colors = [ORANGE if st in ("New", "Awaiting User Info") else BLUE for st in w.index]
    ax.barh(w.index, w["share_of_missed_hours"], color=colors, height=0.6)
    for i, (v, hrs) in enumerate(zip(w["share_of_missed_hours"], w["Missed"])):
        ax.text(v + 0.01, i, f"{pct(v)}  ({hrs:,.0f} h)", va="center", fontsize=10, color=INK)
    ax.set_xlim(0, max(w["share_of_missed_hours"]) * 1.35)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    waiting = 1 - piv.loc["Active", "share_of_missed_hours"]
    ax.set_title(f"{pct(waiting)} of a missed ticket's time is spent outside 'Active' work")
    ax.set_xlabel("Share of hours before resolution, in tickets that missed (orange: targeted by fixes 2 and 3)")
    fig.tight_layout()
    fig.savefig(IMAGES / "waiting_time_by_state.png", dpi=150)
    plt.close(fig)

    # 4. raw vs adjusted gap
    rows = [("Waited on user", "raw::Waited on user::Waited on user", "raw::Waited on user::Never waited on user",
             "adj_rate_ever_awaiting_user_yes", "adj_rate_ever_awaiting_user_no"),
            ("Over a day in New", "raw::Over a day in New::Over a day in New", "raw::Over a day in New::Under a day in New",
             "adj_rate_waited_over_day_in_new_yes", "adj_rate_waited_over_day_in_new_no"),
            ("3+ handovers vs 0", "raw::Handovers::3+", "raw::Handovers::0",
             "adj_rate_handovers_3+", "adj_rate_handovers_0"),
            ("Reopened", "raw::Reopened::Reopened", "raw::Reopened::Not reopened",
             "adj_rate_was_reopened_yes", "adj_rate_was_reopened_no")]
    resj = json.loads((ROOT / "reports" / "results.json").read_text())
    labels, raw_gap, adj_gap, adj_lo, adj_hi = [], [], [], [], []
    for lab, ry, rn, ay, an in rows:
        labels.append(lab)
        raw_gap.append(resj[ry]["missed_rate"] - resj[rn]["missed_rate"])
        # interval of the difference, from the same bootstrap
        adj_gap.append(eff.loc[ay, "estimate"] - eff.loc[an, "estimate"])
    y = np.arange(len(labels))[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(y + 0.18, raw_gap, height=0.34, color=GREY, label="Raw gap")
    ax.barh(y - 0.18, adj_gap, height=0.34, color=BLUE, label="Adjusted gap (like-for-like)")
    for yi, r, a in zip(y, raw_gap, adj_gap):
        ax.text(r + 0.01, yi + 0.18, f"+{r * 100:.0f} pts", va="center", fontsize=9, color=INK2)
        ax.text(a + 0.01, yi - 0.18, f"+{a * 100:.0f} pts", va="center", fontsize=9, color=INK)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, max(raw_gap) * 1.25)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_title("Gaps shrink after adjusting, but all stay large")
    ax.set_xlabel("Extra missed-deadline rate vs tickets without the problem (percentage points)")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    fig.tight_layout()
    fig.savefig(IMAGES / "raw_vs_adjusted.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
