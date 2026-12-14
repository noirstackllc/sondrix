# Sondrix

[![PyPI](https://img.shields.io/pypi/v/sondrix)](https://pypi.org/project/sondrix/)

**Vibrating-wire sonde post-processing.**
Part of the Noirstack engineering toolkit: direct, evidence-led tools that are
small enough to embed in real applications.

Reusable, dependency-free processing for merged sonde flight CSVs. Implements
the published vibrating-wire water-content equations, with corrected arithmetic
and buffering plus a clean API/CLI for integration.

> Validate derived water-content values against the published equations and your
> instrument calibration before flight analysis.

**Repositories:** [GitHub](https://github.com/noirstackllc/sondrix) ·
[GitLab](https://git.noirstack.com/noirstack-public/sondrix)

## Install

```powershell
pip install sondrix
# or, for development
pip install -e ".[dev]"
```

The distribution and import package are `sondrix`; the CLI is `sondrix`.

## Library use

```python
from sondrix import SondeParameters, process_rows, read_flight_csv

params = SondeParameters(
    median_volume_diameter_um=25,
    gel_wire_diameter_um=710,
    slwc_wire_diameter_um=610,
)

for derived in process_rows(read_flight_csv("flightnvwimet.csv"), params):
    print(derived.time, derived.gel_g_m3, derived.slwc_g_m3)
```

`process_csv()` adds atomic output plus a provenance manifest:

```python
from sondrix import process_csv
manifest = process_csv("flightnvwimet.csv", "flightcrunch.csv", params)
```

## CLI

```powershell
sondrix process --input flightnvwimet.csv --output flightcrunch.csv `
  --median-diameter-um 25 --gel-wire-um 710 --slwc-wire-um 610
```

Options: `--efficiency-rise-rate middle|newest` (default `middle`),
`--min-average-rise-rate` (default `1.0`), `--force`, `--no-manifest`,
`--manifest`.

## Input format

Merged flight CSV with time in `H:MM:SS` followed by ten numeric columns:
gel-coated wire frequency, SLWC wire frequency, gel valid cycles, SLWC valid
cycles, battery voltage, altitude, pressure, temperature, relative humidity and
rise rate. Preamble and header rows are skipped.

## Corrected behaviour

- **Average rise rate** is the arithmetic mean of the 11 buffered values
  (clamped to zero), not a sum with only the final term divided by 11.
- **One buffer shift** via an 11-row deque; the written row is the middle row and
  its frequencies/times stay aligned with the computed value.
- **Dead-wire carry-forward** uses and updates the previous linear density.
- **Robust parsing** accepts decimals, validates columns, skips header rows and
  raises clear errors for malformed data.
- **No interactive prompts or desktop paths**; output is atomic and refuses to
  overwrite without `--force`.

## Output columns

`time, fgel_raw, fslwc_raw, gel_valid_cycles, slwc_valid_cycles, battery_mv,
altitude_km, pressure_mb, temperature_c, rh_pct, rise_rate_m_s,
gel_collection_efficiency, gel_g_m3, slwc_collection_efficiency, slwc_g_m3,
lambda_gel, lambda_slwc, fgel_hz, fslwc_hz, slope_lambda_gel, slope_lambda_slwc`

Each run writes `<output>.manifest.json` with input/output SHA-256, parameters,
algorithm version and row counts.

## Method

Collection efficiency follows Lozowski et al. (1983), regime B. The
water-content basis follows Hill (1994). Wire linear-density conversion uses the
published vibrating-wire equations with configurable wire geometry and droplet
diameter.

## License

Proprietary. Copyright (c) 2026 Hira Barton and Noir Stack LLC. All rights
reserved. See [LICENSE](https://github.com/noirstackllc/sondrix/blob/main/LICENSE).

## Notice

Copyright (c) 2026 Hira Barton and Noir Stack LLC. All rights reserved. See
[NOTICE](https://github.com/noirstackllc/sondrix/blob/main/NOTICE).

## Publishing

```powershell
python -m build
python -m twine check dist/*
# with a PyPI API token in TWINE_PASSWORD (TWINE_USERNAME=__token__):
python -m twine upload dist/*
```

Or use `scripts/publish.ps1 [-Upload]`; the included GitLab CI exposes a manual
`publish_pypi` job gated on `TWINE_PASSWORD`.

## Tests

```powershell
python -m unittest discover -s tests -v
```
