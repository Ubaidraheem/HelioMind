"""Five site-independent policy presets; values are visible editable demo estimates."""

from app.domain.models import Mode
from app.domain.rules import ObjectiveWeights, RuleParameters


def get_mode(mode: Mode | str) -> RuleParameters:
    selected = Mode(mode)
    # prehours, predelta, relax, preferred offset, peakSOC, nightSOC, weak ratio, reserve, fan
    values = {
        Mode.COST_SAVER: (2.0, 1.0, 1.9, 0.0, 0.9, 0.55, 0.6, 0.0, 0.5),
        Mode.BALANCED: (3.0, 1.5, 1.0, 0.0, 0.9, 0.65, 0.8, 0.0, 0.75),
        Mode.COMFORT_FIRST: (4.0, 2.0, 0.0, -0.5, 1.0, 0.8, 1.0, 0.0, 1.0),
        Mode.ECO: (4.0, 2.0, 1.5, 0.0, 1.0, 0.5, 0.5, 0.0, 0.5),
        Mode.OUTAGE_READY: (2.0, 1.0, 0.5, 0.0, 1.0, 0.9, 1.2, 0.6, 1.0),
    }[selected]
    weights = {
        Mode.COST_SAVER: (100.0, 20.0, 1.0),
        Mode.BALANCED: (500.0, 50.0, 1.0),
        Mode.COMFORT_FIRST: (5000.0, 10.0, 0.5),
        Mode.ECO: (500.0, 100.0, 1.0),
        Mode.OUTAGE_READY: (1000.0, 50.0, 1.0),
    }[selected]
    return RuleParameters(
        mode=selected,
        precool_hours=values[0],
        precool_delta_c=values[1],
        peak_relaxation_c=values[2],
        preferred_offset_c=values[3],
        peak_soc_target=values[4],
        night_soc_target=values[5],
        weak_solar_ratio=values[6],
        grid_reserve_fraction=values[7],
        fan_peak_duty=values[8],
        allow_grid_arbitrage=selected != Mode.ECO,
        weights=ObjectiveWeights(
            discomfort_per_degree_hour=weights[0],
            peak_per_kw=weights[1],
            battery_wear_multiplier=weights[2],
        ),
    )
