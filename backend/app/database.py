"""SQLAlchemy database engine, session factory, and initialization helpers."""

from typing import Generator, Optional

from sqlalchemy import create_engine, event, func, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.businesses import list_business_profiles
from app.channels import list_channel_profiles
from app.config import get_settings, normalize_database_url


class Base(DeclarativeBase):
    """Base declarative class for SQLAlchemy ORM models."""


def _configure_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()


def create_db_engine(database_url: str) -> Engine:
    """Create a configured SQLAlchemy engine for SQLite or PostgreSQL (psycopg)."""
    normalized_url = normalize_database_url(database_url)
    is_sqlite = normalized_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {"connect_timeout": 5}
    engine = create_engine(
        normalized_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )
    if is_sqlite:
        event.listen(engine, "connect", _configure_sqlite_pragmas)
    return engine


settings = get_settings()
engine = create_db_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _preserve_or_default(current: Optional[str], default_value: str) -> str:
    """Keep existing non-empty database settings across restarts; populate only if empty/null."""
    if current is not None and current.strip():
        return current
    return default_value


_STARTER_TEMPLATES = (
    {
        "business_id": "real_estate",
        "channel_id": "real_estate_instagram",
        "content_format": "Reels",
        "language": "English",
        "name": "RERA Verification Walkthrough",
        "topic_prompt": "5 essential state RERA portal checks every Indian homebuyer should complete before booking a flat",
        "objective": "Homebuyer awareness and genuine property consultation enquiries",
        "target_audience": "First-time residential buyers in India",
        "tone_style": "Clear, calm, educational expert",
        "creation_mode": "Standalone",
    },
    {
        "business_id": "real_estate",
        "channel_id": "real_estate_youtube",
        "content_format": "Long-form videos",
        "language": "Hindi",
        "name": "Homebuyer Document Checklist (Hindi)",
        "topic_prompt": "भारत में घर या फ्लैट खरीदने से पहले टाइटल डीड, रेरा (RERA) और ओसी (OC) जांच की पूरी गाइड",
        "objective": "Pan-India homebuyer due diligence education in conversational Hindi",
        "target_audience": "पहली बार घर खरीदने वाले भारतीय परिवार",
        "tone_style": "स्पष्ट, भरोसेमंद और सरल मार्गदर्शक",
        "creation_mode": "Research-Backed",
    },
    {
        "business_id": "numerology",
        "channel_id": "numerology_instagram",
        "content_format": "Carousel posts",
        "language": "English",
        "name": "Traditional Birth Number Series",
        "topic_prompt": "Understanding traditional Birth Number (Mulank) meanings in symbolic numerology",
        "objective": "Educate viewers on traditional numerology perspectives without outcome guarantees",
        "target_audience": "Seekers curious about traditional Indian numerology",
        "tone_style": "Warm, respectful, reflective educator",
        "creation_mode": "Standalone",
    },
    {
        "business_id": "numerology",
        "channel_id": "numerology_youtube",
        "content_format": "YouTube Shorts",
        "language": "Hindi",
        "name": "अंकशास्त्र मूल परिचय (Hindi)",
        "topic_prompt": "पारंपरिक अंकशास्त्र में मूलांक और भाग्यांक के प्रतीकात्मक अर्थ का सरल परिचय",
        "objective": "पारंपरिक अंकशास्त्र के प्रति जागरूकता और कार्यशाला परिचय",
        "target_audience": "अंकशास्त्र सीखने के इच्छुक दर्शक",
        "tone_style": "सौम्य, पारंपरिक और सहज",
        "creation_mode": "Standalone",
    },
)


def seed_default_templates(db: Session) -> None:
    """Seed four safe starter templates only when the content_templates table is empty."""
    from app.models.entities import ContentTemplate

    existing_count = int(db.scalar(select(func.count(ContentTemplate.id))) or 0)
    if existing_count > 0:
        return
    for spec in _STARTER_TEMPLATES:
        db.add(ContentTemplate(**spec))
    db.commit()


def sync_reference_profiles(db: Session) -> None:
    """Idempotently sync canonical BusinessProfile and ChannelProfile rows without overwriting edits."""
    from app.models.entities import BusinessProfile, ChannelProfile

    for biz in list_business_profiles():
        existing = db.get(BusinessProfile, biz.business_id)
        social_accounts = {k: str(v) for k, v in biz.social_accounts.items()}
        if existing is None:
            db.add(
                BusinessProfile(
                    id=biz.business_id,
                    company_name=biz.company_name,
                    business_types=biz.business_types,
                    social_accounts=social_accounts,
                    target_market=biz.target_market,
                    supported_languages=biz.supported_languages,
                    business_goals=biz.business_goals,
                    content_categories=biz.content_categories,
                    accuracy_guardrails=biz.accuracy_guardrails,
                    verified_knowledge_status=biz.verified_knowledge_status,
                )
            )
        else:
            existing.company_name = biz.company_name
            existing.business_types = biz.business_types
            existing.social_accounts = social_accounts
            existing.target_market = biz.target_market
            existing.supported_languages = biz.supported_languages
            existing.business_goals = biz.business_goals
            existing.content_categories = biz.content_categories
            existing.accuracy_guardrails = biz.accuracy_guardrails
            existing.verified_knowledge_status = _preserve_or_default(
                existing.verified_knowledge_status,
                biz.verified_knowledge_status,
            )

    db.flush()

    for ch in list_channel_profiles():
        existing_ch = db.get(ChannelProfile, ch.channel_id)
        if existing_ch is None:
            db.add(
                ChannelProfile(
                    id=ch.channel_id,
                    business_id=ch.business_id,
                    business_name=ch.business_name,
                    platform=ch.platform,
                    account_url=str(ch.account_url),
                    supported_languages=ch.supported_languages,
                    target_market=ch.target_market,
                    business_goals=ch.business_goals,
                    content_formats=ch.content_formats,
                    target_audience=ch.target_audience,
                    brand_tone=ch.brand_tone,
                    posting_frequency=ch.posting_frequency,
                    visual_guidelines=ch.visual_guidelines,
                    hashtag_and_keyword_guidelines=ch.hashtag_and_keyword_guidelines,
                    is_active=ch.is_active,
                )
            )
        else:
            existing_ch.business_id = ch.business_id
            existing_ch.business_name = ch.business_name
            existing_ch.platform = ch.platform
            existing_ch.account_url = str(ch.account_url)
            existing_ch.supported_languages = ch.supported_languages
            existing_ch.target_market = ch.target_market
            existing_ch.business_goals = ch.business_goals
            existing_ch.content_formats = ch.content_formats
            existing_ch.target_audience = _preserve_or_default(
                existing_ch.target_audience,
                ch.target_audience,
            )
            existing_ch.brand_tone = _preserve_or_default(
                existing_ch.brand_tone,
                ch.brand_tone,
            )
            existing_ch.posting_frequency = _preserve_or_default(
                existing_ch.posting_frequency,
                ch.posting_frequency,
            )
            existing_ch.visual_guidelines = _preserve_or_default(
                existing_ch.visual_guidelines,
                ch.visual_guidelines,
            )
            existing_ch.hashtag_and_keyword_guidelines = _preserve_or_default(
                existing_ch.hashtag_and_keyword_guidelines,
                ch.hashtag_and_keyword_guidelines,
            )
            existing_ch.is_active = ch.is_active

    db.commit()
    seed_default_templates(db)


_CONTENT_PACKAGE_COLUMN_MIGRATIONS = {
    "research_ids": "JSON NOT NULL DEFAULT '[]'",
    "strategy_id": "VARCHAR(36)",
    "thumbnail_concept": "TEXT",
    "source_references": "JSON NOT NULL DEFAULT '[]'",
    "claims_requiring_verification": "JSON NOT NULL DEFAULT '[]'",
    "qc_status": "VARCHAR(16) NOT NULL DEFAULT 'NOT_RUN'",
    "qc_results": "JSON",
    "approval_status": "VARCHAR(32) NOT NULL DEFAULT 'draft'",
    "reviewer_notes": "TEXT",
    "reviewed_by": "VARCHAR(120)",
    "reviewed_at": "DATETIME",
    "version": "INTEGER NOT NULL DEFAULT 1",
    "updated_at": "DATETIME",
}


def ensure_schema_migrations(target_engine: Engine) -> None:
    """Apply additive, non-destructive column migrations for existing SQLite databases."""
    if target_engine.dialect.name != "sqlite":
        return
    inspector = inspect(target_engine)
    if "content_packages" not in inspector.get_table_names():
        return
    existing_cols = {col["name"] for col in inspector.get_columns("content_packages")}
    missing_cols = [
        (col_name, col_def)
        for col_name, col_def in _CONTENT_PACKAGE_COLUMN_MIGRATIONS.items()
        if col_name not in existing_cols
    ]
    if not missing_cols:
        return
    with target_engine.begin() as conn:
        for col_name, col_def in missing_cols:
            conn.execute(text(f"ALTER TABLE content_packages ADD COLUMN {col_name} {col_def}"))


def init_db(target_engine: Engine = engine, session_factory: sessionmaker = SessionLocal) -> None:
    """Create all database tables, run additive migrations, and seed reference records."""
    import app.models.entities  # noqa: F401 - ensures models are registered on Base

    Base.metadata.create_all(bind=target_engine)
    ensure_schema_migrations(target_engine)
    get_settings().ensure_media_directories()
    with session_factory() as db:
        sync_reference_profiles(db)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
