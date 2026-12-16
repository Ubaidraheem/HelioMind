"""Hand-computed occupied comfort metrics and weighted aggregation."""

from collections.abc import Sequence
from typing import cast

import numpy as np
import pytest

from app.domain.models import ComfortBand
from app.engine.thermal.comfort import aggregate_comfort, score_comfort

BAND = ComfortBand(minimum_c=23.0, preferred_c=25.0, maximum_c=27.0)


def test_exact_degree_hours_percentage_and_bounds() -> None:
    report = score_comfort((22.0, 23.0, 27.0, 29.0, 50.0), (True, True, True, True, False), BAND)
    assert report.occupied_intervals == 4
    assert report.violating_intervals == 2
    assert report.occupied_hours == 1
    assert report.lower_degree_hours == 0.25
    assert report.upper_degree_hours == 0.5
    assert report.unmet_degree_hours == 0.75
    assert report.violation_percent == report.comfort_percent == 50
    assert report.comfort_fraction == 0.5
    assert report.temperature_sample == "interval_end"


def test_no_hidden_epsilon_or_rounding_at_the_comfort_ceiling() -> None:
    just_hot = float(np.nextafter(27.0, np.inf))
    report = score_comfort((27.0, just_hot), (True, True), BAND)
    assert report.violating_intervals == 1
    assert report.upper_degree_hours == (just_hot - 27.0) * 0.25


def test_zero_occupancy_is_not_applicable_and_site_weights_use_zone_intervals() -> None:
    empty = score_comfort((40.0, 40.0), (False, False), BAND)
    assert empty.status == "not_applicable"
    assert empty.comfort_percent is None and empty.violation_percent is None
    assert empty.unmet_degree_hours == 0
    good = score_comfort((25.0,) * 3, (True,) * 3, BAND)
    bad = score_comfort((29.0,), (True,), BAND)
    combined = aggregate_comfort((good, bad, empty))
    assert combined.comfort_percent == 75
    assert combined.violation_percent == 25
    assert combined.unmet_degree_hours == 0.5
    assert aggregate_comfort(()).status == "not_applicable"
    assert score_comfort((), (), BAND).status == "not_applicable"


def test_invalid_series_cannot_hide_corrupt_or_missing_temperatures() -> None:
    for temperatures, occupancy in (
        ((25.0,), (True, False)),
        ((float("nan"),), (False,)),
        ((-300.0,), (True,)),
        ((25.0,), (1,)),
        ((True,), (True,)),
    ):
        with pytest.raises(ValueError):
            # Deliberately exercise malformed runtime input despite the public type contract.
            score_comfort(temperatures, cast(Sequence[bool], occupancy), BAND)
