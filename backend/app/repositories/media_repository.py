"""Repository for business-isolated generated visuals and uploaded brand media assets."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import MediaAsset
from app.schemas.media import MediaAssetResponse


class MediaRepository:
    """CRUD helper enforcing strict business_id isolation on media_assets."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_response(row: MediaAsset) -> MediaAssetResponse:
        return MediaAssetResponse(
            id=row.id,
            business_id=row.business_id,
            content_id=row.content_id,
            asset_kind=row.asset_kind,
            title=row.title,
            prompt_used=row.prompt_used,
            aspect_ratio=row.aspect_ratio,
            file_name=row.file_name,
            relative_path=row.relative_path,
            file_url=f"/media/{row.id}/file",
            mime_type=row.mime_type,
            width=row.width,
            height=row.height,
            created_at=row.created_at,
        )

    def create_asset(
        self,
        *,
        asset_id: Optional[str] = None,
        business_id: str,
        content_id: Optional[str] = None,
        asset_kind: str,
        title: str,
        prompt_used: Optional[str] = None,
        aspect_ratio: Optional[str] = None,
        file_name: str,
        relative_path: str,
        mime_type: str,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> MediaAssetResponse:
        kwargs = dict(
            business_id=business_id,
            content_id=content_id,
            asset_kind=asset_kind,
            title=title.strip()[:200],
            prompt_used=prompt_used,
            aspect_ratio=aspect_ratio,
            file_name=file_name,
            relative_path=relative_path,
            mime_type=mime_type,
            width=width,
            height=height,
        )
        if asset_id:
            kwargs["id"] = asset_id
        row = MediaAsset(**kwargs)
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        return self._to_response(row)

    def get_asset(
        self,
        asset_id: str,
        *,
        business_id: Optional[str] = None,
    ) -> Optional[MediaAssetResponse]:
        row = self._db.get(MediaAsset, asset_id)
        if row is None:
            return None
        if business_id is not None and row.business_id != business_id:
            return None
        return self._to_response(row)

    def list_business_assets(
        self,
        business_id: str,
        *,
        asset_kind: Optional[str] = None,
    ) -> List[MediaAssetResponse]:
        stmt = select(MediaAsset).where(MediaAsset.business_id == business_id)
        if asset_kind:
            stmt = stmt.where(MediaAsset.asset_kind == asset_kind)
        stmt = stmt.order_by(MediaAsset.created_at.desc())
        rows = list(self._db.scalars(stmt).all())
        return [self._to_response(r) for r in rows]

    def list_content_assets(
        self,
        content_id: str,
        *,
        business_id: Optional[str] = None,
    ) -> List[MediaAssetResponse]:
        stmt = select(MediaAsset).where(MediaAsset.content_id == content_id)
        if business_id is not None:
            stmt = stmt.where(MediaAsset.business_id == business_id)
        stmt = stmt.order_by(MediaAsset.created_at.desc())
        rows = list(self._db.scalars(stmt).all())
        return [self._to_response(r) for r in rows]

    def delete_asset(
        self,
        asset_id: str,
        *,
        business_id: str,
    ) -> Optional[MediaAssetResponse]:
        row = self._db.get(MediaAsset, asset_id)
        if row is None or row.business_id != business_id:
            return None
        snapshot = self._to_response(row)
        self._db.delete(row)
        self._db.commit()
        return snapshot
