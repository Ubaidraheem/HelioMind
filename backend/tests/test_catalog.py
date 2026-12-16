"""Catalog coverage, whole-group run scaling and validated edits."""

import pytest
from pydantic import ValidationError

from app.domain.catalog import CatalogEntry, get_catalog, get_catalog_entry, make_appliance_group
from app.domain.models import ApplianceKind, Flexibility


def test_catalog_covers_all_required_and_designated_equipment() -> None:
    entries = get_catalog()
    assert {entry.kind for entry in entries} == set(ApplianceKind)
    assert len(entries) == 12
    for entry in entries:
        assert CatalogEntry.model_validate_json(entry.model_dump_json()) == entry
        assert entry.justification
        assert entry.rated_watts > 0


def test_refrigeration_duty_and_critical_pump_windows_are_explicit() -> None:
    refrigerator = get_catalog_entry("refrigerator")
    assert refrigerator.critical
    assert refrigerator.duty_profile.weekday[0].fraction == 0.35
    assert refrigerator.duty_profile.weekday[0].window.duration_minutes == 1440
    pump = get_catalog_entry("water_pump")
    assert pump.flexibility == Flexibility.CRITICAL
    assert sum(period.window.duration_minutes for period in pump.duty_profile.weekday) == 60


def test_run_energy_scales_to_the_whole_group_without_fractional_runs() -> None:
    group = make_appliance_group("washing_machine", group_id="washers", zone_id=None, count=2)
    assert len(group.runs) == 1
    assert group.runs[0].energy_per_run_kwh == 1
    assert group.runs[0].duration_minutes == 60
    assert group.runs[0].maximum_power_kw == 1
    empty = make_appliance_group("washing_machine", group_id="none", zone_id=None, count=0)
    assert empty.runs == ()


def test_catalog_edits_are_validated_and_do_not_change_future_loads() -> None:
    original = get_catalog_entry("ceiling_fan")
    edited = original.with_updates(rated_watts=55.0)
    assert edited.rated_watts == 55
    assert get_catalog_entry("ceiling_fan").rated_watts == original.rated_watts == 70
    field_name = "rated_watts"
    with pytest.raises(ValidationError):
        setattr(original, field_name, 55.0)
    with pytest.raises(ValidationError):
        original.with_updates(rated_watts=-1.0)


def test_unknown_catalog_key_and_unplaced_occupied_load_are_rejected() -> None:
    with pytest.raises(ValueError):
        get_catalog_entry("unknown")
    with pytest.raises(ValidationError, match="require a zone"):
        make_appliance_group("ceiling_fan", group_id="unplaced", zone_id=None, count=1)
