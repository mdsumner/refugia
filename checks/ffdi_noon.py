"""Does the time of day explain why CEMS's FFDI rises less than ours? Ours from the day's extremes
(the main run), ours from the weather at 12:00 local time (gadi/ffdi_daily.py with
FFDI_WEATHER=noon, as CEMS takes it) and CEMS, side by side (notes/fire_weather.md, "Noon
weather").

    python3 checks/ffdi_noon.py MAIN_STEM NOON_STEM PAIR_CSV OUT_STEM

MAIN_STEM and NOON_STEM are the OUT_STEMs of checks/ffdi_cems.py run on the main run's and the
noon run's ffdi_025.nc against the same CEMS files (same cells, same days). PAIR_CSV is the noon
job's pair.csv (gadi/ffdi_pair.py: per fire year and variable, means over the land pixels of the
main run, A, and the noon run, B).

Writes OUT_STEM_summary.csv, one row per measure with columns main, noon and cems where they
apply: Tasmania mean FFDI, December-February mean, 99th percentile, days at 12 or more, fire-year
means trend, cumulative FFDI and its trend (absolute and percent of the mean a decade), the
per-cell relative trend (median, 10th and 90th percentiles, share of cells rising), and the
correlation across cells of the relative trends for each pair (Pearson; Spearman over all cells
and within the west, west of 146 E, and the east). And OUT_STEM_weather.csv: per variable of
PAIR_CSV, the mean and the trend a decade of its fire-year means in the main and noon runs (also
as percent of the mean, except for temperature), and of noon minus main. Prints both.
"""
import sys

import numpy as np
import pandas as pd


def ols_decade(y, x):
    ok = np.isfinite(y)
    return np.polyfit(np.asarray(x, float)[ok], np.asarray(y, float)[ok], 1)[0] * 10


def main(main_stem, noon_stem, pair_csv, out):
    sm = pd.read_csv(main_stem + "_summary.csv").set_index("variable").loc["ffdi"]
    sn = pd.read_csv(noon_stem + "_summary.csv").set_index("variable").loc["ffdi"]
    cm = pd.read_csv(main_stem + "_cells.csv"); cn = pd.read_csv(noon_stem + "_cells.csv")
    if not (np.allclose(cm.lat, cn.lat) and np.allclose(cm.lon, cn.lon) and (cm.npix == cn.npix).all()):
        sys.exit("the two cells files do not hold the same cells")
    # CEMS is the same in both files (same cells, same days): check, then take it from the main one
    if not (np.allclose(sm.mean_cems, sn.mean_cems) and np.allclose(cm.cffdi_cems, cn.cffdi_cems)):
        sys.exit("the two runs were compared with different CEMS data or days")
    rows = []
    def add(measure, main=np.nan, noon=np.nan, cems=np.nan):
        rows.append(dict(measure=measure, main=main, noon=noon, cems=cems))
    add("FFDI mean", sm.mean_ours, sn.mean_ours, sm.mean_cems)
    add("FFDI December-February mean", sm.mean_dec_feb_ours, sn.mean_dec_feb_ours, sm.mean_dec_feb_cems)
    add("FFDI 99th percentile", sm.p99_ours, sn.p99_ours, sm.p99_cems)
    add("share of cell-days FFDI >= 12", sm.share_ge12_days_ours, sn.share_ge12_days_ours, sm.share_ge12_days_cems)
    add("share of cell-days FFDI = 0", sm.share_zero_days_ours, sn.share_zero_days_ours, sm.share_zero_days_cems)
    add("daily r with CEMS, Tasmania means", sm.r_tasmania_lag0, sn.r_tasmania_lag0)
    add("daily r with CEMS, per cell (median)", sm.r_daily_cell_median, sn.r_daily_cell_median)
    add("fire-year means r with CEMS", sm.r_fire_year_means, sn.r_fire_year_means)
    add("fire-year means trend, % of mean a decade", sm.fire_year_mean_trend_pct_decade_ours,
        sn.fire_year_mean_trend_pct_decade_ours, sm.fire_year_mean_trend_pct_decade_cems)
    add("cumulative FFDI a fire year, Tasmania", sm.cffdi_tasmania_ours, sn.cffdi_tasmania_ours, sm.cffdi_tasmania_cems)
    add("cumulative FFDI trend a decade", sm.cffdi_trend_decade_tasmania_ours, sn.cffdi_trend_decade_tasmania_ours,
        sm.cffdi_trend_decade_tasmania_cems)
    add("cumulative FFDI trend, % of mean a decade", sm.cffdi_rel_trend_decade_tasmania_ours,
        sn.cffdi_rel_trend_decade_tasmania_ours, sm.cffdi_rel_trend_decade_tasmania_cems)
    rel = {"main": cm.cffdi_rel_trend_decade_ours, "noon": cn.cffdi_rel_trend_decade_ours,
           "cems": cm.cffdi_rel_trend_decade_cems}
    add("per-cell relative trend, median", *(rel[k].median() for k in ("main", "noon", "cems")))
    add("per-cell relative trend, 10th percentile", *(rel[k].quantile(0.1) for k in ("main", "noon", "cems")))
    add("per-cell relative trend, 90th percentile", *(rel[k].quantile(0.9) for k in ("main", "noon", "cems")))
    add("share of cells rising", *((rel[k] > 0).mean() for k in ("main", "noon", "cems")))
    add("cells", len(cm), len(cn), len(cm))
    west = cm.lon < 146
    for a, b in (("main", "noon"), ("noon", "cems"), ("main", "cems")):
        x, y = rel[a], rel[b]
        rows.append(dict(measure=f"relative trend across cells, {a} against {b}",
                         pearson=np.corrcoef(x, y)[0, 1], spearman=x.rank().corr(y.rank()),
                         spearman_west=x[west].rank().corr(y[west].rank()),
                         spearman_east=x[~west].rank().corr(y[~west].rank())))
    s = pd.DataFrame(rows)

    p = pd.read_csv(pair_csv)
    w = []
    for v, g in p.groupby("variable", sort=False):
        g = g.sort_values("fire_year"); x = g.fire_year
        ta, tb, td = ols_decade(g.mean_a, x), ols_decade(g.mean_b, x), ols_decade(g.diff_mean, x)
        w.append(dict(variable=v, fire_years=f"{x.min()}-{x.max()}", source_a=g.source_a.iloc[0],
                      source_b=g.source_b.iloc[0], mean_main=g.mean_a.mean(), mean_noon=g.mean_b.mean(),
                      trend_decade_main=ta, trend_decade_noon=tb, trend_decade_noon_minus_main=td,
                      # not for temperature: a percent of a mean in degrees C has no meaning
                      trend_pct_decade_main=np.nan if v == "tasmax" else 100 * ta / g.mean_a.mean(),
                      trend_pct_decade_noon=np.nan if v == "tasmax" else 100 * tb / g.mean_b.mean(),
                      r_daily_median=g.r.median()))
    w = pd.DataFrame(w)
    s.to_csv(out + "_summary.csv", index=False, float_format="%.4g")
    w.to_csv(out + "_weather.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200); pd.set_option("display.max_columns", 20)
    print(s.to_string(index=False, float_format=lambda v: f"{v:.3f}", na_rep=""))
    print()
    print(w.drop(columns=["source_a", "source_b"]).to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print("wrote", out + "_summary.csv", "and", out + "_weather.csv")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
