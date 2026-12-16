"""Independent interval audits of energy, storage, service and inverter constraints."""

from collections.abc import Sequence
from math import fsum, isclose
from zoneinfo import ZoneInfo

from app.domain.models import Scenario
from app.domain.results import FeasibilityIssue, LoadSettings, PlanInterval, SharedLoadSchedule
from app.domain.weather import WeatherSeries
from app.engine.battery import battery_limits, energy_bounds, initial_energy
from app.engine.environment.timebase import STEP_HOURS, STEP_SECONDS
from app.engine.loads import build_load_profiles, grid_availability
from app.engine.thermal.rc import cooling_required_kw, rc_step
from app.engine.thermal.simulation import occupied_at

AUDIT_TOLERANCE = 1e-8


def audit_intervals(
    scenario: Scenario,
    intervals: Sequence[PlanInterval],
    *,
    weather: WeatherSeries | None = None,
    schedule: SharedLoadSchedule | None = None,
    load_settings: LoadSettings | None = None,
) -> tuple[FeasibilityIssue, ...]:
    """Return explicit diagnostics, including impossible critical service/terminal SOC."""
    site = scenario.site
    battery = site.battery
    minimum, maximum = energy_bounds(battery)
    issues: list[FeasibilityIssue] = []
    previous = initial_energy(battery)
    if len(intervals) != 96:
        raise ValueError("a daily plan must contain 96 intervals")
    groups = {g.id: g for g in site.appliances}
    states = {z.id: z.initial_temperature_c for z in site.zones}
    expected_loads = (
        build_load_profiles(site, tuple(x.starts_at for x in intervals), schedule)
        if schedule is not None
        else {}
    )
    heat = {h.kind: h.fraction for h in (load_settings or LoadSettings()).heat_fractions}
    grid_on = grid_availability(scenario, tuple(x.starts_at for x in intervals))
    for index, x in enumerate(intervals):

        def fail(
            code: str,
            explanation: str,
            shortfall: float = 0.0,
            unit: str = "constraint",
            interval_index: int = index,
        ) -> None:
            # Unit literals are selected at the two call sites below.
            issues.append(
                FeasibilityIssue(
                    code=code,
                    explanation=explanation,
                    interval_index=interval_index,
                    shortfall=max(0.0, shortfall),
                    unit="kW" if unit == "kW" else "constraint",
                )
            )

        def close(a: float, b: float) -> bool:
            return isclose(a, b, abs_tol=AUDIT_TOLERANCE, rel_tol=0)

        if x.grid_available != grid_on[index]:
            fail("GRID_AVAILABILITY", "Output changed the scenario's outage availability.")

        if not close(x.balance_residual_kw, 0):
            fail(
                "ENERGY_BALANCE",
                "Supply does not equal served demand, storage, export and curtailment.",
            )
        if not close(
            x.solar_potential_kw,
            x.solar_to_load_kw + x.solar_to_battery_kw + x.solar_export_kw + x.solar_curtailed_kw,
        ):
            fail("SOLAR_BALANCE", "Solar allocation does not equal available generation.")
        if not close(x.served_load_kw, fsum(a.served_kw for a in x.appliances)) or not close(
            x.requested_load_kw, fsum(a.requested_kw for a in x.appliances)
        ):
            fail("LOAD_BALANCE", "Appliance powers do not reconcile to total load.")
        if not close(
            x.served_load_kw, x.solar_to_load_kw + x.grid_to_load_kw + x.battery_discharge_kw
        ):
            fail("LOAD_SUPPLY_BALANCE", "Direct sources do not reconcile to served load.")
        if any(a.served_kw > a.requested_kw + AUDIT_TOLERANCE for a in x.appliances):
            fail("LOAD_OVER_SERVICE", "Served appliance power exceeds its request.")
        if len(x.appliances) != len(groups) or {a.group_id for a in x.appliances} != set(groups):
            fail("APPLIANCE_IDENTITIES", "Every installed group must appear exactly once.")
        for a in x.appliances:
            group = groups.get(a.group_id)
            if group is None:
                continue
            if (a.critical, a.kind, a.zone_id, a.flexibility) != (
                group.critical,
                group.kind,
                group.zone_id,
                group.flexibility,
            ):
                fail(
                    "APPLIANCE_METADATA", "Output changed installed criticality or group identity."
                )
            if group.id in expected_loads and not close(
                a.requested_kw, expected_loads[group.id][index]
            ):
                fail("LOAD_OBLIGATION", "Requested load changed its fixed profile or shared run.")
            if not close(
                a.sensible_heat_kw,
                a.served_kw * heat[group.kind] if group.zone_id is not None else 0.0,
            ):
                fail(
                    "APPLIANCE_HEAT",
                    "Served electrical load does not match documented sensible heat.",
                )
            if a.served_kw > group.rated_watts * group.count / 1000 + AUDIT_TOLERANCE:
                fail("APPLIANCE_POWER", "Appliance service exceeds installed electrical power.")
        if len(x.zones) != len(site.zones) or {z.zone_id for z in x.zones} != set(states):
            fail("ZONE_IDENTITIES", "Every configured zone must appear exactly once.")
        for z in x.zones:
            zone = next((zone for zone in site.zones if zone.id == z.zone_id), None)
            if zone is None:
                continue
            occupied = occupied_at(zone, x.starts_at.astimezone(ZoneInfo(site.location.timezone)))
            if z.occupied != occupied:
                fail(
                    "OCCUPANCY_ACCOUNTING",
                    "Output changed the configured local occupancy schedule.",
                )
            internal = (
                zone.thermal.background_gain_kw
                + (zone.thermal.occupied_gain_kw if occupied else 0.0)
                + fsum(a.sensible_heat_kw for a in x.appliances if a.zone_id == z.zone_id)
            )
            electrical = fsum(
                a.served_kw
                for a in x.appliances
                for group in (groups.get(a.group_id),)
                if a.zone_id == z.zone_id and group is not None and group.ac is not None
            )
            cooling = fsum(
                a.served_kw * group.ac.cop
                for a in x.appliances
                for group in (groups.get(a.group_id),)
                if a.zone_id == z.zone_id and group is not None and group.ac is not None
            )
            if not close(z.electrical_kw, electrical) or not close(z.cooling_kw, cooling):
                fail("COOLING_POWER", "Zone cooling does not reconcile to AC electrical power/COP.")
            if not close(z.internal_gain_kw, internal):
                fail(
                    "ZONE_HEAT", "Background, occupied and served appliance heat do not reconcile."
                )
            if not close(z.start_temperature_c, states[z.zone_id]):
                fail("THERMAL_CONTINUITY", "Room state was reset between intervals.")
            if weather is not None:
                solar_gain = (
                    zone.thermal.effective_solar_area_m2 * weather.irradiance_w_m2[index] / 1000
                )
                expected_step = rc_step(
                    zone.thermal,
                    states[z.zone_id],
                    weather.temperature_c[index],
                    internal_gain_kw=internal,
                    solar_gain_kw=solar_gain,
                    cooling_kw=z.cooling_kw,
                    reference_temperature_c=z.setpoint_c if z.requested_cooling_kw > 0 else None,
                )
                request = (
                    0.0
                    if z.setpoint_c is None
                    else cooling_required_kw(
                        zone.thermal,
                        states[z.zone_id],
                        weather.temperature_c[index],
                        z.setpoint_c,
                        internal_gain_kw=internal,
                        solar_gain_kw=solar_gain,
                    )
                )
                if not close(z.requested_cooling_kw, request):
                    fail(
                        "COOLING_REQUEST",
                        "Cooling request does not match the room's physical need.",
                    )
                if (
                    not close(z.solar_gain_kw, solar_gain)
                    or not close(z.indoor_temperature_c, expected_step.end_temperature_c)
                    or not close(z.mean_temperature_c, expected_step.mean_temperature_c)
                ):
                    fail(
                        "THERMAL_DYNAMICS", "Room temperature violates the shared RC heat balance."
                    )
            states[z.zone_id] = z.indoor_temperature_c
        missing = fsum(max(0.0, a.requested_kw - a.served_kw) for a in x.appliances if a.critical)
        if not close(missing, x.critical_shortfall_kw):
            fail("CRITICAL_ACCOUNTING", "Critical shortage is not reported accurately.")
        if missing > AUDIT_TOLERANCE:
            fail(
                "CRITICAL_SUPPLY_INFEASIBLE",
                "Physical supply cannot serve all hard critical demand.",
                missing,
                "kW",
            )
        if any(a.critical and a.group_id in x.shed_group_ids for a in x.appliances):
            fail("CRITICAL_SHEDDING", "A critical appliance was intentionally shed.")
        expected = previous + STEP_HOURS * (
            battery.charge_efficiency * x.battery_charge_kw
            - x.battery_discharge_kw / battery.discharge_efficiency
        )
        if not close(x.battery_energy_start_kwh, previous) or not close(
            x.battery_energy_end_kwh, expected
        ):
            fail("SOC_DYNAMICS", "Battery continuity or split-efficiency dynamics is violated.")
        if not minimum - AUDIT_TOLERANCE <= x.battery_energy_end_kwh <= maximum + AUDIT_TOLERANCE:
            fail("SOC_BOUNDS", "Battery energy violates physical bounds.")
        expected_soc = (
            100 * x.battery_energy_end_kwh / battery.capacity_kwh if battery.capacity_kwh else None
        )
        if (expected_soc is None) != (x.battery_soc_percent is None) or (
            expected_soc is not None
            and x.battery_soc_percent is not None
            and not close(expected_soc, x.battery_soc_percent)
        ):
            fail("SOC_ACCOUNTING", "Reported SOC does not match stored energy.")
        limits = battery_limits(battery, previous, grid_available=x.grid_available)
        if (
            x.battery_charge_kw > limits.charge_kw + AUDIT_TOLERANCE
            or x.battery_discharge_kw > limits.discharge_kw + AUDIT_TOLERANCE
        ):
            fail("BATTERY_POWER_LIMIT", "Charge/discharge exceeds physical or reserve limits.")
        if x.battery_charge_kw > AUDIT_TOLERANCE and x.battery_discharge_kw > AUDIT_TOLERANCE:
            fail("BATTERY_OPPOSING_FLOWS", "Battery charges and discharges simultaneously.")
        if (
            x.solar_to_load_kw + x.solar_export_kw + x.battery_discharge_kw
            > site.inverter_ac_limit_kw + AUDIT_TOLERANCE
        ):
            fail(
                "INVERTER_OUTPUT_LIMIT",
                "Combined PV/battery AC output exceeds the single inverter rating.",
            )
        if x.grid_to_battery_kw > site.inverter_ac_limit_kw + AUDIT_TOLERANCE:
            fail("INVERTER_CHARGE_LIMIT", "Grid charging exceeds inverter rectifier rating.")
        if (
            x.grid_to_battery_kw > AUDIT_TOLERANCE
            and x.solar_to_load_kw + x.solar_export_kw + x.battery_discharge_kw > AUDIT_TOLERANCE
        ):
            fail("INVERTER_OPPOSING_FLOWS", "The single hybrid AC port has opposing flows.")
        if x.grid_import_kw > AUDIT_TOLERANCE and x.solar_export_kw > AUDIT_TOLERANCE:
            fail("GRID_OPPOSING_FLOWS", "Import and export occur simultaneously.")
        if not site.solar.net_metering_enabled and x.solar_export_kw > AUDIT_TOLERANCE:
            fail("NET_METERING_DISABLED", "Export occurs without enabled net metering.")
        if not x.grid_available and (
            x.grid_import_kw > AUDIT_TOLERANCE or x.solar_export_kw > AUDIT_TOLERANCE
        ):
            fail("OUTAGE_GRID_FLOW", "Grid flow occurs during an outage.")
        if not close(x.ends_at.timestamp() - x.starts_at.timestamp(), STEP_SECONDS) or (
            index and not close(x.starts_at.timestamp(), intervals[index - 1].ends_at.timestamp())
        ):
            fail("TIME_CONTINUITY", "Plan intervals must be contiguous 15-minute intervals.")
        cost = STEP_HOURS * (
            x.grid_import_kw * x.price_per_kwh
            - x.solar_export_kw * site.tariff.export_price_per_kwh
        )
        if not close(cost, x.energy_cost):
            fail(
                "COST_ACCOUNTING",
                "Interval energy cost does not reconcile to actual imports/exports.",
            )
        previous = x.battery_energy_end_kwh
    if previous + AUDIT_TOLERANCE < initial_energy(battery):
        issues.append(
            FeasibilityIssue(
                code="TERMINAL_SOC_INFEASIBLE",
                interval_index=95,
                shortfall=initial_energy(battery) - previous,
                unit="kWh",
                explanation=(
                    "Ending stored energy is below initial SOC; "
                    "this diagnostic is ineligible for comparison."
                ),
            )
        )
    return tuple(issues)
