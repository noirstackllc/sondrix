"""Sondrix sonde algorithm (Lozowski regime B, vibrating-wire mass)."""
import math
from collections import deque
from dataclasses import dataclass
from typing import Iterable, Iterator

from .models import DerivedRow, FlightRow, SondeParameters, time_to_seconds

ALGORITHM_VERSION = "sondrix-0.1.1"
BUFFER_SIZE = 11
MIDDLE = 5

_L0 = 86.0 / 1000.0
_EW = 2.05e11
_ECRMC = 6.10e10
_ENI = 1.15e11
_AC = 0.2268
_BC = 0.2189
_CC = 0.1935
_LAM_W = 0.0006
_LAM_CRMC = 0.0015
_LAM_NI = 0.0002


def clamp_rise_rate(value: float) -> float:
    return max(0.0, float(value))


def average_rise_rate(values: Iterable[float]) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(clamp_rise_rate(v) for v in values) / len(values)


def collection_efficiency(median_volume_diameter_um: float,
                          rise_rate_m_s: float,
                          wire_diameter_um: float) -> float:
    """Lozowski et al. (1983), regime B."""
    diameter = median_volume_diameter_um * 1e-6
    rise = clamp_rise_rate(rise_rate_m_s)
    wire = wire_diameter_um * 1e-6
    re = diameter * rise * 1.29 / 0.000017
    k = 1000.0 * rise * diameter * diameter / (9.0 * 0.000017 * wire)
    k0 = 0.125 + (k - 0.125) / (1.0 + 0.0967 * re ** 0.6367)
    return k0 / (math.pi / 2.0 + k0)


def _wire_linear_density(frequency_hz: float, wire_diameter_um: float,
                         base_wire_diameter_um: float, nickel: bool) -> float:
    if frequency_hz <= 0:
        raise ValueError("frequency_hz must be positive")
    dw = base_wire_diameter_um / 1e6
    d = wire_diameter_um / 1e6
    inertia_base = math.pi / 64.0 * dw ** 4
    inertia_wire = math.pi / 64.0 * (d ** 4 - dw ** 4)
    if nickel:
        elasticity, lam = _ENI, _LAM_NI
    else:
        elasticity, lam = _ECRMC, _LAM_CRMC
    return ((math.pi ** 2 * (_EW * inertia_base + elasticity * inertia_wire * _CC))
            / (128.0 * frequency_hz ** 2 * _L0 ** 4) - _AC * _LAM_W - _BC * lam) / _BC


def wire_linear_density_gel(frequency_hz: float, params: SondeParameters) -> float:
    return _wire_linear_density(frequency_hz, params.gel_wire_diameter_um,
                                params.base_wire_diameter_um, nickel=False)


def wire_linear_density_slwc(frequency_hz: float, params: SondeParameters) -> float:
    return _wire_linear_density(frequency_hz, params.slwc_wire_diameter_um,
                                params.base_wire_diameter_um, nickel=True)


def least_squares_slope(xs: Iterable[float], ys: Iterable[float]) -> float:
    xs = list(xs)
    ys = list(ys)
    n = len(xs)
    if n == 0 or n != len(ys):
        raise ValueError("xs and ys must be non-empty and equal length")
    sx = sum(xs)
    sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    denominator = n * sxx - sx * sx
    if denominator == 0:
        return 0.0
    return (n * sxy - sx * sy) / denominator


@dataclass(frozen=True)
class _Buffered:
    row: FlightRow
    lambda_gel: float
    lambda_slwc: float


def process_rows(rows: Iterable[FlightRow],
                 params: SondeParameters = None) -> Iterator[DerivedRow]:
    params = params or SondeParameters()
    buffer = deque(maxlen=BUFFER_SIZE)
    last_gel = 0.0
    last_slwc = 0.0

    for row in rows:
        fgel_hz = row.fgel_raw / 1000.0
        fslwc_hz = row.fslwc_raw / 1000.0
        if fgel_hz != 0:
            last_gel = wire_linear_density_gel(fgel_hz, params)
        if fslwc_hz != 0:
            last_slwc = wire_linear_density_slwc(fslwc_hz, params)
        buffer.append(_Buffered(row, last_gel, last_slwc))
        if len(buffer) < BUFFER_SIZE:
            continue

        middle = buffer[MIDDLE]
        newest = buffer[-1]
        rise_for_efficiency = (middle.row.rise_rate_m_s
                               if params.efficiency_rise_rate == "middle"
                               else newest.row.rise_rate_m_s)
        eff_gel = collection_efficiency(params.median_volume_diameter_um,
                                        rise_for_efficiency,
                                        params.gel_wire_diameter_um)
        eff_slwc = collection_efficiency(params.median_volume_diameter_um,
                                         rise_for_efficiency,
                                         params.slwc_wire_diameter_um)

        average_vel = average_rise_rate(b.row.rise_rate_m_s for b in buffer)
        seconds = [time_to_seconds(b.row.time) for b in buffer]
        slope_gel = least_squares_slope(seconds, [b.lambda_gel for b in buffer])
        slope_slwc = least_squares_slope(seconds, [b.lambda_slwc for b in buffer])

        if average_vel > params.min_average_rise_rate:
            gel = (slope_gel / (eff_gel * (params.gel_wire_diameter_um / 1e6) * average_vel) * 1000.0
                   if eff_gel else 0.0)
            slwc = (slope_slwc / (eff_slwc * (params.slwc_wire_diameter_um / 1e6) * average_vel) * 1000.0
                    if eff_slwc else 0.0)
        else:
            gel = 0.0
            slwc = 0.0

        yield DerivedRow(
            time=middle.row.time,
            fgel_raw=middle.row.fgel_raw,
            fslwc_raw=middle.row.fslwc_raw,
            gel_valid_cycles=middle.row.gel_valid_cycles,
            slwc_valid_cycles=middle.row.slwc_valid_cycles,
            battery_mv=middle.row.battery_mv,
            altitude_km=middle.row.altitude_km,
            pressure_mb=middle.row.pressure_mb,
            temperature_c=middle.row.temperature_c,
            rh_pct=middle.row.rh_pct,
            rise_rate_m_s=middle.row.rise_rate_m_s,
            gel_collection_efficiency=eff_gel,
            gel_g_m3=gel,
            slwc_collection_efficiency=eff_slwc,
            slwc_g_m3=slwc,
            lambda_gel=middle.lambda_gel,
            lambda_slwc=middle.lambda_slwc,
            fgel_hz=middle.row.fgel_raw / 1000.0,
            fslwc_hz=middle.row.fslwc_raw / 1000.0,
            slope_lambda_gel=slope_gel,
            slope_lambda_slwc=slope_slwc,
        )
