"""Data models for Sondrix sonde processing."""
import re
from dataclasses import dataclass
from typing import Any, Sequence

TIME_RE = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2}(?:\.\d+)?)$")


def time_to_seconds(value: str) -> float:
    match = TIME_RE.match((value or "").strip())
    if not match:
        raise ValueError("invalid time %r (expected H:MM:SS)" % (value,))
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


@dataclass(frozen=True)
class SondeParameters:
    median_volume_diameter_um: float = 25.0
    gel_wire_diameter_um: float = 710.0
    slwc_wire_diameter_um: float = 610.0
    base_wire_diameter_um: float = 330.0
    efficiency_rise_rate: str = "middle"  # "middle" or "newest"
    min_average_rise_rate: float = 1.0

    def __post_init__(self) -> None:
        for name in ("median_volume_diameter_um", "gel_wire_diameter_um",
                     "slwc_wire_diameter_um", "base_wire_diameter_um"):
            if getattr(self, name) <= 0:
                raise ValueError("%s must be positive" % name)
        if self.efficiency_rise_rate not in ("middle", "newest"):
            raise ValueError("efficiency_rise_rate must be 'middle' or 'newest'")
        if self.min_average_rise_rate < 0:
            raise ValueError("min_average_rise_rate must be non-negative")


@dataclass(frozen=True)
class FlightRow:
    time: str
    fgel_raw: float
    fslwc_raw: float
    gel_valid_cycles: int
    slwc_valid_cycles: int
    battery_mv: float
    altitude_km: float
    pressure_mb: float
    temperature_c: float
    rh_pct: float
    rise_rate_m_s: float

    @classmethod
    def from_values(cls, values: Sequence[Any]) -> "FlightRow":
        if values is None or len(values) < 11:
            raise ValueError("expected 11 columns, got %s" % (0 if values is None else len(values)))

        def number(index: int, name: str) -> float:
            raw = str(values[index]).strip()
            if not raw:
                raise ValueError("missing %s" % name)
            try:
                return float(raw)
            except ValueError:
                raise ValueError("invalid %s: %r" % (name, raw)) from None

        time_value = str(values[0]).strip()
        time_to_seconds(time_value)
        return cls(
            time=time_value,
            fgel_raw=number(1, "fgel"),
            fslwc_raw=number(2, "fslwc"),
            gel_valid_cycles=int(number(3, "gel_valid_cycles")),
            slwc_valid_cycles=int(number(4, "slwc_valid_cycles")),
            battery_mv=number(5, "battery_mv"),
            altitude_km=number(6, "altitude_km"),
            pressure_mb=number(7, "pressure_mb"),
            temperature_c=number(8, "temperature_c"),
            rh_pct=number(9, "rh_pct"),
            rise_rate_m_s=number(10, "rise_rate_m_s"),
        )


OUTPUT_HEADERS = (
    "time", "fgel_raw", "fslwc_raw", "gel_valid_cycles", "slwc_valid_cycles",
    "battery_mv", "altitude_km", "pressure_mb", "temperature_c", "rh_pct",
    "rise_rate_m_s", "gel_collection_efficiency", "gel_g_m3",
    "slwc_collection_efficiency", "slwc_g_m3", "lambda_gel", "lambda_slwc",
    "fgel_hz", "fslwc_hz", "slope_lambda_gel", "slope_lambda_slwc",
)


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return repr(value)
    return str(value)


@dataclass(frozen=True)
class DerivedRow:
    time: str
    fgel_raw: float
    fslwc_raw: float
    gel_valid_cycles: int
    slwc_valid_cycles: int
    battery_mv: float
    altitude_km: float
    pressure_mb: float
    temperature_c: float
    rh_pct: float
    rise_rate_m_s: float
    gel_collection_efficiency: float
    gel_g_m3: float
    slwc_collection_efficiency: float
    slwc_g_m3: float
    lambda_gel: float
    lambda_slwc: float
    fgel_hz: float
    fslwc_hz: float
    slope_lambda_gel: float
    slope_lambda_slwc: float

    def as_csv_row(self) -> list:
        return [
            self.time,
            _fmt(self.fgel_raw), _fmt(self.fslwc_raw),
            self.gel_valid_cycles, self.slwc_valid_cycles,
            _fmt(self.battery_mv), _fmt(self.altitude_km), _fmt(self.pressure_mb),
            _fmt(self.temperature_c), _fmt(self.rh_pct), _fmt(self.rise_rate_m_s),
            _fmt(self.gel_collection_efficiency), _fmt(self.gel_g_m3),
            _fmt(self.slwc_collection_efficiency), _fmt(self.slwc_g_m3),
            _fmt(self.lambda_gel), _fmt(self.lambda_slwc),
            _fmt(self.fgel_hz), _fmt(self.fslwc_hz),
            _fmt(self.slope_lambda_gel), _fmt(self.slope_lambda_slwc),
        ]
