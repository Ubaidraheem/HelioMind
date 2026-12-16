"""Independent analytical and conservation checks for the exact RC solution."""

from math import exp, log

import pytest

from app.domain.presets import list_presets
from app.engine.thermal.rc import cooling_required_kw, predict_drift, rc_coefficients, rc_step
from app.engine.thermal.sanity import controlled_zone


def test_ac_off_hot_day_matches_analytical_solution_and_capacitance_scaling() -> None:
    thermal = controlled_zone().thermal
    for hours in (0.25, 6.0, 24.0):
        actual = rc_step(thermal, 25.0, 40.0, hours=hours)
        expected = 40 - 15 * exp(-hours / 6)
        assert actual.end_temperature_c == pytest.approx(expected, abs=1e-12)
        assert 25 < actual.end_temperature_c < 40
        slower = rc_step(thermal.with_updates(capacitance_kwh_per_c=6.0), 25.0, 40.0, hours=hours)
        assert 25 < slower.end_temperature_c < actual.end_temperature_c


def test_rc_heat_balance_includes_integrated_envelope_and_all_gain_terms() -> None:
    step = rc_step(
        controlled_zone().thermal,
        25.0,
        35.0,
        internal_gain_kw=0.5,
        solar_gain_kw=0.7,
        cooling_kw=4.0,
    )
    assert step.stored_energy_change_kwh == pytest.approx(
        step.envelope_energy_kwh
        + step.internal_energy_kwh
        + step.solar_energy_kwh
        - step.cooling_energy_kwh,
        abs=1e-11,
    )
    assert step.internal_energy_kwh == 0.125
    assert step.solar_energy_kwh == 0.175
    assert step.cooling_energy_kwh == 1


def test_exact_solution_composes_and_is_stable_for_fast_time_constants() -> None:
    thermal = controlled_zone().thermal
    whole = rc_step(thermal, 25.0, 40.0, cooling_kw=3.0, hours=1.0)
    state = 25.0
    for _ in range(4):
        state = rc_step(thermal, state, 40.0, cooling_kw=3.0).end_temperature_c
    assert state == pytest.approx(whole.end_temperature_c, abs=1e-12)
    fast = thermal.with_updates(resistance_c_per_kw=0.01, capacitance_kwh_per_c=0.01)
    assert rc_step(fast, 25.0, 40.0).end_temperature_c == 40
    assert rc_coefficients(fast).retention == 0


def test_equilibrium_cooling_and_cold_outdoor_do_not_invent_heat() -> None:
    thermal = controlled_zone().thermal
    neutral = rc_step(thermal, 25.0, 25.0)
    assert neutral.end_temperature_c == neutral.mean_temperature_c == 25
    assert neutral.stored_energy_change_kwh == neutral.envelope_energy_kwh == 0
    balanced = rc_step(thermal, 25.0, 40.0, cooling_kw=7.5)
    assert balanced.end_temperature_c == 25
    assert 15 < rc_step(thermal, 25.0, 15.0).end_temperature_c < 25


@pytest.mark.parametrize("target", [23.0, 25.0, 27.0])
def test_setpoint_reference_is_exact_affine_control_not_a_temperature_clamp(target: float) -> None:
    thermal = controlled_zone().thermal
    requested = cooling_required_kw(thermal, 28.0, 40.0, target)
    served = rc_step(thermal, 28.0, 40.0, cooling_kw=requested, reference_temperature_c=target)
    assert served.end_temperature_c == target
    limited = rc_step(thermal, 28.0, 40.0, cooling_kw=requested / 2, reference_temperature_c=target)
    ordinary = rc_step(thermal, 28.0, 40.0, cooling_kw=requested / 2)
    assert limited.end_temperature_c > target
    assert limited.end_temperature_c == pytest.approx(ordinary.end_temperature_c, abs=1e-12)
    assert served.stored_energy_change_kwh == pytest.approx(
        served.envelope_energy_kwh - served.cooling_energy_kwh,
        abs=1e-11,
    )


def test_drift_root_monotonicity_and_equilibrium_edge_cases() -> None:
    thermal = controlled_zone().thermal
    times = [predict_drift(thermal, 25.0, outdoor, 27.0) for outdoor in (30.0, 35.0, 40.0, 45.0)]
    assert all(value is not None for value in times)
    numeric = [value for value in times if value is not None]
    assert all(a > b for a, b in zip(numeric, numeric[1:], strict=False))
    normal = predict_drift(thermal, 25.0, 40.0, 27.0)
    assert normal == pytest.approx(6 * log(15 / 13))
    assert normal is not None
    assert rc_step(thermal, 25.0, 40.0, hours=normal).end_temperature_c == pytest.approx(27)
    cold = predict_drift(thermal, 23.0, 40.0, 27.0)
    assert cold is not None and cold > normal
    assert predict_drift(
        thermal.with_updates(capacitance_kwh_per_c=6.0), 25.0, 40.0, 27.0
    ) == pytest.approx(2 * normal)
    assert predict_drift(thermal, 28.0, 40.0, 27.0) == 0
    assert predict_drift(thermal, 27.0, 40.0, 27.0) == 0
    assert predict_drift(thermal, 25.0, 27.0, 27.0) is None
    assert predict_drift(thermal, 25.0, 20.0, 27.0) is None
    with_gains = predict_drift(thermal, 25.0, 40.0, 27.0, internal_gain_kw=1.0, solar_gain_kw=0.5)
    assert with_gains == pytest.approx(6 * log(18 / 16))


def test_every_approved_preset_has_stable_coefficients() -> None:
    for site in list_presets():
        for zone in site.zones:
            coefficients = rc_coefficients(zone.thermal)
            assert 0 < coefficients.retention < 1
            assert 0 < coefficients.mean_retention < 1
            assert coefficients.power_gain_c_per_kw > 0


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0, True])
def test_bad_cooling_power_is_rejected(bad: float) -> None:
    with pytest.raises(ValueError):
        rc_step(controlled_zone().thermal, 25.0, 40.0, cooling_kw=bad)


def test_invalid_duration_temperature_and_unrepresentable_parameters() -> None:
    thermal = controlled_zone().thermal
    with pytest.raises(ValueError):
        rc_step(thermal, -300.0, 40.0)
    with pytest.raises(ValueError):
        rc_coefficients(thermal, hours=0.0)
    with pytest.raises(ValueError):
        rc_coefficients(thermal.with_updates(resistance_c_per_kw=1e308))
