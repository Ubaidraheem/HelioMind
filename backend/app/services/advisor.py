"""Representative-day gross bill scaling and discounted equipment payback."""

from collections import OrderedDict
from collections.abc import Iterator
from datetime import UTC, date, datetime
from hashlib import sha256
from math import fsum
from threading import Lock
from time import monotonic, perf_counter

from pydantic import ValidationError

from app.api.errors import invalid
from app.api.explore_schemas import (
    M12_ASSUMPTIONS_VERSION,
    AdvisorDay,
    AdvisorOption,
    AdvisorRequest,
    AdvisorResponse,
    Economics,
    Overrides,
    PaybackStatus,
)
from app.api.schemas import ResponseMetadata
from app.domain.weather import SyntheticWeatherSettings, WeatherRequest
from app.engine.environment.weather import generate_synthetic_weather
from app.services.simulation import SimulationService, input_hash, metadata
from app.services.whatif import ASSET_ASSUMPTION, override_site


def discounted_payback(investment: float, annual: float, economics: Economics) -> float | None:
    if annual <= 0:
        return None
    balance = investment
    for year in range(1, economics.analysis_years + 1):
        cash = (
            annual
            * (1 - economics.annual_degradation) ** (year - 1)
            / (1 + economics.discount_rate) ** year
        )
        if cash > 0 and balance <= cash:
            return year - 1 + balance / cash
        balance -= cash
    return None


_CACHE: OrderedDict[str, tuple[float, AdvisorResponse]] = OrderedDict()
_LOCK = Lock()


def advisor(payload: AdvisorRequest, service: SimulationService) -> AdvisorResponse:
    for result in advisor_updates(payload, service):
        if len(result.options) == result.total_options:
            return result
    raise RuntimeError("Advisor did not finish")


def advisor_updates(
    payload: AdvisorRequest, service: SimulationService
) -> Iterator[AdvisorResponse]:
    start = perf_counter()
    request = payload.request
    # Seasonal weather is generated explicitly below. Resolve only offline here.
    base = service.resolve(request.with_updates(offline=True))
    original = base.scenario
    site = original.site
    if payload.economics is None and site.tariff.currency != "PKR":
        raise invalid("economics", "Enter equipment prices in the site's billing currency.")
    economics = payload.economics or Economics()
    cache_key = sha256(
        (
            input_hash(base)
            + economics.model_dump_json()
            + repr(payload.options)
            + M12_ASSUMPTIONS_VERSION
        ).encode()
    ).hexdigest()
    with _LOCK:
        cached = _CACHE.get(cache_key)
        if cached and monotonic() - cached[0] < 300:
            _CACHE.move_to_end(cache_key)
        else:
            cached = None
    if cached:
        yield cached[1].with_updates(cache_hit=True, elapsed_seconds=perf_counter() - start)
        return
    modifications = []
    for upgrade in payload.options:
        try:
            modifications.append(
                override_site(
                    site,
                    Overrides(
                        solar_kw=site.solar.capacity_kw + upgrade.solar_kw,
                        battery_kwh=site.battery.capacity_kwh + upgrade.battery_kwh,
                    ),
                )
            )
        except ValidationError as error:
            raise invalid("options", "An upgrade exceeds the supported asset size.") from error
    date_stamps = tuple(date(original.start_date.year, month, 15) for month in (1, 4, 7, 10))
    now = datetime.now(UTC)
    samples = []
    for day, weight, mean in zip(
        date_stamps, economics.season_day_weights, economics.season_mean_c, strict=True
    ):
        weather = generate_synthetic_weather(
            WeatherRequest(location=site.location, start_date=day, seed=original.random_seed),
            retrieved_at=now,
            settings=SyntheticWeatherSettings(mean_temperature_c=mean),
        )
        sample = base.with_updates(
            scenario=original.with_updates(start_date=day, grid_outages=()), weather=weather
        )
        results, _ = service.selected_plans(sample, "rules")
        samples.append((sample, weight, mean, results["rules"]))
    options = []
    for upgrade, modified in zip(payload.options, modifications, strict=True):
        capex = upgrade.solar_kw * economics.solar_price_per_kw
        capex += upgrade.battery_kwh * economics.battery_price_per_kwh
        days = []
        feasible = True
        for sample, weight, mean, before in samples:
            changed = sample.with_updates(scenario=sample.scenario.with_updates(site=modified))
            results, _ = service.selected_plans(changed, "rules")
            after = results["rules"]
            feasible = feasible and before.valid_for_comparison and after.valid_for_comparison
            days.append(
                AdvisorDay(
                    metadata=after.metadata,
                    represented_days=weight,
                    mean_temperature_c=mean,
                    original_gross_bill=before.gross_bill,
                    upgraded_gross_bill=after.gross_bill,
                    original_comfort_percentage=before.comfort_percentage,
                    upgraded_comfort_percentage=after.comfort_percentage,
                )
            )
        annual = (
            fsum(
                day.represented_days * (day.original_gross_bill - day.upgraded_gross_bill)
                for day in days
            )
            if feasible
            else None
        )
        payback = discounted_payback(capex, annual, economics) if annual is not None else None
        status: PaybackStatus
        if annual is None:
            status = "infeasible"
        elif annual < 0:
            status = "none_negative_savings"
        elif annual == 0:
            status = "none_zero_savings"
        elif payback is None:
            status = "none_within_horizon"
        else:
            status = "payback"
        options.append(
            AdvisorOption(
                upgrade=upgrade,
                investment=capex,
                annual_savings=annual,
                simple_payback_years=capex / annual if annual is not None and annual > 0 else None,
                discounted_payback_years=payback,
                payback_status=status,
                days=tuple(days),
            )
        )
        options.sort(
            key=lambda option: (
                option.discounted_payback_years is None,
                option.discounted_payback_years or 0,
            )
        )
        response = advisor_response(
            metadata(samples[0][0], "advisor", cache_key).with_updates(
                assumptions_version=M12_ASSUMPTIONS_VERSION,
                date=original.start_date,
                actual_strategy="rules",
            ),
            site.tariff.currency,
            economics,
            tuple(options),
            len(payload.options),
            perf_counter() - start,
        )
        if len(options) == len(payload.options):
            with _LOCK:
                _CACHE[cache_key] = (monotonic(), response)
                _CACHE.move_to_end(cache_key)
                while len(_CACHE) > 16:
                    _CACHE.popitem(last=False)
        yield response


def advisor_response(
    provenance: ResponseMetadata,
    currency: str,
    economics: Economics,
    options: tuple[AdvisorOption, ...],
    total: int,
    elapsed: float,
) -> AdvisorResponse:
    return AdvisorResponse(
        metadata=provenance,
        assumptions=(
            "Simulated estimates under perfect-foresight weather likely overstate real-world "
            "savings. The four synthetic days are sensitivity cases, not observed climate data.",
            "January, April, July and October 15 represent four editable seasonal buckets. "
            "Each day uses the site's weekday or weekend tariff by calendar date and starts "
            "with the same SOC and room defaults. Outages are excluded from bill projections.",
            "Annual savings sum represented days times current Rules gross bill minus upgraded "
            "Rules gross bill. Comfort is a soft objective; different assets can change it. "
            "Inventory credit is excluded.",
            "Capital cost is added solar kW and battery kWh times entered installed unit prices. "
            "There is no separate maintenance, financing, replacement, incentive or salvage.",
            "Discounted payback interpolates through the first year's discounted cash flow "
            "that repays capital. Annual gross savings decay at the entered degradation rate.",
            ASSET_ASSUMPTION,
        ),
        currency=currency,
        economics=economics,
        options=options,
        elapsed_seconds=elapsed,
        total_options=total,
    )
