"""Separate naive fixed-pre-start reference; never changes the occupancy-only baseline."""

from collections.abc import Mapping
from typing import Literal

from app.domain.models import ApplianceGroup, Scenario, Zone
from app.domain.results import LoadSettings, MetricsSettings, PlanResult, SharedLoadSchedule
from app.domain.weather import WeatherSeries
from app.engine.dispatch import EnergyFlows, route_baseline_energy
from app.engine.simulation import SimulationInputs, ZoneControl, simulate_plan
from app.engine.thermal.simulation import occupied_at


class PrestartPolicy:
    strategy: Literal["baseline_prestart"] = "baseline_prestart"

    def __init__(self, inputs: SimulationInputs, lead_minutes: int) -> None:
        self.inputs = inputs
        self.mode = inputs.scenario.mode
        self.lead_steps = lead_minutes // 15
        self.flows: dict[int, EnergyFlows] = {}

    def normal_fraction(
        self, index: int, group: ApplianceGroup, states: Mapping[str, float]
    ) -> float:
        return 1.0

    def choose_target(
        self, index: int, zone: Zone, state: float, extra_heat_kw: float, energy_kwh: float
    ) -> ZoneControl:
        # Do not add pre-start for occupied intervals outside this plan's scored horizon.
        active = any(
            occupied_at(zone, stamp)
            for stamp in self.inputs.timestamps[index : min(96, index + self.lead_steps + 1)]
        )
        return ZoneControl(zone.comfort.preferred_c if active else None)

    def route(
        self,
        index: int,
        energy_kwh: float,
        load_kw: float,
        solar_kw: float,
        *,
        grid_available: bool,
    ) -> EnergyFlows:
        flow = route_baseline_energy(
            self.inputs.scenario.site,
            energy_kwh,
            load_kw,
            solar_kw,
            grid_available=grid_available,
            future_grid_slots=sum(self.inputs.grid_on[index + 1 : 96]),
        )
        self.flows[index] = flow
        return flow

    def interval_actions(self, index: int) -> tuple[str, ...]:
        flow = self.flows[index]
        actions = ["NAIVE_PRESTART_REFERENCE"]
        if flow.battery_discharge_kw > 0:
            actions.append("BATTERY_LOAD_SUPPORT")
        if flow.terminal_restoration:
            actions.append("TERMINAL_SOC_RESTORATION")
        return tuple(actions)


def simulate_prestart_baseline(
    scenario: Scenario,
    weather: WeatherSeries,
    *,
    lead_minutes: int = 360,
    schedule: SharedLoadSchedule | None = None,
    load_settings: LoadSettings | None = None,
    metrics_settings: MetricsSettings | None = None,
) -> PlanResult:
    if type(lead_minutes) is not int or not 0 <= lead_minutes <= 1440 or lead_minutes % 15:
        raise ValueError("pre-start must be a whole 15-minute duration between zero and 24 hours")
    result = simulate_plan(
        scenario,
        weather,
        schedule=schedule,
        load_settings=load_settings,
        metrics_settings=metrics_settings,
        policy_factory=lambda inputs: PrestartPolicy(inputs, lead_minutes),
    )
    return result.with_updates(reference_prestart_minutes=lead_minutes)


def comfort_is_matched(reference: PlanResult, candidate: PlanResult) -> bool:
    if not reference.kpis.valid_for_comparison or not candidate.kpis.valid_for_comparison:
        return False
    if (
        reference.scenario != candidate.scenario
        or reference.weather != candidate.weather
        or reference.schedule != candidate.schedule
        or reference.load_settings != candidate.load_settings
        or reference.metrics_settings != candidate.metrics_settings
    ):
        return False
    before = {z.zone_id: z.comfort for z in reference.kpis.zone_comfort}
    after = {z.zone_id: z.comfort for z in candidate.kpis.zone_comfort}
    return set(before) == set(after) and all(
        before[key].occupied_intervals == after[key].occupied_intervals
        and before[key].violating_intervals == after[key].violating_intervals
        and abs(before[key].unmet_degree_hours - after[key].unmet_degree_hours) <= 1e-9
        for key in before
    )
