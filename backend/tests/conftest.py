"""Isolated API test clients."""

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, NoReturn

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.engine.rules_report import RuleComparison, run_rule_comparisons
from app.main import create_app

if TYPE_CHECKING:
    from app.engine.optimizer_report import OptimizerComparison


@pytest.fixture(autouse=True)
def block_real_http(monkeypatch: pytest.MonkeyPatch) -> None:
    """MockTransport and in-process TestClient work; default HTTP transport cannot open sockets."""

    def deny_request(_transport: object, _request: httpx2.Request) -> NoReturn:
        pytest.fail("Real HTTP is forbidden in tests; use an injected MockTransport.")

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", deny_request)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    with TestClient(
        create_app(database_url=f"sqlite:///{(tmp_path / 'api.db').as_posix()}")
    ) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def rule_comparisons() -> tuple[RuleComparison, ...]:
    return run_rule_comparisons()


@pytest.fixture(scope="session")
def optimizer_comparisons(
    rule_comparisons: tuple[RuleComparison, ...],
) -> tuple["OptimizerComparison", ...]:
    from app.engine.optimizer_report import optimize_comparisons

    return optimize_comparisons(rule_comparisons)
