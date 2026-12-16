"""Shared serializable plan, accounting and diagnostic contracts."""

from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, Field, StrictBool, model_validator

from app.domain.base import DomainModel, Fraction, Identifier, Label, NonNegative, Percentage
from app.domain.models import ApplianceKind, Flexibility, Scenario, TariffKind
from app.domain.optimizer import OptimizerMetadata
from app.domain.rules import RuleRunMetadata
from app.domain.weather import WeatherSeries


class ComfortReport(DomainModel):
    status: Literal["measured", "not_applicable"]
    occupied_intervals: Annotated[int, Field(ge=0, strict=True)]
    violating_intervals: Annotated[int, Field(ge=0, strict=True)]
    occupied_hours: NonNegative
    lower_degree_hours: NonNegative
    upper_degree_hours: NonNegative
    unmet_degree_hours: NonNegative
    violation_percent: Percentage | None
    comfort_fraction: Fraction | None
    comfort_percent: Percentage | None
    temperature_sample: Literal["interval_end"] = "interval_end"


class HeatFraction(DomainModel):
    kind: ApplianceKind
    fraction: Fraction


def _default_heat_fractions() -> tuple[HeatFraction, ...]:
    no_room_heat = {
        ApplianceKind.INVERTER_AC,
        ApplianceKind.FIXED_SPEED_AC,
        ApplianceKind.WATER_PUMP,
        ApplianceKind.WATER_HEATER,
        ApplianceKind.EV_CHARGER,
    }
    return tuple(
        HeatFraction(
            kind=kind,
            fraction=(
                0.0
                if kind in no_room_heat
                else 0.1
                if kind == ApplianceKind.WASHING_MACHINE
                else 1.0
            ),
        )
        for kind in ApplianceKind
    )


class LoadSettings(DomainModel):
    heat_fractions: tuple[HeatFraction, ...] = Field(default_factory=_default_heat_fractions)
    estimates: Literal[True] = True

    @model_validator(mode="after")
    def validate_kinds(self) -> Self:
        if len(self.heat_fractions) != len(ApplianceKind) or {
            x.kind for x in self.heat_fractions
        } != set(ApplianceKind):
            raise ValueError("heat fractions must specify every appliance kind exactly once")
        return self


class MetricsSettings(DomainModel):
    grid_emission_factor_kg_per_kwh: NonNegative = 0.5
    terminal_soc_tolerance_kwh: NonNegative = 1e-6
    terminal_value_multiplier: Fraction = 1.0
    terminal_value_per_stored_kwh_override: NonNegative | None = None
    estimates: Literal[True] = True


class FeasibilityIssue(DomainModel):
    code: Label
    explanation: Annotated[str, Field(min_length=1)]
    interval_index: Annotated[int, Field(ge=0, le=95, strict=True)] | None = None
    group_id: Identifier | None = None
    shortfall: NonNegative = 0.0
    unit: Literal["kW", "kWh", "run", "constraint"] = "constraint"


class ScheduledRun(DomainModel):
    group_id: Identifier
    run_id: Identifier
    start_step: Annotated[int, Field(ge=0, le=95, strict=True)]
    power_kw: Annotated[tuple[NonNegative, ...], Field(min_length=1, max_length=96)]


class SharedLoadSchedule(DomainModel):
    input_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    runs: tuple[ScheduledRun, ...]
    issues: tuple[FeasibilityIssue, ...]


class ApplianceInterval(DomainModel):
    group_id: Identifier
    kind: ApplianceKind
    zone_id: Identifier | None
    flexibility: Flexibility
    critical: StrictBool
    requested_kw: NonNegative
    served_kw: NonNegative
    sensible_heat_kw: NonNegative


class ZonePlanInterval(DomainModel):
    zone_id: Identifier
    occupied: StrictBool
    setpoint_c: float | None
    start_temperature_c: float
    indoor_temperature_c: float
    mean_temperature_c: float
    internal_gain_kw: NonNegative
    solar_gain_kw: NonNegative
    requested_cooling_kw: NonNegative
    cooling_kw: NonNegative
    electrical_kw: NonNegative
    reason_code: Label
    explanation: Annotated[str, Field(min_length=1)]


class PlanInterval(DomainModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    grid_available: StrictBool
    tariff_period: Label
    tariff_kind: TariffKind
    price_per_kwh: NonNegative
    solar_potential_kw: NonNegative
    solar_to_load_kw: NonNegative
    solar_to_battery_kw: NonNegative
    solar_export_kw: NonNegative
    solar_curtailed_kw: NonNegative
    grid_to_load_kw: NonNegative
    grid_to_battery_kw: NonNegative
    battery_discharge_kw: NonNegative
    battery_energy_start_kwh: NonNegative
    battery_energy_end_kwh: NonNegative
    battery_soc_percent: Percentage | None
    requested_load_kw: NonNegative
    served_load_kw: NonNegative
    critical_shortfall_kw: NonNegative
    shed_group_ids: tuple[Identifier, ...]
    appliances: tuple[ApplianceInterval, ...]
    zones: tuple[ZonePlanInterval, ...]
    reason_code: Label
    action_codes: tuple[Label, ...]
    explanation: Annotated[str, Field(min_length=1)]
    energy_cost: float

    @property
    def grid_import_kw(self) -> float:
        return self.grid_to_load_kw + self.grid_to_battery_kw

    @property
    def battery_charge_kw(self) -> float:
        return self.solar_to_battery_kw + self.grid_to_battery_kw

    @property
    def balance_residual_kw(self) -> float:
        return (
            self.solar_potential_kw
            + self.grid_import_kw
            + self.battery_discharge_kw
            - self.served_load_kw
            - self.battery_charge_kw
            - self.solar_export_kw
            - self.solar_curtailed_kw
        )


class KPIReport(DomainModel):
    label: Literal["simulated"] = "simulated"
    currency: str
    valid_for_comparison: StrictBool
    import_cost: NonNegative
    export_credit: NonNegative
    demand_cost: NonNegative
    electricity_cost: float
    terminal_surplus_kwh: NonNegative = 0.0
    terminal_value_per_stored_kwh: NonNegative = 0.0
    terminal_energy_credit: NonNegative = 0.0
    battery_wear_cost: NonNegative
    grid_import_kwh: NonNegative
    grid_export_kwh: NonNegative
    peak_hour_grid_kwh: NonNegative
    max_grid_kw: NonNegative
    solar_potential_kwh: NonNegative
    solar_direct_kwh: NonNegative
    solar_charge_kwh: NonNegative
    solar_curtailed_kwh: NonNegative
    solar_self_consumption_percent: Percentage | None
    battery_internal_throughput_kwh: NonNegative
    battery_equivalent_cycles: NonNegative | None
    grid_carbon_kg: NonNegative
    served_load_kwh: NonNegative
    critical_unserved_kwh: NonNegative
    comfort: ComfortReport
    zone_comfort: tuple["ZoneComfortReport", ...]

    @property
    def comparison_cost(self) -> float:
        """Gross bill less explicit inventory valuation; never represented as cash revenue."""
        return self.electricity_cost - self.terminal_energy_credit


class ZoneComfortReport(DomainModel):
    zone_id: Identifier
    comfort: ComfortReport


class PlanResult(DomainModel):
    strategy: Literal["baseline", "baseline_prestart", "rules", "optimizer"]
    scenario: Scenario
    weather: WeatherSeries
    schedule: SharedLoadSchedule
    load_settings: LoadSettings
    metrics_settings: MetricsSettings
    intervals: Annotated[tuple[PlanInterval, ...], Field(min_length=96, max_length=96)]
    issues: tuple[FeasibilityIssue, ...]
    kpis: KPIReport
    rule_metadata: RuleRunMetadata | None = None
    reference_prestart_minutes: Annotated[int, Field(ge=0, le=1440, strict=True)] | None = None
    optimizer_metadata: OptimizerMetadata | None = None
