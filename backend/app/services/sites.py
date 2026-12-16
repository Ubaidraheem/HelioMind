"""CRUD preserves validated site JSON rather than recomputing defaults on load."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.api.errors import APIError, invalid
from app.domain.models import Site
from app.persistence.models import SiteRecord


def list_sites(session: Session, offset: int, limit: int) -> tuple[Site, ...]:
    records = session.exec(
        select(SiteRecord).order_by(col(SiteRecord.id)).offset(offset).limit(limit)
    ).all()
    return tuple(Site.model_validate(r.payload) for r in records)


def get_site(session: Session, site_id: str) -> Site:
    record = session.get(SiteRecord, site_id)
    if record is None:
        raise APIError(404, "site_not_found", "Site was not found.")
    return Site.model_validate(record.payload)


def create_site(session: Session, site: Site) -> Site:
    now = datetime.now(UTC).isoformat()
    session.add(
        SiteRecord(id=site.id, payload=site.model_dump(mode="json"), created_at=now, updated_at=now)
    )
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise APIError(409, "site_exists", "A site with this id already exists.") from error
    return site


def update_site(session: Session, site_id: str, site: Site) -> Site:
    if site.id != site_id:
        raise invalid("id", "body id must match the site id in the path")
    record = session.get(SiteRecord, site_id)
    if record is None:
        raise APIError(404, "site_not_found", "Site was not found.")
    record.payload = site.model_dump(mode="json")
    record.updated_at = datetime.now(UTC).isoformat()
    session.add(record)
    session.commit()
    return site


def delete_site(session: Session, site_id: str) -> None:
    record = session.get(SiteRecord, site_id)
    if record is None:
        raise APIError(404, "site_not_found", "Site was not found.")
    session.delete(record)
    session.commit()
