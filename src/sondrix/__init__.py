"""Sondrix vibrating-wire sonde post-processing."""
from .__about__ import (
    __author__,
    __description__,
    __email__,
    __license__,
    __repository__,
    __title__,
    __url__,
    __version__,
)
from .algorithm import (
    ALGORITHM_VERSION,
    average_rise_rate,
    clamp_rise_rate,
    collection_efficiency,
    least_squares_slope,
    process_rows,
    wire_linear_density_gel,
    wire_linear_density_slwc,
)
from .io import ProcessingManifest, process_csv, read_flight_csv
from .models import (
    DerivedRow,
    FlightRow,
    OUTPUT_HEADERS,
    SondeParameters,
    time_to_seconds,
)

__all__ = [
    "ALGORITHM_VERSION", "ProcessingManifest", "DerivedRow", "FlightRow",
    "OUTPUT_HEADERS", "SondeParameters", "average_rise_rate", "clamp_rise_rate",
    "collection_efficiency", "least_squares_slope", "process_csv", "process_rows",
    "read_flight_csv", "time_to_seconds", "wire_linear_density_gel",
    "wire_linear_density_slwc", "__author__", "__description__", "__email__",
    "__license__", "__repository__", "__title__", "__url__", "__version__",
]
