import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sondrix import OUTPUT_HEADERS, process_csv, read_flight_csv  # noqa: E402


def write_flight(path, count=15, blank_frequency=False):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Sondrix merged flight"])
        writer.writerow(["Time", "fGel", "fSLWC", "GelVC", "SLWCVC",
                         "Batt", "Alt", "Press", "Temp", "RH", "Rise"])
        for index in range(count):
            frequency = "" if (blank_frequency and index == 0) else 100000 + index * 1000
            writer.writerow([
                "00:00:%02d" % index, frequency, 120000 + index * 1000,
                5, 5, 8000, round(1.0 + index * 0.1, 2), 900, 10, 50, 5,
            ])


class IoTests(unittest.TestCase):
    def test_read_skips_headers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "flightnvwimet.csv"
            write_flight(path)
            self.assertEqual(len(list(read_flight_csv(path))), 15)

    def test_process_writes_output_manifest_and_protects_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "flightnvwimet.csv"
            output = Path(folder) / "flightcrunch.csv"
            write_flight(source)

            manifest = process_csv(source, output)
            self.assertEqual(manifest.rows_read, 15)
            self.assertEqual(manifest.rows_written, 5)
            self.assertTrue(output.exists())
            self.assertTrue(Path(str(output) + ".manifest.json").exists())
            self.assertEqual(len(manifest.input_sha256), 64)
            self.assertEqual(len(manifest.output_sha256), 64)
            self.assertEqual(manifest.parameters["median_volume_diameter_um"], 25.0)

            with output.open(newline="", encoding="utf-8") as handle:
                header = next(csv.reader(handle))
            self.assertEqual(tuple(header), OUTPUT_HEADERS)

            with self.assertRaises(FileExistsError):
                process_csv(source, output)

            forced = process_csv(source, output, force=True)
            self.assertEqual(forced.rows_written, 5)

    def test_malformed_data_row_is_error(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "flightnvwimet.csv"
            output = Path(folder) / "flightcrunch.csv"
            write_flight(source, blank_frequency=True)
            with self.assertRaises(ValueError):
                process_csv(source, output)


if __name__ == "__main__":
    unittest.main()
