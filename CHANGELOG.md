# Changelog

## [0.1.3] - 2026-12-14

### Changed

- Pointed the PyPI GitLab project link at the consolidated `noirstackllc` namespace.

## [0.1.2] - 2026-12-13

### Changed

- Pointed the PyPI GitLab project link at the public mirror.
- Verified the remaining GitHub project links resolve publicly.

## [0.1.1] - 2026-12-13

### Changed
- Added absolute GitHub License/Notice links and PyPI project URLs.

## [0.1.0] - 2026-12-13

### Added

- Reusable `sondrix` package with `SondeParameters`, `FlightRow`, `DerivedRow`,
  `process_rows`, `process_csv`, `read_flight_csv` and a `sondrix` CLI.
- Lozowski regime-B collection efficiency, wire linear-density conversion and
  11-point least-squares slope.
- Provenance manifest with input/output SHA-256, parameters, algorithm version
  and row counts.
- Atomic output writes and overwrite protection.

### Fixed

- Average rise rate now uses the true 11-value mean.
- Removed the double frequency-array shift; buffer alignment is correct.
- Dead-wire carry-forward now carries and updates the previous linear density.
- Decimal frequencies and malformed rows are handled with clear errors.

### Notes

- Validate derived values against the published equations and your instrument
  calibration before operational use.
