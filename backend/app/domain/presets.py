"""Six deterministic example sites; all physical and schedule inputs are editable estimates."""

from dataclasses import dataclass

from app.domain.catalog import make_appliance_group
from app.domain.models import (
    ACParameters,
    ApplianceGroup,
    ApplianceKind,
    Battery,
    ComfortBand,
    Location,
    Site,
    SiteType,
    SolarArray,
    Tariff,
    TariffKind,
    TariffPeriod,
    ThermalParameters,
    Zone,
)
from app.domain.schedules import OccupancySchedule, TimeWindow


@dataclass(frozen=True)
class ZoneSpec:
    id: str
    name: str
    thermal: tuple[float, float, float, float, float]
    cooling_kw: float
    cop: float
    comfort: tuple[float, float, float]
    weekday: tuple[tuple[int, int], ...]
    weekend: tuple[tuple[int, int], ...]
    fans: int
    lights: int
    computers: int = 0


ZONE_SPECS: dict[SiteType, tuple[ZoneSpec, ...]] = {
    SiteType.HOUSEHOLD: (
        ZoneSpec(
            "living",
            "Living room",
            (4.0, 3.0, 0.15, 0.4, 1.5),
            8.5,
            3.2,
            (23, 25, 27),
            ((360, 540), (1020, 1380)),
            ((480, 1380),),
            2,
            6,
            1,
        ),
        ZoneSpec(
            "bedroom",
            "Bedroom",
            (4.0, 2.5, 0.08, 0.2, 0.8),
            3.5,
            3.2,
            (23, 25, 27),
            ((1320, 480),),
            ((1320, 480),),
            1,
            2,
        ),
    ),
    SiteType.APARTMENT: (
        ZoneSpec(
            "main",
            "Main room",
            (4.0, 3.0, 0.12, 0.3, 1.0),
            7.0,
            3.2,
            (23, 25, 27),
            ((0, 540), (1020, 1440)),
            ((0, 1440),),
            2,
            4,
            1,
        ),
    ),
    SiteType.SCHOOL: (
        ZoneSpec(
            "classroom-a",
            "Classroom A",
            (3.0, 5.0, 0.1, 2.0, 2.0),
            14.5,
            3.0,
            (23, 25, 28),
            ((480, 840),),
            (),
            4,
            8,
        ),
        ZoneSpec(
            "classroom-b",
            "Classroom B",
            (3.0, 5.0, 0.1, 2.0, 2.0),
            14.5,
            3.0,
            (23, 25, 28),
            ((480, 840),),
            (),
            4,
            8,
        ),
        ZoneSpec(
            "office",
            "School office",
            (4.0, 3.0, 0.1, 0.4, 1.0),
            10.0,
            3.2,
            (23, 25, 27),
            ((480, 960),),
            (),
            1,
            3,
            3,
        ),
    ),
    SiteType.CLINIC: (
        ZoneSpec(
            "waiting",
            "Waiting room",
            (4.0, 4.0, 0.15, 0.8, 1.5),
            11.0,
            3.2,
            (23, 25, 27),
            ((480, 1200),),
            ((480, 1200),),
            2,
            6,
        ),
        ZoneSpec(
            "treatment",
            "Treatment room",
            (4.0, 3.5, 0.15, 0.4, 0.8),
            9.5,
            3.2,
            (22, 24, 26),
            ((480, 1200),),
            ((480, 1200),),
            1,
            4,
        ),
        ZoneSpec(
            "dispensary",
            "Dispensary",
            (4.0, 3.0, 0.1, 0.2, 0.5),
            7.5,
            3.2,
            (22, 24, 26),
            ((480, 1320),),
            ((480, 1320),),
            1,
            2,
        ),
    ),
    SiteType.SMALL_OFFICE: (
        ZoneSpec(
            "workspace",
            "Workspace",
            (4.0, 4.0, 0.15, 0.6, 1.5),
            10.5,
            3.2,
            (23, 25, 27),
            ((540, 1080),),
            (),
            2,
            6,
            4,
        ),
        ZoneSpec(
            "shop",
            "Shop front",
            (4.0, 3.0, 0.15, 0.4, 1.2),
            10.5,
            3.2,
            (23, 25, 27),
            ((600, 1200),),
            ((600, 1200),),
            1,
            4,
            1,
        ),
    ),
    SiteType.COMMUNITY_HALL: (
        ZoneSpec(
            "hall",
            "Main hall",
            (2.0, 8.0, 0.2, 3.0, 3.0),
            20.0,
            3.0,
            (23, 25, 28),
            ((300, 360), (720, 840), (1020, 1260)),
            ((300, 360), (720, 840), (1020, 1260)),
            12,
            24,
        ),
    ),
}

ASSET_SPECS: dict[SiteType, tuple[float, float, float, float]] = {
    SiteType.HOUSEHOLD: (5.0, 10.0, 3.0, 5.0),
    SiteType.APARTMENT: (2.0, 5.0, 2.0, 3.0),
    SiteType.SCHOOL: (12.0, 20.0, 8.0, 15.0),
    SiteType.CLINIC: (8.0, 15.0, 5.0, 10.0),
    SiteType.SMALL_OFFICE: (6.0, 10.0, 4.0, 8.0),
    SiteType.COMMUNITY_HALL: (10.0, 15.0, 6.0, 12.0),
}

PRESET_NAMES: dict[SiteType, str] = {
    SiteType.HOUSEHOLD: "Household",
    SiteType.APARTMENT: "Apartment",
    SiteType.SCHOOL: "School or Institute",
    SiteType.CLINIC: "Clinic",
    SiteType.SMALL_OFFICE: "Small Office or Shop",
    SiteType.COMMUNITY_HALL: "Mosque or Community Hall",
}


def example_tariff() -> Tariff:
    def periods(prices: tuple[float, float, float]) -> tuple[TariffPeriod, ...]:
        return tuple(
            TariffPeriod(
                name=name,
                kind=kind,
                price_per_kwh=price,
                window=TimeWindow(start_minute=start, end_minute=end),
            )
            for name, kind, start, end, price in (
                ("Off-peak", TariffKind.OFF_PEAK, 1320, 360, prices[0]),
                ("Shoulder", TariffKind.SHOULDER, 360, 1080, prices[1]),
                ("Peak", TariffKind.PEAK, 1080, 1320, prices[2]),
            )
        )

    return Tariff(
        name="Editable example tariff",
        weekday=periods((35.0, 45.0, 65.0)),
        weekend=periods((35.0, 40.0, 60.0)),
    )


def make_zone(spec: ZoneSpec) -> Zone:
    resistance, capacitance, base_gain, occupied_gain, solar_area = spec.thermal
    minimum, preferred, maximum = spec.comfort
    return Zone(
        id=spec.id,
        name=spec.name,
        comfort=ComfortBand(minimum_c=minimum, preferred_c=preferred, maximum_c=maximum),
        thermal=ThermalParameters(
            resistance_c_per_kw=resistance,
            capacitance_kwh_per_c=capacitance,
            background_gain_kw=base_gain,
            occupied_gain_kw=occupied_gain,
            effective_solar_area_m2=solar_area,
        ),
        occupancy=OccupancySchedule(
            weekday=tuple(
                TimeWindow(start_minute=start, end_minute=end) for start, end in spec.weekday
            ),
            weekend=tuple(
                TimeWindow(start_minute=start, end_minute=end) for start, end in spec.weekend
            ),
        ),
    )


def get_preset(site_type: SiteType | str) -> Site:
    kind = SiteType(site_type)
    specifications = ZONE_SPECS[kind]
    groups: list[ApplianceGroup] = []
    for spec in specifications:
        ac = ACParameters(
            cooling_capacity_kw=spec.cooling_kw,
            cop=spec.cop,
            inverter=True,
            minimum_modulation_fraction=0.25,
        )
        groups.extend(
            (
                make_appliance_group(
                    ApplianceKind.CEILING_FAN,
                    group_id=f"{spec.id}-fans",
                    zone_id=spec.id,
                    count=spec.fans,
                ),
                make_appliance_group(
                    ApplianceKind.LED_LIGHT,
                    group_id=f"{spec.id}-lights",
                    zone_id=spec.id,
                    count=spec.lights,
                ),
                make_appliance_group(
                    ApplianceKind.INVERTER_AC,
                    group_id=f"{spec.id}-ac",
                    zone_id=spec.id,
                    count=1,
                    ac=ac,
                ),
            )
        )
        if spec.computers:
            groups.append(
                make_appliance_group(
                    ApplianceKind.COMPUTER,
                    group_id=f"{spec.id}-computers",
                    zone_id=spec.id,
                    count=spec.computers,
                )
            )
    groups.extend(
        (
            make_appliance_group(
                ApplianceKind.REFRIGERATOR, group_id="refrigerator", zone_id=None, count=1
            ),
            make_appliance_group(
                ApplianceKind.WATER_PUMP,
                group_id="pump",
                zone_id=None,
                count=2 if kind == SiteType.COMMUNITY_HALL else 1,
            ),
        )
    )
    if kind in (SiteType.HOUSEHOLD, SiteType.APARTMENT):
        groups.append(
            make_appliance_group(
                ApplianceKind.WASHING_MACHINE,
                group_id="washer",
                zone_id=None,
                count=1,
            )
        )
    if kind == SiteType.SCHOOL:
        groups.extend(
            (
                make_appliance_group(
                    ApplianceKind.SERVER,
                    group_id="essential-network",
                    zone_id="office",
                    count=1,
                    critical=True,
                ),
                make_appliance_group(
                    ApplianceKind.LED_LIGHT,
                    group_id="essential-lighting",
                    zone_id=None,
                    count=2,
                    follows_occupancy=False,
                ),
            )
        )
    if kind == SiteType.CLINIC:
        groups.extend(
            (
                make_appliance_group(
                    ApplianceKind.MEDICAL_EQUIPMENT,
                    group_id="medical-circuit",
                    zone_id="treatment",
                    count=1,
                ),
                make_appliance_group(
                    ApplianceKind.WATER_HEATER, group_id="water-heater", zone_id=None, count=1
                ),
            )
        )
    if kind == SiteType.SMALL_OFFICE:
        groups.append(
            make_appliance_group(
                ApplianceKind.SERVER,
                group_id="server",
                zone_id="workspace",
                count=1,
            )
        )
    solar, battery, battery_power, inverter = ASSET_SPECS[kind]
    return Site(
        id=kind.value,
        name=PRESET_NAMES[kind],
        site_type=kind,
        location=Location(city="Karachi", latitude=24.86, longitude=67.01),
        zones=tuple(make_zone(spec) for spec in specifications),
        appliances=tuple(groups),
        solar=SolarArray(capacity_kw=solar),
        battery=Battery(
            capacity_kwh=battery, max_charge_kw=battery_power, max_discharge_kw=battery_power
        ),
        inverter_ac_limit_kw=inverter,
        tariff=example_tariff(),
    )


def list_presets() -> tuple[Site, ...]:
    return tuple(get_preset(kind) for kind in SiteType)
