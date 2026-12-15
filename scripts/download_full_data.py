"""Download the full UCI incident event log into data/raw/ (about 44 MB, gitignored).

Only needed to rebuild the sample or the sample-vs-full comparison.
The committed sample in data/sample/ is enough to run everything else.
"""
import io
import urllib.request
import zipfile
from pathlib import Path

URL = ("https://archive.ics.uci.edu/static/public/498/"
       "incident+management+process+enriched+event+log.zip")
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"

OUT.mkdir(parents=True, exist_ok=True)
print(f"Downloading {URL}")
with urllib.request.urlopen(URL) as resp:
    zipfile.ZipFile(io.BytesIO(resp.read())).extract("incident_event_log.csv", OUT)
print(f"Saved {OUT / 'incident_event_log.csv'}")
