"""Rebuild the daily open/closed status of every Summer 2027 posting.

The public list only stores today's status, and its date_updated field is not a
closing date. The git history has the real answer: take the last commit of each
day, read listings.json as it was, and keep (day, id, open).

Usage:
  git clone --filter=blob:none --no-checkout --single-branch -b dev \
      https://github.com/SimplifyJobs/Summer2027-Internships.git src
  python fetch_snapshots.py src
"""
import concurrent.futures as cf
import datetime as dt
import gzip
import json
import pathlib
import subprocess
import sys
import urllib.request

PATH = ".github/scripts/listings.json"
RAW = "https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/{}/" + PATH
START = "2026-08-01"
OUT = pathlib.Path("data/snaps")


def last_commit_per_day(repo):
    log = subprocess.check_output(
        ["git", "-C", repo, "log", "--format=%H %ct", "--", PATH], text=True)
    days = {}
    for line in log.splitlines():  # newest first, so the first one seen wins
        sha, ts = line.split()
        day = dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).date().isoformat()
        if day >= START:
            days.setdefault(day, sha)
    return days


def is_summer_2027(row):
    return any("Summer" in t and "2027" in t for t in row.get("terms") or [])


def save_day(item):
    day, sha = item
    target = OUT / f"{day}.json.gz"
    if target.exists():
        return
    with urllib.request.urlopen(RAW.format(sha), timeout=60) as r:
        rows = json.load(r)
    keep = [[r["id"], int(r["active"] and r.get("is_visible", True))]
            for r in rows if is_summer_2027(r)]
    with gzip.open(target, "wt") as f:
        json.dump(keep, f)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    days = last_commit_per_day(sys.argv[1])
    with cf.ThreadPoolExecutor(8) as pool:
        list(pool.map(save_day, days.items()))
    print(f"{len(days)} daily snapshots in {OUT}")
