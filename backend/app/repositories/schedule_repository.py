"""Repository for business-isolated Social Media Scheduling and Content Calendar records."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import ContentPackage, ScheduledPost, _utc_now
from app.schemas.schedule import ScheduledPostResponse


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class ScheduleRepository:
    """CRUD helper for ScheduledPost entries strictly isolated by business_id."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_response(
        row: ScheduledPost,
        package: Optional[ContentPackage] = None,
    ) -> ScheduledPostResponse:
        pkg = package or row.content_package
        scheduled_dt = row.scheduled_for
        if scheduled_dt.tzinfo is None:
            scheduled_dt = scheduled_dt.replace(tzinfo=timezone.utc)
        return ScheduledPostResponse(
            id=row.id,
            business_id=row.business_id,
            channel_id=row.channel_id,
            content_id=row.content_id,
            scheduled_for=scheduled_dt,
            timezone_label=row.timezone_label,
            status=row.status,  # type: ignore[arg-type]
            schedule_note=row.schedule_note,
            created_by=row.created_by,
            created_at=row.created_at,
            updated_at=row.updated_at,
            content_title=pkg.topic if pkg is not None else "",
            content_format=pkg.content_format if pkg is not None else "",
            language=pkg.language if pkg is not None else "",
            platform=pkg.platform if pkg is not None else "",
        )

    def upsert_active_schedule(
        self,
        *,
        business_id: str,
        channel_id: str,
        content_id: str,
        scheduled_for: datetime,
        timezone_label: str,
        schedule_note: Optional[str],
        created_by: str,
    ) -> ScheduledPostResponse:
        """Create a ScheduledPost or update an existing active 'scheduled' slot for content_id."""
        pkg = self._db.get(ContentPackage, content_id)
        normalized_dt = _to_utc(scheduled_for)

        existing = self._db.scalar(
            select(ScheduledPost).where(
                ScheduledPost.content_id == content_id,
                ScheduledPost.business_id == business_id,
                ScheduledPost.status == "scheduled",
            )
        )
        if existing is not None:
            existing.channel_id = channel_id
            existing.scheduled_for = normalized_dt
            existing.timezone_label = timezone_label
            existing.schedule_note = schedule_note
            existing.created_by = created_by
            existing.updated_at = _utc_now()
            self._db.commit()
            self._db.refresh(existing)
            return self._to_response(existing, pkg)

        row = ScheduledPost(
            business_id=business_id,
            channel_id=channel_id,
            content_id=content_id,
            scheduled_for=normalized_dt,
            timezone_label=timezone_label,
            status="scheduled",
            schedule_note=schedule_note,
            created_by=created_by,
        )
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        return self._to_response(row, pkg)

    def list_schedules(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        status: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> List[ScheduledPostResponse]:
        stmt = select(ScheduledPost).options(joinedload(ScheduledPost.content_package))
        if business_id:
            stmt = stmt.where(ScheduledPost.business_id == business_id)
        if channel_id:
            stmt = stmt.where(ScheduledPost.channel_id == channel_id)
        if status:
            stmt = stmt.where(ScheduledPost.status == status)
        if date_from is not None:
            stmt = stmt.where(ScheduledPost.scheduled_for >= _to_utc(date_from))
        if date_to is not None:
            stmt = stmt.where(ScheduledPost.scheduled_for <= _to_utc(date_to))
        stmt = stmt.order_by(ScheduledPost.scheduled_for.asc(), ScheduledPost.created_at.asc())
        rows = list(self._db.scalars(stmt).all())
        return [self._to_response(r) for r in rows]

    def get_schedule(self, schedule_id: str) -> Optional[ScheduledPost]:
        return self._db.scalar(
            select(ScheduledPost)
            .options(joinedload(ScheduledPost.content_package))
            .where(ScheduledPost.id == schedule_id)
        )

    def update_schedule(
        self,
        schedule_id: str,
        *,
        business_id: str,
        scheduled_for: Optional[datetime] = None,
        timezone_label: Optional[str] = None,
        schedule_note: Optional[str] = None,
        update_note: bool = False,
        status: Optional[str] = None,
    ) -> Optional[ScheduledPostResponse]:
        row = self.get_schedule(schedule_id)
        if row is None or row.business_id != business_id:
            return None
        if scheduled_for is not None:
            row.scheduled_for = _to_utc(scheduled_for)
        if timezone_label is not None:
            row.timezone_label = timezone_label
        if update_note:
            row.schedule_note = schedule_note
        if status is not None:
            row.status = status
        row.updated_at = _utc_now()
        self._db.commit()
        self._db.refresh(row)
        return self._to_response(row)

    def delete_schedule(self, schedule_id: str, *, business_id: str) -> bool:
        row = self._db.get(ScheduledPost, schedule_id)
        if row is None or row.business_id != business_id:
            return False
        self._db.delete(row)
        self._db.commit()
        return True
