"""
SQLAlchemy ORM models for synthetic agricultural and financial datasets.
NO real farmer PII is ever stored.
"""
from datetime import datetime
import uuid
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from db.database import Base


class Farmer(Base):
    __tablename__ = "farmers"

    farmer_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    village = Column(String(100), nullable=True)
    district = Column(String(100), nullable=False)
    state = Column(String(50), nullable=False)
    lat = Column(Numeric(9, 6), nullable=False)
    lon = Column(Numeric(9, 6), nullable=False)
    land_area_ha = Column(Numeric(6, 2), nullable=False)
    primary_crop = Column(String(50), nullable=False)
    secondary_crop = Column(String(50), nullable=True)
    soil_type = Column(String(50), nullable=True)
    irrigation_type = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    kcc_accounts = relationship("KCCAccount", back_populates="farmer", cascade="all, delete-orphan")


class KCCAccount(Base):
    __tablename__ = "kcc_accounts"

    kcc_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id = Column(UUID(as_uuid=True), ForeignKey("farmers.farmer_id", ondelete="CASCADE"), nullable=False)
    account_number = Column(String(50), unique=True, nullable=False)
    bank_name = Column(String(100), nullable=True)
    sanctioned_limit = Column(Numeric(12, 2), nullable=False)
    outstanding = Column(Numeric(12, 2), nullable=False, default=0.0)
    interest_rate_pct = Column(Numeric(5, 2), nullable=False, default=7.0)
    renewal_due_date = Column(Date, nullable=False)
    overdue_days = Column(Integer, default=0)
    collateral_type = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    farmer = relationship("Farmer", back_populates="kcc_accounts")
    repayments = relationship("Repayment", back_populates="kcc_account", cascade="all, delete-orphan")


class Repayment(Base):
    __tablename__ = "repayments"

    repayment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    kcc_id = Column(UUID(as_uuid=True), ForeignKey("kcc_accounts.kcc_id", ondelete="CASCADE"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    payment_date = Column(Date, nullable=False)
    on_time = Column(Boolean, nullable=False, default=True)

    kcc_account = relationship("KCCAccount", back_populates="repayments")


class MandiPrice(Base):
    __tablename__ = "mandi_prices"

    price_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    state = Column(String(50), nullable=False)
    district = Column(String(100), nullable=True)
    market = Column(String(100), nullable=False)
    commodity = Column(String(50), nullable=False)
    min_price = Column(Numeric(10, 2), nullable=True)
    max_price = Column(Numeric(10, 2), nullable=True)
    modal_price = Column(Numeric(10, 2), nullable=True)
    arrival_date = Column(Date, nullable=True)
    data_source = Column(String(20), default="LIVE")  # LIVE, CACHED, SAMPLE
    fetched_at = Column(DateTime(timezone=True), default=datetime.utcnow)


class PMFBYScheme(Base):
    __tablename__ = "pmfby_schemes"

    scheme_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    state = Column(String(50), nullable=False)
    crop = Column(String(50), nullable=False)
    season = Column(String(20), nullable=False)    # Kharif, Rabi, Annual Commercial
    premium_pct = Column(Numeric(5, 2), nullable=False)
    sum_insured_per_ha = Column(Numeric(10, 2), nullable=False)
    notification_year = Column(String(20), nullable=False, default="2024-25")
    data_source = Column(String(30), default="PUBLIC_SCHEME_DATA")

    __table_args__ = (
        UniqueConstraint("state", "crop", "season", "notification_year", name="uq_pmfby_state_crop_season_year"),
    )


class AuditRun(Base):
    __tablename__ = "audit_runs"

    run_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id = Column(UUID(as_uuid=True), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), default="RUNNING")
    model_used = Column(String(50), default="llama-3.1-8b-instant")
    total_tokens = Column(Integer, nullable=True)
    execution_sec = Column(Numeric(8, 2), nullable=True)
