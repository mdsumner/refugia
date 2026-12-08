"""ACORN-SAT daily station temperatures to annual means, for the national AGCD check.

    python3 -I sources/acorn_sat.py [outdir] [version]

ACORN-SAT (Australian Climate Observations Reference Network - Surface Air Temperature) is the
Bureau of Meteorology's homogenised daily Tmax and Tmin at 112 stations. AGCD v1, which the
thermal holdouts use, is an analysis of unhomogenised station data, so the two differ where
station moves and instrument changes left steps (notes/national.md).

Reads, anonymously (standard library only):

  ftp://ftp.bom.gov.au/anon/home/ncc/www/change/ACORN_SAT_daily/acorn_sat_v<version>_daily_<var>.tar.gz
  https://www.bom.gov.au/climate/data/acorn-sat/stations/data/acorn_sat_sites.csv

(version 2.7.0 by default, data to 31 December 2025; the BoM site's station list, as its station
catalogue uses). The archives are read in memory, never unpacked to disk.

Writes <outdir>/acorn_sat_v<version>_annual.csv (default outdir data/acorn_sat), one row per
station, variable and year:

  stn_num, stn_name, lat, lon, elevation, var (tmax, tmin), year, days (valid days),
  months (valid months), value (deg C, NA unless all 12 months are valid)

A month is valid with at most 10 days missing (the Bureau's rule for ACORN-SAT monthly means);
the annual value is the mean of the 12 monthly means.
"""

import calendar
import csv
import io
import os
import sys
import tarfile
import urllib.request

FTP = "ftp://ftp.bom.gov.au/anon/home/ncc/www/change/ACORN_SAT_daily/"
SITES = "https://www.bom.gov.au/climate/data/acorn-sat/stations/data/acorn_sat_sites.csv"
UA = {"User-Agent": "Mozilla/5.0 (refugia ACORN-SAT reader)"}  # the BoM site refuses bare clients
MAX_MISSING = 10


def get(url):
    req = urllib.request.Request(url, headers=UA) if url.startswith("http") else url
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def sites():
    text = get(SITES).decode("utf-8-sig")
    return {r["stn_num"].zfill(6): r for r in csv.DictReader(io.StringIO(text))}


def daily(version, var):
    """Yield (stn_num, {date: value}) per station file in the archive."""
    raw = get("{}acorn_sat_v{}_daily_{}.tar.gz".format(FTP, version, var))
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        for m in tf.getmembers():
            name = os.path.basename(m.name)
            if not (m.isfile() and name.startswith(var + ".") and name.endswith(".daily.csv")):
                continue
            stn = name.split(".")[1]
            rows = csv.reader(io.TextIOWrapper(tf.extractfile(m), encoding="utf-8-sig"))
            next(rows)  # header
            vals = {}
            for r in rows:
                if not r or not r[0]:
                    continue  # the second line carries the site number and name only
                if len(r) > 1 and r[1].strip():
                    vals[r[0]] = float(r[1])
            yield stn, vals


def annual(vals):
    """{year: (days, months, value)} from {YYYY-MM-DD: value}."""
    by_month = {}
    for d, v in vals.items():
        y, mo = int(d[:4]), int(d[5:7])
        s = by_month.setdefault((y, mo), [0, 0.0])
        s[0] += 1
        s[1] += v
    out = {}
    for y in sorted({y for y, _ in by_month}):
        days, means = 0, []
        for mo in range(1, 13):
            n, tot = by_month.get((y, mo), (0, 0.0))
            days += n
            if n >= calendar.monthrange(y, mo)[1] - MAX_MISSING:
                means.append(tot / n)
        out[y] = (days, len(means), sum(means) / 12 if len(means) == 12 else None)
    return out


def main(outdir="data/acorn_sat", version="2.7.0"):
    os.makedirs(outdir, exist_ok=True)
    st = sites()
    path = os.path.join(outdir, "acorn_sat_v{}_annual.csv".format(version))
    tmp = path + ".part"
    n = 0
    seen = set()
    with open(tmp, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["stn_num", "stn_name", "lat", "lon", "elevation", "var", "year", "days",
                    "months", "value"])
        for var in ("tmax", "tmin"):
            for stn, vals in daily(version, var):
                if stn not in st:
                    sys.exit("station {} is not in the site list".format(stn))
                seen.add(stn)
                s = st[stn]
                for y, (days, months, v) in annual(vals).items():
                    w.writerow([stn, s["stn_name"], s["lat"], s["lon"], s["elevation"], var, y,
                                days, months, "NA" if v is None else "{:.4f}".format(v)])
                    n += 1
    if seen != set(st):
        sys.exit("site list and archive differ: {}".format(sorted(set(st) ^ seen)))
    os.replace(tmp, path)
    print("{} stations, {} station-years -> {}".format(len(seen), n, path))


if __name__ == "__main__":
    main(*sys.argv[1:])
