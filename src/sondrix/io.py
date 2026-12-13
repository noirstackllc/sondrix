"""CSV input/output and provenance for Sondrix sonde processing."""
import csv
import datetime
import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator

from .algorithm import ALGORITHM_VERSION, process_rows
from .models import FlightRow, OUTPUT_HEADERS, SondeParameters, TIME_RE


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_data_row(row) -> bool:
    if not row or len(row) < 11:
        return False
    if not TIME_RE.match(str(row[0]).strip()):
        return False
    try:
        for index in range(1, 11):
            float(str(row[index]).strip())
    except (TypeError, ValueError):
        return False
    return True


def read_flight_csv(path) -> Iterator[FlightRow]:
    """Yield data rows, skipping preamble/header rows.

    Raises ValueError for a malformed row that begins with a time value.
    """
    with open(path, "r", newline="", encoding="utf-8-sig") as handle:
        for row in csv.reader(handle):
            if not row or not any(str(cell).strip() for cell in row):
                continue
            if _is_data_row(row):
                yield FlightRow.from_values(row)
                continue
            if TIME_RE.match(str(row[0]).strip()):
                raise ValueError("malformed data row: %r" % (row,))


@dataclass(frozen=True)
class ProcessingManifest:
    input_path: str
    output_path: str
    input_sha256: str
    output_sha256: str
    parameters: dict
    algorithm_version: str
    rows_read: int
    rows_written: int
    generated_at: str

    def to_dict(self) -> dict:
        return asdict(self)


def _write_manifest(path: Path, manifest: ProcessingManifest) -> None:
    fd, temp_name = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(manifest.to_dict(), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.remove(temp_name)
        except OSError:
            pass
        raise


def process_csv(input_path, output_path, params: SondeParameters = None,
                force: bool = False, write_manifest: bool = True,
                manifest_path=None) -> ProcessingManifest:
    """Process a merged flight CSV and write a derived CSV plus a manifest.

    The output is written atomically. Existing output is refused unless force.
    """
    input_path = Path(input_path)
    output_path = Path(output_path)
    if not input_path.is_file():
        raise FileNotFoundError("input file not found: %s" % input_path)
    if input_path.resolve() == output_path.resolve():
        raise ValueError("input and output paths must differ")
    if output_path.exists() and not force:
        raise FileExistsError("output exists; pass force=True to overwrite: %s" % output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    params = params or SondeParameters()

    input_hash = _sha256(input_path)
    rows_read = 0
    rows_written = 0
    fd, temp_name = tempfile.mkstemp(dir=str(output_path.parent), suffix=".tmp", text=True)
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(OUTPUT_HEADERS)

            def counted_rows():
                nonlocal rows_read
                for row in read_flight_csv(input_path):
                    rows_read += 1
                    yield row

            for derived in process_rows(counted_rows(), params):
                writer.writerow(derived.as_csv_row())
                rows_written += 1
        os.replace(temp_name, output_path)
    except BaseException:
        try:
            os.remove(temp_name)
        except OSError:
            pass
        raise

    manifest = ProcessingManifest(
        input_path=str(input_path),
        output_path=str(output_path),
        input_sha256=input_hash,
        output_sha256=_sha256(output_path),
        parameters=asdict(params),
        algorithm_version=ALGORITHM_VERSION,
        rows_read=rows_read,
        rows_written=rows_written,
        generated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    )
    if write_manifest:
        target = Path(manifest_path) if manifest_path else Path(str(output_path) + ".manifest.json")
        target.parent.mkdir(parents=True, exist_ok=True)
        _write_manifest(target, manifest)
    return manifest
