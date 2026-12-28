"""Join snapshots and posting details, write data/cohort.csv. Usage: python build_cohort.py listings.json"""
import glob
import gzip
import json
import pathlib
import sys

import duckdb
import pandas as pd


def load_status(pattern="data/snaps/*.json.gz"):
    frames = []
    for f in sorted(glob.glob(pattern)):
        x = pd.DataFrame(json.load(gzip.open(f)), columns=["id", "is_open"])
        x["day"] = pd.Timestamp(pathlib.Path(f).name[:10])
        frames.append(x)
    # a posting can appear twice in one snapshot; open wins
    return pd.concat(frames).groupby(["id", "day"], as_index=False).is_open.max()


def load_postings(path):
    p = pd.DataFrame(json.load(open(path)))
    p["posted"] = pd.to_datetime(p.date_posted, unit="s").dt.normalize()
    p["category"] = p.category.replace({"Software Engineering": "Software"})
    return p.rename(columns={"company_name": "company"})[
        ["id", "posted", "category", "company", "title"]].drop_duplicates("id")


def build(status, postings):
    con = duckdb.connect()
    con.register("status_raw", status)
    con.register("postings_raw", postings)
    con.execute("CREATE VIEW status AS SELECT id, day::DATE AS day, is_open FROM status_raw")
    con.execute("CREATE VIEW postings AS SELECT * REPLACE (posted::DATE AS posted) FROM postings_raw")
    return con.execute(pathlib.Path(__file__).with_name("cohort.sql").read_text()).df()


if __name__ == "__main__":
    c = build(load_status(), load_postings(sys.argv[1]))
    c.to_csv("data/cohort.csv", index=False)
    print(f"{len(c)} postings, {c.closed.mean():.0%} closed, {c.reopened.mean():.0%} reopened at least once")
