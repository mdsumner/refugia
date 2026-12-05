# Icechunk prototype: BARRA2 as a virtual store (2026-12-05)

A prototype only, to see how far the Copernicus Marine pattern (analysis-ready Zarr stores that
GDAL and xarray open by URL, as `hypertidy/cmemsarco` uses them) goes for the data this project
reads and writes. A full build, hosting and the native stores are for a follow-up.

## What it is

`sources/barra_icechunk.py` writes an [Icechunk](https://icechunk.io) repository of *virtual*
references to the chunks inside the BARRA2 NetCDF files on BoM's public bucket
(`s3://bom-opendata-climate`, `ap-southeast-2`, anonymous). Nothing is copied: the values stay in
BoM's files, packed as there (`scale_factor`, `add_offset`). The variables are the ones
`gadi/ffdi_daily.py` reads, one group per month as in BoM's files:

    fx/sftlf                    land area fraction (%)
    day/tasmax/<YYYYMM>         daily maximum temperature (K)
    day/sfcWindmax/<YYYYMM>     daily maximum 10 m wind (m/s)
    1hr/hurs/<YYYYMM>           hourly relative humidity (%)

`open_barra()` in the same script joins a run of months lazily in xarray.

## Results: BARRA-R2, fire year 2025 (July 2024 to June 2025)

- Build: 127 s for the 12 months and the land fraction (about 10 s a month, three files opened
  at once), 3.1 MB of references, 430 MB of memory. At that rate 1979-2025 is about 100 minutes
  and 150 MB (an estimate).
- Values: the Tasmania box (54 x 61 cells) read through the store is identical to the same box
  read from the NetCDF files, for all three variables over the year and the land fraction
  (decoded values, missing values and times).
- Speed: that box for the whole fire year in 15 s through the store (Tmax 2.4 s, wind 0.9 s,
  humidity 11.5 s). Read file by file it takes about 10 s a month for humidity alone (120 s a
  year, timed again the same day) and about 5 s a month each for Tmax and wind: roughly ten
  times longer. The store fetches many chunks at once and needs no per-file opening.
- GDAL 3.14 (development build, Icechunk driver): lists every group and array and reads values
  identical to xarray (difference 0 for Tmax, humidity and the whole land-fraction grid), but
  only with `?ignore-timestamp-etag=yes` (below). Readers need `AWS_NO_SIGN_REQUEST=YES` and
  `AWS_REGION=ap-southeast-2`; in Python, the repository must be opened with anonymous
  credentials authorised for `s3://bom-opendata-climate/`.

## Hosted on Acacia (2026-12-05)

The fire-year-2025 store is public at `https://projects.pawsey.org.au/refugia/icechunk/BARRA-R2.icechunk`
(Pawsey project pawsey1197, bucket `refugia`; 468 objects, 1.6 MB; objects public-read, the
bucket not listable). The values are still read from BoM's bucket. Checked anonymously:

- GDAL 3.14: `ICECHUNK:/vsicurl/https://projects.pawsey.org.au/refugia/icechunk/BARRA-R2.icechunk?ignore-timestamp-etag=yes`
  with `AWS_NO_SIGN_REQUEST=YES` and `AWS_REGION=ap-southeast-2` (for the BoM references)
  reads the same values as the local copy (a Tmax window mean of 291.191 K in both).
- Icechunk 2.4.1 (Python):

      st = icechunk.s3_storage(bucket="refugia", prefix="icechunk/BARRA-R2.icechunk",
                               endpoint_url="https://projects.pawsey.org.au", anonymous=True,
                               force_path_style=True, region="us-east-1")
      cred = icechunk.containers_credentials(
          {"s3://bom-opendata-climate/": icechunk.s3_anonymous_credentials()})
      repo = icechunk.Repository.open(st, config(), authorize_virtual_chunk_access=cred)

  with `config()` from `sources/barra_icechunk.py`; then `xr.open_zarr(repo.readonly_session("main").store,
  group="day/tasmax/202501", consolidated=False)`. Same values as the local copy.
- Icechunk 2.1.0 cannot open it: it first asks for a version-1 file that does not exist, and a
  bucket that is not listable answers AccessDenied (403) rather than not found (404), which
  2.1.0 treats as an error. Use a newer Icechunk, or make the bucket listable.

## Findings

1. **No single time cube without new Zarr features.** The months cannot be joined into one
   array virtually. The daily files are chunked a whole month in time (28 to 31 days) and the
   hourly ones 16 hours, and 696 and 744 hours (29- and 31-day months) are not multiples of 16;
   Zarr needs a regular chunk grid. VirtualiZarr 2.6 and 2.8 refuse the join, and zarr 3.4's
   experimental `array.rectilinear_chunks` setting does not change that. A single cube needs
   variable-length chunks (ZEP003) supported from end to end (zarr, VirtualiZarr, Icechunk,
   GDAL), or a real copy.
2. **The daily files' chunks are tiny**: a whole month by 4 x 8 cells, about 22,000 chunks of a
   few KB each per file. Fine for a small box; slow for large areas over a network. The hourly
   chunks (16 hours x 99 x 165 cells) are reasonable.
3. **A real copy is what makes it fast at scale**, chunked for the two common reads (a map at
   one time; a time series at one place), as Copernicus Marine does. Uncompressed sizes for all
   of BARRA-R2 1979-2025: about 48 GB for one daily variable, about 1.2 TB for hourly humidity;
   a Tasmania-only copy is small.
4. **GDAL's Icechunk driver rejects stores that VirtualiZarr writes by default.** VirtualiZarr
   stamps each virtual reference with the write time plus 1 s, and Icechunk serves a chunk
   unless its source was modified *after* that time. GDAL (`frmts/icechunk/vsiicechunk.cpp`,
   the check added in OSGeo/gdal#14834) requires the source's modification time to *equal* the
   stamp, so it fails on every such store ("Last modified timestamp verification ... failed").
   A second, smaller point: the driver passes `file://` references through unchanged, so local
   virtual references cannot open even with `ICECHUNK_ALLOW_LOCAL_CHUNK_LOCATION=YES`. To report
   upstream.
5. VirtualiZarr's documentation of `to_icechunk(last_updated_at=None)` says no check is made
   when it is not given; the code stamps the write time plus 1 s.

## Versions

icechunk 2.1.0, VirtualiZarr 2.6.2, zarr 3.2.1 locally; icechunk 2.4.1, VirtualiZarr 2.8.0,
zarr 3.4.2 in `ghcr.io/hypertidy/gdal-r-python-extras`; GDAL 3.14.0dev.

## Next, for whoever takes it on

- Acacia: the full build would go beside this one (references only, about 1.6 MB a year).
- The full 1979-2025 for BARRA-R2 and BARRA-C2, and AGCD if it is on object storage.
- Our own outputs as native stores: the daily FFDI (`ffdi_fy<YYYY>.nc`, about 1 GB on Gadi), the
  0.25 degree grid and the CEMS subset (CC BY 4.0). One commit per run would also have made the
  2026-11-29 double submit a commit conflict rather than a damaged file.
