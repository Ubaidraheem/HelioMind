"""Server-computed input/result/provenance snapshots survive app and preset changes."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlmodel import Session, col, select

from app.api.errors import APIError
from app.api.schemas import (
    SavedScenario,
    SavedScenarioSummary,
    SaveScenarioRequest,
    StrategySummary,
)
from app.persistence.models import ScenarioRecord
from app.services.simulation import SimulationService


def snapshot(record: ScenarioRecord) -> SavedScenario:
    return SavedScenario.model_validate(
        {
            "id": record.id,
            "name": record.name,
            "created_at": record.created_at,
            "input_hash": record.input_hash,
            "inputs": record.inputs_payload,
            "results": record.results_payload,
            "metadata": record.metadata_payload,
        }
    )


def save_scenario(
    session: Session, request: SaveScenarioRequest, service: SimulationService
) -> SavedScenario:
    comparison = service.compare(request.request)
    record = ScenarioRecord(
        id=str(uuid4()),
        name=request.name,
        created_at=datetime.now(UTC).isoformat(),
        input_hash=comparison.input_hash,
        request_payload=request.request.model_dump(mode="json"),
        inputs_payload=comparison.inputs.model_dump(mode="json"),
        results_payload={
            key: value.model_dump(mode="json") for key, value in comparison.results.items()
        },
        metadata_payload=comparison.metadata.with_updates(strategy="saved_scenario").model_dump(
            mode="json"
        ),
    )
    session.add(record)
    session.commit()
    return snapshot(record)


def get_scenario(session: Session, scenario_id: UUID) -> SavedScenario:
    record = session.get(ScenarioRecord, str(scenario_id))
    if record is None:
        raise APIError(404, "scenario_not_found", "Saved scenario was not found.")
    return snapshot(record)


def list_scenarios(session: Session, offset: int, limit: int) -> tuple[SavedScenarioSummary, ...]:
    records = session.exec(
        select(ScenarioRecord)
        .order_by(col(ScenarioRecord.created_at).desc(), col(ScenarioRecord.id))
        .offset(offset)
        .limit(limit)
    ).all()
    result = []
    for record in records:
        item = snapshot(record)
        result.append(
            SavedScenarioSummary(
                id=item.id,
                name=item.name,
                created_at=item.created_at,
                metadata=item.metadata,
                results={
                    k: StrategySummary.model_validate(
                        v.model_dump(include=set(StrategySummary.model_fields))
                    )
                    for k, v in item.results.items()
                },
            )
        )
    return tuple(result)
