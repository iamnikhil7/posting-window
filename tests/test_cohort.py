import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from analyze import missed
from build_cohort import build

DAYS = pd.date_range("2026-08-01", "2026-08-10")


def status(**spans):
    """spans: id -> list of day numbers it was open"""
    return pd.DataFrame([{"id": i, "day": d, "is_open": int(d.day in open_)}
                         for i, open_ in spans.items() for d in DAYS])


def posts(**posted):
    return pd.DataFrame([{"id": i, "posted": pd.Timestamp(2026, 8, d), "category": "Product",
                          "company": "X", "title": "Y"} for i, d in posted.items()])


def test_closed_still_open_and_reopened():
    s = status(shut=[3, 4, 5], live=range(3, 11), back=[3, 4, 7])
    r = build(s, posts(shut=3, live=3, back=3)).set_index("id")
    assert (r.days_open["shut"], r.closed["shut"], r.reopened["shut"]) == (3, True, False)
    assert (r.days_open["live"], r.closed["live"]) == (8, False)
    assert (r.days_open["back"], r.closed["back"], r.reopened["back"]) == (5, True, True)


def test_unknown_start_is_dropped():
    s = status(before=range(1, 6), late=[6, 7])
    assert build(s, posts(before=1, late=1)).empty


def test_missed():
    d, closed = pd.Series([1, 7, 2]), pd.Series([True, True, False])
    assert abs(missed(d, closed, 7) - (6 / 7) / 3) < 1e-9
    assert missed(d, closed, 1) == 0
