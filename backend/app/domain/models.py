"""Site inputs and cross-field constraints. No simulation is performed here."""

from datetime import date
from enum import StrEnum
from math import isclose, isfinite, sqrt
from typing import Annotated, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, StrictBool, field_validator, model_validator

from app.domain.base import (
    DomainModel,
    Fraction,
    Identifier,
    Label,
    NonNegative,
    Percentage,
    Positive,
)
from app.domain.schedules import (
    DutyProfile,
    Minute,
    OccupancySchedule,
    TimeWindow,
    validate_windows,
)


class SiteType(StrEnum):
    HOUSEHOLD = "household"
    APARTMENT = "apartment"
    SCHOOL = "school"
    CLINIC = "clinic"
    SMALL_OFFICE = "small_office"
    COMMUNITY_HALL = "community_hall"


class ApplianceKind(StrEnum):
    CEILING_FAN = "ceiling_fan"
    LED_LIGHT = "led_light"
    INVERTER_AC = "inverter_ac"
    FIXED_SPEED_AC = "fixed_speed_ac"
    WATER_PUMP = "water_pump"
    REFRIGERATOR = "refrigerator"
    WATER_HEATER = "water_heater"
    WASHING_MACHINE = "washing_machine"
    COMPUTER = "computer"
    EV_CHARGER = "ev_charger"
    SERVER = "server"
    MEDICAL_EQUIPMENT = "medical_equipment"


class Flexibility(StrEnum):
    CRITICAL = "critical"
    SHIFTABLE = "shiftable"
    THERMAL = "thermal"
    NORMAL = "normal"


class TariffKind(StrEnum):
    OFF_PEAK = "off_peak"
    SHOULDER = "shoulder"
    PEAK = "peak"


class Mode(StrEnum):
    COST_SAVER = "cost_saver"
    BALANCED = "balanced"
    COMFORT_FIRST = "comfort_first"
    ECO = "eco"
    OUTAGE_READY = "outage_ready"


class ComfortBand(DomainModel):
    minimum_c: Annotated[float, Field(gt=-273.15, strict=True)]
    preferred_c: Annotated[float, Field(gt=-273.15, strict=True)]
    maximum_c: Annotated[float, Field(gt=-273.15, strict=True)]

    @model_validator(mode="after")
    def validate_order(self) -> Self:
        if not self.minimum_c <= self.preferred_c <= self.maximum_c:
            raise ValueError("comfort temperatures must satisfy minimum <= preferred <= maximum")
        return self


class ThermalParameters(DomainModel):
    resistance_c_per_kw: Positive
    capacitance_kwh_per_c: Positive
    background_gain_kw: NonNegative
    occupied_gain_kw: NonNegative
    effective_solar_area_m2: NonNegative


class ACParameters(DomainModel):
    cooling_capacity_kw: Positive
    cop: Positive
    inverter: StrictBool
    minimum_modulation_fraction: Fraction

    @model_validator(mode="after")
    def validate_modulation(self) -> Self:
        if not isfinite(self.rated_watts):
            raise ValueError("AC parameters must yield finite electrical watts")
        if self.inverter and self.minimum_modulation_fraction == 0:
            raise ValueError("inverter minimum modulation must be positive")
        if not self.inverter and self.minimum_modulation_fraction != 1:
            raise ValueError("fixed-speed AC runs at full capacity when on")
        return self

    @property
    def rated_watts(self) -> float:
        return self.cooling_capacity_kw / self.cop * 1000


class Zone(DomainModel):
    id: Identifier
    name: Label
    comfort: ComfortBand
    thermal: ThermalParameters
    occupancy: OccupancySchedule

    @property
    def initial_temperature_c(self) -> float:
        return self.comfort.preferred_c


class ShiftableRun(DomainModel):
    """One whole-group run; power profile is total group kW, not per-unit power."""

    id: Identifier
    energy_per_run_kwh: Positive
    duration_minutes: Annotated[int, Field(gt=0, le=1440, strict=True)]
    earliest_start_minute: Minute
    deadline_minute: Minute
    power_profile_kw: tuple[NonNegative, ...] | None = None

    @model_validator(mode="after")
    def validate_run(self) -> Self:
        if (
            self.duration_minutes % 15
            or self.earliest_start_minute % 15
            or self.deadline_minute % 15
        ):
            raise ValueError("run duration and boundaries must align to 15 minutes")
        if self.duration_minutes > self.deadline_minute - self.earliest_start_minute:
            raise ValueError("run must fit without interruption inside its same-day window")
        if not isfinite(self.maximum_power_kw):
            raise ValueError("run energy and duration must yield finite power")
        if self.power_profile_kw is not None:
            if len(self.power_profile_kw) != self.duration_minutes // 15:
                raise ValueError("run power profile must have one value per 15-minute step")
            if not isclose(
                sum(self.power_profile_kw) * 0.25, self.energy_per_run_kwh, rel_tol=1e-9
            ):
                raise ValueError("run power profile must integrate to requested energy")
        return self

    @property
    def maximum_power_kw(self) -> float:
        if self.power_profile_kw is not None:
            return max(self.power_profile_kw)
        return self.energy_per_run_kwh / (self.duration_minutes / 60)


ESSENTIAL_KINDS = frozenset(
    {ApplianceKind.REFRIGERATOR, ApplianceKind.LED_LIGHT, ApplianceKind.WATER_PUMP}
)
AC_KINDS = frozenset({ApplianceKind.INVERTER_AC, ApplianceKind.FIXED_SPEED_AC})


class ApplianceConfiguration(DomainModel):
    name: Label
    kind: ApplianceKind
    rated_watts: Positive
    flexibility: Flexibility
    critical: StrictBool
    follows_occupancy: StrictBool
    duty_profile: DutyProfile
    ac: ACParameters | None = None
    runs: tuple[ShiftableRun, ...] = ()

    @model_validator(mode="after")
    def validate_configuration(self) -> Self:
        if self.kind in ESSENTIAL_KINDS and not self.critical:
            raise ValueError("refrigerators, lights and pumps must remain critical")
        if self.critical != (self.flexibility == Flexibility.CRITICAL):
            raise ValueError("criticality and critical flexibility must agree")
        if self.flexibility != Flexibility.SHIFTABLE and self.runs:
            raise ValueError("only shiftable appliances can have schedulable runs")
        if self.flexibility == Flexibility.SHIFTABLE:
            if self.follows_occupancy:
                raise ValueError("uninterrupted shiftable runs cannot be gated by occupancy")
            if (
                self.duty_profile.idle_fraction
                or self.duty_profile.weekday
                or self.duty_profile.weekend
            ):
                raise ValueError(
                    "shiftable demand must come from runs, not an additional duty profile"
                )
        if self.kind in AC_KINDS:
            if self.ac is None:
                raise ValueError("AC appliances require cooling parameters")
            if self.ac.inverter != (self.kind == ApplianceKind.INVERTER_AC):
                raise ValueError("AC kind and inverter setting must agree")
            if not isclose(self.rated_watts, self.ac.rated_watts, rel_tol=1e-9):
                raise ValueError("AC rated watts must equal cooling capacity / COP * 1000")
            if self.flexibility != Flexibility.THERMAL:
                raise ValueError("AC appliances use thermal flexibility")
        elif self.ac is not None:
            raise ValueError("non-AC appliances cannot carry cooling parameters")
        if len({run.id for run in self.runs}) != len(self.runs):
            raise ValueError("run IDs must be unique within an appliance group")
        return self


class ApplianceGroup(ApplianceConfiguration):
    id: Identifier
    zone_id: Identifier | None
    count: Annotated[int, Field(ge=0, strict=True)]

    @model_validator(mode="after")
    def validate_group(self) -> Self:
        if self.follows_occupancy and self.zone_id is None:
            raise ValueError("occupancy-following appliances require a zone")
        if self.kind in AC_KINDS and self.zone_id is None:
            raise ValueError("AC appliances require a zone")
        if self.count == 0 and self.runs:
            raise ValueError("a zero-count group cannot request runs")
        if self.count > 0 and self.flexibility == Flexibility.SHIFTABLE and not self.runs:
            raise ValueError("shiftable groups must specify their requested runs")
        try:
            installed_kw = self.rated_watts / 1000 * self.count
        except OverflowError as error:
            raise ValueError("installed group power must be finite") from error
        if not isfinite(installed_kw):
            raise ValueError("installed group power must be finite")
        for run in self.runs:
            if run.maximum_power_kw > installed_kw + 1e-9:
                raise ValueError("run power exceeds installed group capacity")
        return self


class SolarArray(DomainModel):
    capacity_kw: NonNegative = 0.0
    derate_fraction: Annotated[float, Field(gt=0, le=1, strict=True)] = 0.8
    net_metering_enabled: StrictBool = False


class Battery(DomainModel):
    capacity_kwh: NonNegative = 0.0
    max_charge_kw: NonNegative = 0.0
    max_discharge_kw: NonNegative = 0.0
    initial_soc_percent: Percentage = 50.0
    reserve_soc_percent: Percentage = 20.0
    minimum_soc_percent: Percentage = 0.0
    maximum_soc_percent: Percentage = 100.0
    round_trip_efficiency: Annotated[float, Field(gt=0, le=1, strict=True)] = 0.9
    wear_cost_per_kwh: NonNegative = 0.0

    @model_validator(mode="after")
    def validate_soc(self) -> Self:
        if self.minimum_soc_percent >= self.maximum_soc_percent:
            raise ValueError("physical SOC minimum must be below maximum")
        if not self.minimum_soc_percent <= self.initial_soc_percent <= self.maximum_soc_percent:
            raise ValueError("initial SOC must lie inside physical bounds")
        if not self.minimum_soc_percent <= self.reserve_soc_percent <= self.maximum_soc_percent:
            raise ValueError("reserve SOC must lie inside physical bounds")
        if self.capacity_kwh == 0 and (self.max_charge_kw or self.max_discharge_kw):
            raise ValueError("an absent battery cannot charge or discharge")
        return self

    @property
    def charge_efficiency(self) -> float:
        return sqrt(self.round_trip_efficiency)

    @property
    def discharge_efficiency(self) -> float:
        return sqrt(self.round_trip_efficiency)


class TariffPeriod(DomainModel):
    name: Label
    kind: TariffKind
    window: TimeWindow
    price_per_kwh: NonNegative


class Tariff(DomainModel):
    name: Label
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")] = "PKR"
    weekday: tuple[TariffPeriod, ...]
    weekend: tuple[TariffPeriod, ...]
    export_price_per_kwh: NonNegative = 0.0
    monthly_demand_charge_per_kw: NonNegative = 0.0
    prior_month_to_date_peak_kw: NonNegative = 0.0

    @model_validator(mode="after")
    def validate_coverage(self) -> Self:
        for periods in (self.weekday, self.weekend):
            validate_windows(tuple(period.window for period in periods), cover_day=True)
            if len({period.name for period in periods}) != len(periods):
                raise ValueError("period names must be unique within a tariff day variant")
        return self


class Location(DomainModel):
    city: Label
    latitude: Annotated[float, Field(ge=-90, le=90, strict=True)]
    longitude: Annotated[float, Field(ge=-180, le=180, strict=True)]
    timezone: Label = "Asia/Karachi"

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError("timezone must be a known IANA timezone") from error
        return value


class Site(DomainModel):
    id: Identifier
    name: Label
    site_type: SiteType
    location: Location
    zones: Annotated[tuple[Zone, ...], Field(min_length=1)]
    appliances: tuple[ApplianceGroup, ...]
    solar: SolarArray
    battery: Battery
    inverter_ac_limit_kw: NonNegative
    tariff: Tariff

    @model_validator(mode="after")
    def validate_references(self) -> Self:
        zone_ids = {zone.id for zone in self.zones}
        if len(zone_ids) != len(self.zones):
            raise ValueError("zone IDs must be unique")
        if len({group.id for group in self.appliances}) != len(self.appliances):
            raise ValueError("appliance group IDs must be unique")
        for group in self.appliances:
            if group.zone_id is not None and group.zone_id not in zone_ids:
                raise ValueError(f"unknown zone reference: {group.zone_id}")
        if (
            self.solar.capacity_kw > 0 or self.battery.capacity_kwh > 0
        ) and not self.inverter_ac_limit_kw:
            raise ValueError("solar or battery assets require a positive hybrid inverter limit")
        return self


class Scenario(DomainModel):
    id: Identifier
    name: Label
    site: Site
    start_date: date
    mode: Mode = Mode.BALANCED
    random_seed: Annotated[int, Field(ge=0, strict=True)] = 42
    grid_outages: tuple[TimeWindow, ...] = ()

    @model_validator(mode="after")
    def validate_outages(self) -> Self:
        validate_windows(self.grid_outages)
        return self
