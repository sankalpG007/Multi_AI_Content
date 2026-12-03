"""Repository for post performance tracking, analytics rollups, and strategy winning insights."""

from collections import defaultdict
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.entities import ContentPackage, PostPerformanceMetric, _utc_now
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    ChannelPerformanceSummary,
    PerformanceMetricResponse,
    WinningTopicInsight,
)
from app.schemas.channel import ChannelProfileSchema


def compute_engagement_rate(
    *,
    views: int,
    reach: int,
    likes: int,
    comments: int,
    saves: int,
    shares: int,
) -> float:
    total_engagements = max(0, likes) + max(0, comments) + max(0, saves) + max(0, shares)
    denominator = max(views, reach, 1)
    return round((total_engagements / denominator) * 100.0, 2)


def _row_engagements(row: PostPerformanceMetric) -> int:
    return int(row.likes + row.comments + row.saves + row.shares)


def _build_win_reason(row: PostPerformanceMetric) -> str:
    parts = [f"{row.engagement_rate:.2f}% engagement across {max(row.views, row.reach):,} views/reach"]
    if row.saves > 0:
        parts.append(f"{row.saves} saves")
    if row.shares > 0:
        parts.append(f"{row.shares} shares")
    if row.watch_time_minutes > 0:
        parts.append(f"{row.watch_time_minutes:.1f} min watch time")
    return ", ".join(parts)


class AnalyticsRepository:
    """CRUD and aggregation helper for PostPerformanceMetric strictly isolated by business_id."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_response(
        row: PostPerformanceMetric,
        package: Optional[ContentPackage] = None,
    ) -> PerformanceMetricResponse:
        pkg = package or row.content_package
        return PerformanceMetricResponse(
            id=row.id,
            business_id=row.business_id,
            channel_id=row.channel_id,
            content_id=row.content_id,
            platform=row.platform,
            views=row.views,
            reach=row.reach,
            likes=row.likes,
            comments=row.comments,
            saves=row.saves,
            shares=row.shares,
            watch_time_minutes=row.watch_time_minutes,
            avg_view_duration_seconds=row.avg_view_duration_seconds,
            engagement_rate=row.engagement_rate,
            performance_note=row.performance_note,
            content_title=pkg.topic if pkg is not None else "",
            topic=pkg.topic if pkg is not None else "",
            content_format=pkg.content_format if pkg is not None else "",
            language=pkg.language if pkg is not None else "",
            recorded_at=row.recorded_at,
            updated_at=row.updated_at,
        )

    def upsert_metric(
        self,
        *,
        content_id: str,
        business_id: str,
        channel_id: str,
        platform: str,
        views: int,
        reach: int,
        likes: int,
        comments: int,
        saves: int,
        shares: int,
        watch_time_minutes: float,
        avg_view_duration_seconds: float,
        performance_note: Optional[str],
    ) -> PerformanceMetricResponse:
        pkg = self._db.get(ContentPackage, content_id)
        engagement_rate = compute_engagement_rate(
            views=views,
            reach=reach,
            likes=likes,
            comments=comments,
            saves=saves,
            shares=shares,
        )
        existing = self._db.scalar(
            select(PostPerformanceMetric).where(
                PostPerformanceMetric.content_id == content_id,
                PostPerformanceMetric.business_id == business_id,
            )
        )
        if existing is not None:
            existing.channel_id = channel_id
            existing.platform = platform
            existing.views = views
            existing.reach = reach
            existing.likes = likes
            existing.comments = comments
            existing.saves = saves
            existing.shares = shares
            existing.watch_time_minutes = watch_time_minutes
            existing.avg_view_duration_seconds = avg_view_duration_seconds
            existing.engagement_rate = engagement_rate
            existing.performance_note = performance_note
            existing.updated_at = _utc_now()
            self._db.commit()
            self._db.refresh(existing)
            return self._to_response(existing, pkg)

        row = PostPerformanceMetric(
            business_id=business_id,
            channel_id=channel_id,
            content_id=content_id,
            platform=platform,
            views=views,
            reach=reach,
            likes=likes,
            comments=comments,
            saves=saves,
            shares=shares,
            watch_time_minutes=watch_time_minutes,
            avg_view_duration_seconds=avg_view_duration_seconds,
            engagement_rate=engagement_rate,
            performance_note=performance_note,
        )
        self._db.add(row)
        self._db.commit()
        self._db.refresh(row)
        return self._to_response(row, pkg)

    def list_metrics(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
    ) -> List[PerformanceMetricResponse]:
        stmt = select(PostPerformanceMetric).options(
            joinedload(PostPerformanceMetric.content_package)
        )
        if business_id:
            stmt = stmt.where(PostPerformanceMetric.business_id == business_id)
        if channel_id:
            stmt = stmt.where(PostPerformanceMetric.channel_id == channel_id)
        stmt = stmt.order_by(
            PostPerformanceMetric.engagement_rate.desc(),
            PostPerformanceMetric.views.desc(),
            PostPerformanceMetric.updated_at.desc(),
        )
        rows = list(self._db.scalars(stmt).all())
        return [self._to_response(r) for r in rows]

    def get_winning_insights(
        self,
        *,
        business_id: str,
        channel_id: Optional[str] = None,
        limit: int = 5,
    ) -> List[WinningTopicInsight]:
        """Return top-performing posts strictly for one business (optionally scoped to a channel)."""
        stmt = (
            select(PostPerformanceMetric)
            .options(joinedload(PostPerformanceMetric.content_package))
            .where(PostPerformanceMetric.business_id == business_id)
        )
        if channel_id:
            stmt = stmt.where(PostPerformanceMetric.channel_id == channel_id)
        stmt = stmt.order_by(
            PostPerformanceMetric.engagement_rate.desc(),
            PostPerformanceMetric.views.desc(),
            PostPerformanceMetric.updated_at.desc(),
        ).limit(max(1, limit))
        rows = list(self._db.scalars(stmt).all())
        insights: List[WinningTopicInsight] = []
        for row in rows:
            pkg = row.content_package
            insights.append(
                WinningTopicInsight(
                    content_id=row.content_id,
                    title=pkg.topic if pkg is not None else row.content_id,
                    topic=pkg.topic if pkg is not None else "",
                    content_format=pkg.content_format if pkg is not None else "",
                    channel_id=row.channel_id,
                    platform=row.platform,
                    views=row.views,
                    reach=row.reach,
                    engagement_rate=row.engagement_rate,
                    win_reason=_build_win_reason(row),
                )
            )
        return insights

    def build_overview(
        self,
        *,
        business_id: Optional[str],
        configured_channels: List[ChannelProfileSchema],
    ) -> AnalyticsOverviewResponse:
        stmt = select(PostPerformanceMetric).options(
            joinedload(PostPerformanceMetric.content_package)
        )
        if business_id:
            stmt = stmt.where(PostPerformanceMetric.business_id == business_id)
        stmt = stmt.order_by(
            PostPerformanceMetric.engagement_rate.desc(),
            PostPerformanceMetric.views.desc(),
        )
        rows = list(self._db.scalars(stmt).all())

        total_posts = len(rows)
        total_views = sum(r.views for r in rows)
        total_reach = sum(r.reach for r in rows)
        total_engagements = sum(_row_engagements(r) for r in rows)
        avg_engagement_rate = (
            round(sum(r.engagement_rate for r in rows) / total_posts, 2)
            if total_posts > 0
            else 0.0
        )

        # Group by channel across configured channels
        by_channel: Dict[str, List[PostPerformanceMetric]] = defaultdict(list)
        for r in rows:
            by_channel[r.channel_id].append(r)

        channel_breakdown: List[ChannelPerformanceSummary] = []
        for ch in configured_channels:
            if business_id and ch.business_id != business_id:
                continue
            ch_rows = by_channel.get(ch.channel_id, [])
            ch_count = len(ch_rows)
            channel_breakdown.append(
                ChannelPerformanceSummary(
                    channel_id=ch.channel_id,
                    platform=ch.platform,
                    posts_tracked=ch_count,
                    total_views=sum(r.views for r in ch_rows),
                    total_reach=sum(r.reach for r in ch_rows),
                    total_engagements=sum(_row_engagements(r) for r in ch_rows),
                    avg_engagement_rate=(
                        round(sum(r.engagement_rate for r in ch_rows) / ch_count, 2)
                        if ch_count > 0
                        else 0.0
                    ),
                )
            )

        # Top performing posts (up to 5)
        top_posts = [
            WinningTopicInsight(
                content_id=r.content_id,
                title=r.content_package.topic if r.content_package is not None else r.content_id,
                topic=r.content_package.topic if r.content_package is not None else "",
                content_format=r.content_package.content_format if r.content_package is not None else "",
                channel_id=r.channel_id,
                platform=r.platform,
                views=r.views,
                reach=r.reach,
                engagement_rate=r.engagement_rate,
                win_reason=_build_win_reason(r),
            )
            for r in rows[:5]
        ]

        # Format aggregation
        by_format: Dict[str, List[PostPerformanceMetric]] = defaultdict(list)
        for r in rows:
            fmt = r.content_package.content_format if r.content_package is not None else "Unknown"
            by_format[fmt].append(r)

        winning_formats: List[Dict[str, Any]] = []
        for fmt, fmt_rows in by_format.items():
            cnt = len(fmt_rows)
            winning_formats.append(
                {
                    "content_format": fmt,
                    "posts_tracked": cnt,
                    "total_views": sum(x.views for x in fmt_rows),
                    "total_engagements": sum(_row_engagements(x) for x in fmt_rows),
                    "avg_engagement_rate": round(
                        sum(x.engagement_rate for x in fmt_rows) / cnt,
                        2,
                    ),
                }
            )
        winning_formats.sort(
            key=lambda item: (item["avg_engagement_rate"], item["total_views"]),
            reverse=True,
        )

        scope_label = business_id or "all"
        if total_posts == 0:
            summary = (
                f"No performance metrics logged yet for '{scope_label}'. "
                "Record post views, reach, likes, saves, or watch time after airing so Strategy Agent can prioritize winning topics."
            )
        else:
            top_post = top_posts[0]
            top_fmt = winning_formats[0]["content_format"] if winning_formats else top_post.content_format
            summary = (
                f"Tracked {total_posts} post(s) with {total_views:,} views, {total_reach:,} reach, "
                f"and {avg_engagement_rate:.2f}% average engagement. "
                f"Top format: {top_fmt}. Top topic: '{top_post.topic}' ({top_post.engagement_rate:.2f}% engagement)."
            )

        return AnalyticsOverviewResponse(
            business_id=scope_label,
            total_posts_tracked=total_posts,
            total_views=total_views,
            total_reach=total_reach,
            total_engagements=total_engagements,
            avg_engagement_rate=avg_engagement_rate,
            channel_breakdown=channel_breakdown,
            top_performing_posts=top_posts,
            winning_formats=winning_formats,
            strategy_feedback_summary=summary,
        )

    def delete_metric(self, metric_id: str, *, business_id: str) -> bool:
        row = self._db.get(PostPerformanceMetric, metric_id)
        if row is None or row.business_id != business_id:
            return False
        self._db.delete(row)
        self._db.commit()
        return True
