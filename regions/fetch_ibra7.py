"""Fetch IBRA 7 region and subregion polygons for the Australian pilot.

Source: Interim Biogeographic Regionalisation for Australia (IBRA) version 7,
Department of Climate Change, Energy, the Environment and Water (DCCEEW),
served by the ArcGIS REST FeatureServer endpoints (the MapServer layers
of the same name return attributes only, with null geometry)

  https://gis.environment.gov.au/gispubmap/rest/services/ogc_services/IBRA7_Regions/FeatureServer/0
  https://gis.environment.gov.au/gispubmap/rest/services/ogc_services/IBRA7_Subregions/FeatureServer/0

Licence: CC BY 4.0 (Commonwealth of Australia, DCCEEW).

Geometry is requested in EPSG:4326 (outSR=4326) at full service resolution
(no maxAllowableOffset), coordinates rounded to 6 decimal places (about
0.1 m), written as GeoJSON, one file per layer, with the
service attribute fields kept as is.

Pilot regions:
  Tasmania: every IBRA region in the state (TAS_CODES)
  MacDonnell Ranges: MAC

National: every IBRA region (89) and subregion (419), with --all.

Run from the repository root (standard library only):

  python3 -I regions/fetch_ibra7.py [outdir] [--all] [--offset DEG]

Writes <outdir>/ibra7_regions_<set>.geojson and
<outdir>/ibra7_subregions_<set>.geojson, <set> being "pilot" or "national"
(outdir defaults to regions/ibra7). --offset DEG asks the server to simplify
the geometry to within DEG degrees (maxAllowableOffset; 0.001 is about 100 m),
which keeps the national files small enough for git; coordinates are then
rounded to match. Without it the geometry is at full service resolution.
"""

import json
import math
import os
import sys
import urllib.parse
import urllib.request

BASE = "https://gis.environment.gov.au/gispubmap/rest/services/ogc_services"
TAS_CODES = ["BEL", "FUR", "KIN", "TCH", "TNM", "TNS", "TSE", "TSR", "TWE"]
PILOT_CODES = TAS_CODES + ["MAC"]
LAYERS = {
    "regions": ("IBRA7_Regions", "REG_CODE_7,REG_NAME_7,HECTARES"),
    "subregions": ("IBRA7_Subregions",
                   "SUB_CODE_7,SUB_NAME_7,REG_CODE_7,REG_NAME_7,HECTARES"),
}
PAGE = 5
DIGITS = 6  # decimal degrees kept, about 0.1 m


def query(service, fields, offset, codes, simplify):
    where = "1=1" if codes is None else "REG_CODE_7 IN ({})".format(
        ",".join("'{}'".format(c) for c in codes))
    params = {
        "where": where,
        "outFields": fields,
        "returnGeometry": "true",
        "outSR": "4326",
        "orderByFields": "OBJECTID",
        "resultOffset": str(offset),
        "resultRecordCount": str(PAGE),
        "f": "geojson",
    }
    if simplify:
        params["maxAllowableOffset"] = str(simplify)
    url = "{}/{}/FeatureServer/0/query?{}".format(
        BASE, service, urllib.parse.urlencode(params))
    with urllib.request.urlopen(url, timeout=300) as r:
        return json.load(r)


def rnd(x, digits=DIGITS):
    if isinstance(x, list):
        return [rnd(v, digits) for v in x]
    return round(x, digits)


def fetch(service, fields, codes=None, simplify=None):
    digits = DIGITS
    if simplify:  # keep a tenth of the tolerance, at most DIGITS
        digits = min(DIGITS, max(0, -math.floor(math.log10(simplify))) + 1)
    feats = []
    while True:
        d = query(service, fields, len(feats), codes, simplify)
        got = d.get("features", [])
        feats.extend(got)
        if len(got) < PAGE:
            break
    for f in feats:
        f.pop("id", None)
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"], digits)
    feats.sort(key=lambda f: (f["properties"]["REG_CODE_7"],
                              f["properties"].get("SUB_CODE_7", "")))
    return {"type": "FeatureCollection", "features": feats}


NATIONAL_REGIONS = 89  # IBRA 7: 89 regions, 419 subregions
NATIONAL_SUBREGIONS = 419


def main(argv):
    everything = "--all" in argv
    simplify = None
    if "--offset" in argv:
        simplify = float(argv[argv.index("--offset") + 1])
        argv = argv[:argv.index("--offset")] + argv[argv.index("--offset") + 2:]
    args = [a for a in argv if a != "--all"]
    outdir = args[0] if args else "regions/ibra7"
    tag = "national" if everything else "pilot"
    os.makedirs(outdir, exist_ok=True)
    for name, (service, fields) in LAYERS.items():
        fc = fetch(service, fields, None if everything else PILOT_CODES, simplify)
        codes = sorted({f["properties"]["REG_CODE_7"] for f in fc["features"]})
        if everything:
            want = NATIONAL_REGIONS if name == "regions" else NATIONAL_SUBREGIONS
            if len(fc["features"]) != want:
                print("{}: {} features, expected {}".format(
                    name, len(fc["features"]), want), file=sys.stderr)
        else:
            missing = sorted(set(PILOT_CODES) - set(codes))
            if missing:
                sys.exit("{}: missing regions {}".format(name, missing))
        path = os.path.join(outdir, "ibra7_{}_{}.geojson".format(name, tag))
        with open(path, "w", encoding="ascii") as fh:
            json.dump(fc, fh, ensure_ascii=True, separators=(",", ":"))
            fh.write("\n")
        print("{}: {} features -> {}".format(name, len(fc["features"]), path))


if __name__ == "__main__":
    main(sys.argv[1:])
