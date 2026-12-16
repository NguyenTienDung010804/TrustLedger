import json
from datetime import datetime, date, timezone
from sqlalchemy import String, Integer, BigInteger, Boolean, Date, DateTime, ForeignKey, Text, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now_utc() -> datetime:
    """UTC hiện tại, dạng naive (cột DateTime không có tz)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso_z(d: datetime | None) -> str | None:
    return d.replace(microsecond=0).isoformat() + "Z" if d else None


class Bank(Base):
    __tablename__ = "banks"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)


class Business(Base):
    __tablename__ = "businesses"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    tax_code: Mapped[str] = mapped_column(String(30), default="")
    industry_group: Mapped[int] = mapped_column(Integer, default=2)
    cash_balance: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(200))
    business_id: Mapped[int | None] = mapped_column(ForeignKey("businesses.id"), nullable=True)
    bank_id: Mapped[int | None] = mapped_column(ForeignKey("banks.id"), nullable=True)


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (Index("ix_tx_biz_date", "business_id", "date"), UniqueConstraint("business_id", "dedup_key", name="uq_tx_biz_dedup"))
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    amount: Mapped[int] = mapped_column(BigInteger)
    direction: Mapped[str] = mapped_column(String(3))
    description: Mapped[str] = mapped_column(String(400), default="")
    counterparty: Mapped[str] = mapped_column(String(200), default="")
    category: Mapped[str] = mapped_column(String(60), default="Khác")
    category_by: Mapped[str] = mapped_column(String(10), default="rule")
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    source_kind: Mapped[str] = mapped_column(String(20), default="bank")
    dedup_key: Mapped[str] = mapped_column(String(80), index=True, default="")


class Consent(Base):
    __tablename__ = "consents"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    bank_id: Mapped[int] = mapped_column(ForeignKey("banks.id"))
    scopes_json: Mapped[str] = mapped_column(Text, default="[]")
    purpose: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    bank = relationship("Bank")

    @property
    def scopes(self):
        return json.loads(self.scopes_json)

    @property
    def active(self):
        return self.revoked_at is None and self.expires_at > now_utc()


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_biz_at", "business_id", "at"), Index("ix_audit_actor_at", "actor_user_id", "at"))
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    actor_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    business_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action: Mapped[str] = mapped_column(String(60))
    detail: Mapped[str] = mapped_column(String(400), default="")


class PassportDocument(Base):
    """Hộ chiếu tín dụng đã phát hành: lưu payload + SHA-256 để trang /verify đối chiếu."""
    __tablename__ = "passport_documents"
    __table_args__ = (Index("ix_pdoc_biz_sha", "business_id", "sha256"),)
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    lang: Mapped[str] = mapped_column(String(2), default="vi")
    payload_json: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    issued_at: Mapped[datetime] = mapped_column(DateTime)
    valid_until: Mapped[datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
