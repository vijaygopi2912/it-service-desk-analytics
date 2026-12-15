"""Build the committed sample: about 5,000 COMPLETE incidents with all their events.

We sample incident numbers (not event rows) with a fixed seed, so every sampled
incident keeps its whole history. Then we compare key rates against the full data.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FULL = ROOT / "data" / "raw" / "incident_event_log.csv"
SAMPLE = ROOT / "data" / "sample" / "incident_events_sample.csv.gz"
SEED, N_INCIDENTS = 42, 5000


def final_rows(events: pd.DataFrame) -> pd.DataFrame:
    """Last event per incident (highest sys_mod_count): the incident's final state."""
    return (events.sort_values(["number", "sys_mod_count"])
                  .groupby("number", as_index=False).tail(1))


def key_rates(events: pd.DataFrame) -> dict:
    last = final_rows(events)
    return {
        "event rows": len(events),
        "incidents": len(last),
        "incidents in scope (Moderate + Low)": last["priority"].isin(["3 - Moderate", "4 - Low"]).sum(),
        "events per incident": len(events) / len(last),
        "missed deadline rate (final made_sla = false)": (last["made_sla"] == False).mean(),  # noqa: E712
        "share priority 3 - Moderate": (last["priority"] == "3 - Moderate").mean(),
        "share with 2+ handovers": (last["reassignment_count"] >= 2).mean(),
        "share reopened": (last["reopen_count"] > 0).mean(),
        "share missing resolved_at": (last["resolved_at"] == "?").mean(),
        "share ever in Awaiting User Info": events.loc[events["incident_state"] == "Awaiting User Info", "number"].nunique() / len(last),
    }


def main() -> None:
    raw = pd.read_csv(FULL, dtype=str, keep_default_na=False)
    full = raw.copy()
    for col in ["sys_mod_count", "reassignment_count", "reopen_count"]:
        full[col] = full[col].astype(int)
    full["made_sla"] = full["made_sla"] == "true"

    numbers = np.sort(full["number"].unique())
    chosen = np.random.default_rng(SEED).choice(numbers, size=N_INCIDENTS, replace=False)
    sample = full[full["number"].isin(chosen)]

    raw_sample = raw[raw["number"].isin(chosen)]  # write the untouched text values
    raw_sample.to_csv(SAMPLE, index=False, compression={"method": "gzip", "mtime": 0})

    comp = pd.DataFrame({"full data": key_rates(full), "sample": key_rates(sample)})
    comp["difference"] = comp["sample"] - comp["full data"]
    out = ROOT / "reports" / "sample_vs_full.csv"
    comp.round(4).to_csv(out, index_label="measure")
    print(comp.round(4).to_string())
    print(f"\nWrote {SAMPLE} ({len(raw_sample)} rows) and {out}")


if __name__ == "__main__":
    main()
