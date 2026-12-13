import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sondrix import (  # noqa: E402
    FlightRow,
    SondeParameters,
    average_rise_rate,
    process_rows,
    wire_linear_density_gel,
)


def make_rows(count=15, dead_middle=False):
    rows = []
    for index in range(count):
        fgel = 0.0 if (dead_middle and index == 5) else 100000.0 + index * 1000.0
        rows.append(FlightRow(
            time="00:00:%02d" % index,
            fgel_raw=fgel,
            fslwc_raw=120000.0 + index * 1000.0,
            gel_valid_cycles=5,
            slwc_valid_cycles=5,
            battery_mv=8000.0,
            altitude_km=1.0 + index * 0.1,
            pressure_mb=900.0,
            temperature_c=10.0,
            rh_pct=50.0,
            rise_rate_m_s=5.0,
        ))
    return rows


class ProcessingTests(unittest.TestCase):
    def test_average_rise_rate_is_mean(self):
        self.assertAlmostEqual(average_rise_rate(list(range(11))), 5.0)
        self.assertAlmostEqual(average_rise_rate([-1.0, 1.0]), 0.5)

    def test_buffer_alignment_and_row_count(self):
        output = list(process_rows(make_rows(15)))
        self.assertEqual(len(output), 5)
        first = output[0]
        self.assertEqual(first.time, "00:00:05")
        self.assertEqual(first.fgel_raw, 105000.0)
        self.assertEqual(first.fslwc_raw, 125000.0)
        self.assertEqual(first.rise_rate_m_s, 5.0)
        self.assertAlmostEqual(first.fgel_hz, 105.0)

    def test_dead_wire_carry_forward(self):
        params = SondeParameters()
        output = list(process_rows(make_rows(15, dead_middle=True), params))
        expected = wire_linear_density_gel(104000.0 / 1000.0, params)
        self.assertAlmostEqual(output[0].lambda_gel, expected, places=12)
        self.assertNotEqual(output[0].lambda_gel, 0.0)

    def test_decimal_frequency(self):
        row = FlightRow.from_values([
            "00:00:00", "100000.5", "120000.25", "5", "5",
            "8000", "1.0", "900", "10", "50", "5",
        ])
        self.assertEqual(row.fgel_raw, 100000.5)
        self.assertEqual(row.fslwc_raw, 120000.25)

    def test_missing_frequency_is_error(self):
        with self.assertRaises(ValueError):
            FlightRow.from_values([
                "00:00:00", "", "120000", "5", "5",
                "8000", "1.0", "900", "10", "50", "5",
            ])

    def test_short_row_is_error(self):
        with self.assertRaises(ValueError):
            FlightRow.from_values(["00:00:00", "100000"])


if __name__ == "__main__":
    unittest.main()
