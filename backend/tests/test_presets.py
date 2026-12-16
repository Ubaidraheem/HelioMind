"""All six examples validate independently and preserve the approved safety defaults."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.domain.defaults import END_MARKER, START_MARKER, render_default_reference
from app.domain.models import ApplianceKind, Site, SiteType
from app.domain.presets import get_preset, list_presets


@pytest.mark.parametrize("site_type", list(SiteType))
def test_presets_round_trip_and_initialize_at_preferred_temperature(site_type: SiteType) -> None:
    site = get_preset(site_type)
    assert Site.model_validate_json(site.model_dump_json()) == site
    assert site.location.timezone == "Asia/Karachi"
    assert site.battery.initial_soc_percent == 50
    assert site.battery.reserve_soc_percent == 20
    assert site.tariff.currency == "PKR"
    for zone in site.zones:
        assert zone.initial_temperature_c == zone.comfort.preferred_c
    for group in site.appliances:
        if group.kind in (
            ApplianceKind.REFRIGERATOR,
            ApplianceKind.LED_LIGHT,
            ApplianceKind.WATER_PUMP,
        ):
            assert group.critical


def test_all_six_presets_and_special_critical_loads_exist() -> None:
    assert {site.site_type for site in list_presets()} == set(SiteType)
    school = get_preset("school")
    network = next(group for group in school.appliances if group.id == "essential-network")
    lighting = next(group for group in school.appliances if group.id == "essential-lighting")
    assert network.critical and not network.follows_occupancy
    assert lighting.critical and not lighting.follows_occupancy
    medical = next(
        group for group in get_preset("clinic").appliances if group.id == "medical-circuit"
    )
    assert medical.critical
    assert not medical.follows_occupancy


def test_edits_revalidate_nested_models_without_mutating_presets() -> None:
    site = get_preset("household")
    zone = site.zones[0]
    edited_zone = zone.with_updates(thermal=zone.thermal.with_updates(resistance_c_per_kw=3.0))
    edited_site = site.with_updates(zones=(edited_zone, *site.zones[1:]))
    assert edited_site.zones[0].thermal.resistance_c_per_kw == 3
    assert get_preset("household").zones[0].thermal.resistance_c_per_kw == 2
    assert get_preset("household") is not site
    with pytest.raises(ValidationError):
        zone.thermal.with_updates(resistance_c_per_kw=0.0)
    with pytest.raises(ValueError):
        get_preset("unknown")


def test_defaults_specification_matches_every_actual_catalog_and_preset_default() -> None:
    content = (Path(__file__).resolve().parents[2] / "docs" / "ASSUMPTIONS.md").read_text(
        encoding="utf-8"
    )
    start = content.index(START_MARKER)
    end = content.index(END_MARKER, start) + len(END_MARKER)
    assert content[start:end] + "\n" == render_default_reference()


def test_default_reference_exposes_overrides_of_shared_location_and_tariff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sites = list_presets()
    changed_site = sites[1].with_updates(
        location=sites[1].location.with_updates(latitude=31.0),
        tariff=sites[1].tariff.with_updates(currency="USD"),
    )
    monkeypatch.setattr("app.domain.defaults.list_presets", lambda: (sites[0], changed_site))
    reference = render_default_reference()
    assert "| `location.latitude` | `31.0` |" in reference
    assert '| `tariff.currency` | `"USD"` |' in reference
