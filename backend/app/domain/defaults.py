"""Deterministic specification reference for every catalog and preset input default."""

import json
from pathlib import Path

from pydantic import JsonValue

from app.domain.catalog import get_catalog, get_catalog_entry
from app.domain.models import ApplianceKind, Battery, SolarArray
from app.domain.presets import list_presets

START_MARKER = "<!-- M1-DEFAULTS:START -->"
END_MARKER = "<!-- M1-DEFAULTS:END -->"

JUSTIFICATIONS = {
    "id": "Readable example reference key; update linked references together when editing.",
    "name": "Human-readable example label; replace with the site's actual label.",
    "kind": "Example equipment category selects the relevant validated input structure.",
    "site_type": "Example site category selects a starting inventory, not measured behavior.",
    "count": "Small illustrative inventory; replace with surveyed appliance counts.",
    "zone_id": "Example equipment placement associates demand with its room or the whole site.",
    "rated_watts": "Per-unit electrical estimate; replace with actual nameplate watts.",
    "flexibility": "Example demand class implements the approved shedding tiers.",
    "critical": "Approved essential service; mandatory kinds cannot be downgraded.",
    "follows_occupancy": "Example gating limits demand to occupied rooms.",
    "fraction": "Example power fraction or AC availability; replace with actual duty.",
    "idle_fraction": "Zero avoids inventing operation outside the documented duty windows.",
    "start_minute": "Example local-clock start on the 15-minute grid; edit to match actual use.",
    "end_minute": "Example exclusive local-clock end; 1440 means the end of the same day.",
    "weekday": "Empty weekday windows represent no scheduled weekday use.",
    "weekend": "Empty weekend windows represent no scheduled weekend use.",
    "ac": "Null means this appliance has no AC cooling model.",
    "runs": "Empty means this fixed or thermal load has no scheduler-controlled runs.",
    "cooling_capacity_kw": "Thermal capacity estimate; replace with installed cooling kW.",
    "cop": "Illustrative cooling-to-electric ratio; replace with a suitable equipment estimate.",
    "inverter": "Example AC technology determines modulation versus fixed-speed cycling.",
    "minimum_modulation_fraction": "Estimated minimum output; fixed-speed output is full when on.",
    "energy_per_run_kwh": "Example job energy request; replace with actual required kWh.",
    "duration_minutes": "Example uninterrupted run length on the 15-minute simulation grid.",
    "earliest_start_minute": "Example permitted start boundary, not a scheduled start.",
    "deadline_minute": "Example same-day completion deadline; the whole run must fit before it.",
    "power_profile_kw": "Null means constant requested energy divided by run hours.",
    "minimum_c": "Example lower bound allows limited pre-cooling.",
    "preferred_c": "Example preference also sets initial indoor temperature.",
    "maximum_c": "Example ceiling measures discomfort; feasibility is not promised.",
    "resistance_c_per_kw": "Envelope-resistance estimate; calibrate from building data.",
    "capacitance_kwh_per_c": "Thermal-mass estimate represents temperature inertia.",
    "background_gain_kw": "Residual heat estimate excludes modeled appliance heat.",
    "occupied_gain_kw": "Added occupant-heat estimate; calibrate to actual use.",
    "effective_solar_area_m2": "Effective glazing/shading estimate, not floor area.",
    "city": "Karachi is the illustrative hot-climate location; users select their actual city.",
    "latitude": "Rounded example Karachi latitude; verify actual site coordinates.",
    "longitude": "Rounded example Karachi longitude; verify actual site coordinates.",
    "timezone": "Asia/Karachi is the user-approved editable timezone default.",
    "currency": "PKR is the user-approved example currency, configurable independently of amounts.",
    "price_per_kwh": "Invented tariff example; replace with the actual billed rate.",
    "export_price_per_kwh": "Zero avoids assuming export revenue before an agreement is supplied.",
    "monthly_demand_charge_per_kw": "Zero until the actual demand-charge rate is supplied.",
    "prior_month_to_date_peak_kw": "Unknown peak estimated as zero; disclose in cost reports.",
    "capacity_kw": "Illustrative solar size; zero in the standalone model represents absent solar.",
    "derate_fraction": "The blueprint's 0.8 example allows aggregate solar conversion losses.",
    "net_metering_enabled": "Disabled until the user supplies an applicable export arrangement.",
    "capacity_kwh": "Example storage size; zero represents an absent battery.",
    "max_charge_kw": "Example charge limit; zero disables an absent battery.",
    "max_discharge_kw": "Example discharge limit; zero disables an absent battery.",
    "initial_soc_percent": "Approved 50% starting state makes comparisons fair.",
    "reserve_soc_percent": "Approved 20% reserve is accessible during outages.",
    "minimum_soc_percent": "Example physical minimum; replace with hardware limits.",
    "maximum_soc_percent": "Example physical maximum; replace with hardware limits.",
    "round_trip_efficiency": "Example 90% efficiency, split evenly by square root.",
    "wear_cost_per_kwh": "Zero until a monetary wear estimate is supplied.",
    "inverter_ac_limit_kw": "Example single-hybrid-inverter AC output limit.",
}


def flatten(value: JsonValue, path: str = "") -> dict[str, JsonValue]:
    if isinstance(value, dict) and value:
        return {
            key: leaf
            for name, child in value.items()
            for key, leaf in flatten(child, f"{path}.{name}" if path else name).items()
        }
    if isinstance(value, list) and value:
        return {
            key: leaf
            for index, child in enumerate(value)
            for key, leaf in flatten(child, f"{path}[{index}]").items()
        }
    return {path: value}


def render_table(values: dict[str, JsonValue]) -> list[str]:
    lines = ["| Field | Editable estimate | One-line justification |", "| --- | --- | --- |"]
    for path, value in values.items():
        field = path.rsplit(".", 1)[-1].split("[", 1)[0]
        reason = JUSTIFICATIONS[field]
        encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        lines.append(f"| `{path}` | `{encoded}` | {reason} |")
    return lines


def render_default_reference() -> str:
    sites = list_presets()
    lines = [
        START_MARKER,
        "## M1 complete default reference",
        "",
        "Every value below is an **editable estimate**, not a measured rating, "
        "calibrated building, "
        "current tariff, or simulation result. Each leaf value has a one-line justification. "
        "Edits must still satisfy hard safety rules, reference integrity, and physical validation. "
        "IDs and names are example labels; enum choices and booleans are example configuration. "
        "The 15-minute grid and required critical service are specification constraints, "
        "not estimates.",
        "",
        "Models are immutable snapshots. Edit through `with_updates(...)` or validated JSON, "
        "including dependent fields together (for example AC capacity, COP, "
        "and rated watts). "
        "Pydantic's unchecked `model_copy(update=...)` is not a validated edit API.",
        "",
        "Duty fractions are interval-average fractions of rated watts; for AC they "
        "are availability, with actual power determined later by the thermal model. "
        "Unlisted duty times use idle_fraction. "
        "Occupancy-following demand is gated by that zone's weekday/weekend occupancy. "
        "Each weekday/weekend variant describes that calendar day's clock coverage, including "
        "both pieces of a crossing-midnight window. Saturdays and Sundays are weekends. "
        "Empty occupancy means unoccupied, not missing data. Shiftable run energy is total group "
        "energy; the group factory scales one-unit catalog runs by count. A null run power profile "
        "means constant power = energy / (duration_minutes / 60). "
        "No start time is scheduled in M1.",
        "",
        "### Standalone asset defaults",
        "",
        *render_table(
            flatten(
                {
                    "solar": SolarArray().model_dump(mode="json"),
                    "battery": Battery().model_dump(mode="json"),
                }
            )
        ),
        "",
        "### Scenario defaults",
        "",
        "| Field | Editable estimate | One-line justification |",
        "| --- | --- | --- |",
        '| `mode` | `"balanced"` | Neutral example mode; weights arrive in M5. |',
        "| `random_seed` | `42` | Fixed example seed makes later synthetic runs reproducible. |",
        "| `grid_outages` | `[]` | No outage is assumed until the user requests one. |",
        "",
        "Scenario id, name, site and start_date are required; there is no implicit current date. "
        "An empty site appliance tuple represents no installed appliances; "
        "zones may exist without AC. Zero-count non-running groups are valid. "
        "Every unlisted appliance kind has an editable estimated count of zero: "
        "no unlisted equipment is assumed installed. "
        "Missing runs are rejected for installed shiftable groups. "
        "The additional normal flexibility class represents the approved "
        "non-critical normal shedding tier; "
        "critical, shiftable and thermal classes are preserved.",
        "",
        "### Shared preset location and tariff",
        "",
        *render_table(
            flatten(
                {
                    "location": sites[0].location.model_dump(mode="json"),
                    "tariff": sites[0].tariff.model_dump(mode="json"),
                }
            )
        ),
        "",
    ]
    for entry in get_catalog():
        lines.extend([f"### Catalog: {entry.kind.value}", "", entry.justification, ""])
        lines.extend(
            render_table(flatten(entry.model_dump(mode="json", exclude={"justification"})))
        )
        lines.append("")
    for site in sites:
        lines.extend(
            [
                f"### Preset: {site.site_type.value}",
                "",
                "Location and tariff use the shared table except explicit overrides below. "
                "Appliance groups inherit "
                "every catalog value except the explicit overrides below. All listed values "
                "and inherited values remain editable estimates.",
                "",
            ]
        )
        site_values = site.model_dump(mode="json", exclude={"zones", "appliances"})
        if site.location == sites[0].location:
            del site_values["location"]
        if site.tariff == sites[0].tariff:
            del site_values["tariff"]
        lines.extend(render_table(flatten(site_values)))
        lines.append("")
        for zone in site.zones:
            lines.extend([f"#### Zone: {site.site_type.value}/{zone.id}", ""])
            lines.extend(render_table(flatten(zone.model_dump(mode="json"))))
            lines.extend(
                [
                    "",
                    f"Initial indoor temperature is `{zone.initial_temperature_c}` degrees C, "
                    "derived from the editable preferred setpoint "
                    "as required by the specification.",
                    "",
                ]
            )
        for group in site.appliances:
            lines.extend([f"#### Group: {site.site_type.value}/{group.id}", ""])
            reference = get_catalog_entry(group.kind).model_dump(
                mode="json", exclude={"justification"}
            )
            actual = group.model_dump(mode="json")
            overrides = {
                key: value
                for key, value in actual.items()
                if key not in reference or value != reference[key]
            }
            lines.append(f"Inherits `{ApplianceKind(group.kind).value}` catalog defaults.")
            lines.append("")
            lines.extend(render_table(flatten(overrides)))
            lines.append("")
    lines.extend([END_MARKER, ""])
    return "\n".join(lines)


def update_assumptions(path: Path) -> None:
    """Explicit documentation command; the renderer and all input construction stay pure."""
    content = path.read_text(encoding="utf-8")
    rendered = render_default_reference()
    if START_MARKER in content:
        before, remainder = content.split(START_MARKER, 1)
        _, after = remainder.split(END_MARKER, 1)
        content = before + rendered.rstrip() + after
    else:
        content = content.rstrip() + "\n\n" + rendered
    path.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    update_assumptions(Path(__file__).resolve().parents[3] / "docs" / "ASSUMPTIONS.md")
