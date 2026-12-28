"""How long do postings stay open, and what does checking less often cost?"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test

INK, MUTED = "#1f2937", "#6b7280"


def closed_by(km, day):
    return 1 - float(km.predict(day))


def summarise(df, by):
    out = []
    for name, g in df.groupby(by):
        if len(g) < 50:
            continue
        km = KaplanMeierFitter().fit(g.days_open, g.closed)
        # only report a window the group has been watched long enough to see
        seen = (df.last_open.max() - g.first_open.min()).days
        out.append({by: str(name), "postings": len(g),
                    "median_days_open": km.median_survival_time_,
                    "closed_by_day_7": closed_by(km, 7) if seen >= 7 else np.nan,
                    "closed_by_day_30": closed_by(km, 30) if seen >= 30 else np.nan})
    return pd.DataFrame(out)


def missed(days_open, closed, every):
    """Share of postings that open and close between two checks, `every` days apart.

    A posting open for d days is missed with chance (every - d) / every when d < every.
    Postings still open count as seen, so this is a low estimate.
    """
    d = days_open.where(closed, np.inf)
    return float(np.clip((every - d) / every, 0, None).mean())


def main():
    c = pd.read_csv("data/cohort.csv", parse_dates=["first_open", "last_open"])
    c["month"] = c.first_open.dt.to_period("M").astype(str)
    km = KaplanMeierFitter().fit(c.days_open, c.closed)

    curve = pd.DataFrame({"day": [1, 3, 7, 14, 21, 30, 45, 60, 90]})
    curve["closed"] = [closed_by(km, d) for d in curve.day]
    curve.to_csv("results/closed_by_day.csv", index=False, float_format="%.3f")
    cat, mon = summarise(c, "category"), summarise(c, "month")
    cat.to_csv("results/by_category.csv", index=False, float_format="%.3f")
    mon.to_csv("results/by_month.csv", index=False, float_format="%.3f")
    # only postings with two weeks of follow-up, so every one had time to be missed
    old = c[c.first_open <= c.last_open.max() - pd.Timedelta(days=14)]
    checks = pd.DataFrame({"check_every_days": [1, 2, 3, 7, 14]})
    checks["missed"] = [missed(old.days_open, old.closed, n) for n in checks.check_every_days]
    checks.to_csv("results/missed_by_check_interval.csv", index=False, float_format="%.3f")

    p_cat = multivariate_logrank_test(c.days_open, c.category, c.closed).p_value
    p_mon = multivariate_logrank_test(c.days_open, c.month, c.closed).p_value
    # robustness: drop companies with 50+ postings, and drop anything that reopened
    big = c.company.value_counts()
    small = c[~c.company.isin(big[big >= 50].index)]
    once = c[~c.reopened]
    med = lambda d: KaplanMeierFitter().fit(d.days_open, d.closed).median_survival_time_
    print(f"n={len(c)}  median={km.median_survival_time_:.0f} days  "
          f"log-rank p: category {p_cat:.1e}, month {p_mon:.1e}")
    print(f"median without large posters {med(small):.0f} (n={len(small)}), "
          f"without reopened {med(once):.0f} (n={len(once)})")
    for t in (curve, cat, mon, checks):
        print("\n" + t.round(3).to_string(index=False))

    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    colors = {"2026-08": "#93c5fd", "2026-09": "#3b82f6", "2026-10": "#f59e0b", "2026-11": "#b45309"}
    ends = {}
    for m, col in colors.items():
        g = c[c.month == m]
        k = KaplanMeierFitter().fit(g.days_open, g.closed)
        x = np.arange(0, 41)
        y = [float(k.predict(i)) * 100 for i in x]
        ax[0].plot(x, y, color=col, lw=2, label=pd.Period(m).strftime("%B"))
    ax[0].set(title="Autumn postings close faster than August ones", xlabel="Days since posting",
              ylabel="Still open (%)", ylim=(0, 100), xlim=(0, 40))
    ax[0].legend(title="Posted in", frameon=False, loc="lower left")
    ax[1].bar(checks.check_every_days.astype(str), checks.missed * 100, color="#3b82f6", width=.6)
    for i, v in enumerate(checks.missed * 100):
        ax[1].text(i, v + .3, f"{v:.1f}%", ha="center", color=INK)
    ax[1].set(title="Postings you never see, by how often you look", xlabel="Days between checks",
              ylabel="Missed (%)", ylim=(0, 17))
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
        a.tick_params(colors=MUTED)
        a.title.set_color(INK)
    fig.tight_layout()
    fig.savefig("results/charts.png", dpi=150)


if __name__ == "__main__":
    main()
