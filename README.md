# posting-window

How long do summer internship postings stay open, and how often should you check for new ones?

I followed 6,369 Summer 2027 tech postings from the day they appeared, between August 1 and December 28, 2026.

![charts](results/charts.png)

## What I found

- Half of postings are gone after 41 days. 17% are gone within a week.
- When it was posted matters more than the type of role. August postings had a median life of 72 days, November ones 31.
- Product roles stay open longest (53 days), software roles close fastest (38).
- Checking once a week means never seeing about 7.5% of postings. Every two days, about 1%.

The one-page version for a career office is in [memo.md](memo.md).

## Why not use the dates in the list?

The [SimplifyJobs list](https://github.com/SimplifyJobs/Summer2027-Internships) has a `date_updated` field that looks like a closing date. It isn't: for closed postings, the median gap to the posting date is under a day. So I took the last version of the list from each day in its git history and recorded which postings were open.

## Method

1. `fetch_snapshots.py` saves one open/closed snapshot per day.
2. `build_cohort.py` runs `cohort.sql` and keeps only postings seen from their first day.
3. `analyze.py` uses Kaplan-Meier curves, because 37% of postings were still open at the end and dropping them would make postings look shorter-lived.

## Limits

- "Closed" means the list marked it closed. The company may have stopped reading applications earlier.
- 13% closed and opened again. I count the last closing. Leaving those out gives a median of 35 days.
- Companies with 50 or more postings could dominate, but without them the median is 40 days.
- It covers US-focused tech roles on one public list, over one season.

## Run it

```
pip install -r requirements.txt
python analyze.py        # uses the included data/cohort.csv
python -m pytest
```

To rebuild the data, follow the steps at the top of `fetch_snapshots.py`, then run `python build_cohort.py src/.github/scripts/listings.json`.
