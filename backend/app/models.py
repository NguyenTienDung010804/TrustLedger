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
    owner_name: Mapped[str] = mapped_column(String(200), default="")
    sector: Mapped[str] = mapped_column(String(20), default="")
    declared_revenue_12m: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    tax_filing_date: Mapped[date | None] = mapped_column(Date, nullable=True)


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
    created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=now_utc)
    import_batch_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    edited_count: Mapped[int] = mapped_column(Integer, default=0)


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
    prev_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)


class RateHit(Base):
    """Bộ đếm giới hạn tần suất dùng chung giữa các instance serverless (cửa sổ cố định)."""
    __tablename__ = "rate_hits"
    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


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
    model_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    params_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prev_id: Mapped[str | None] = mapped_column(String(32), nullable=True)


class OwnerConsentRecord(Base):
    """Bằng chứng chủ hộ đồng ý phát hành bản sao hộ chiếu (thời điểm, phiên bản điều khoản, IP đã băm)."""
    __tablename__ = "owner_consent_records"
    id: Mapped[str] = mapped_column(String(24), primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    at: Mapped[datetime] = mapped_column(DateTime)
    version: Mapped[str] = mapped_column(String(20))
    purpose: Mapped[str] = mapped_column(String(200), default="")
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actor_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bank_consent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class PassportIssuance(Base):
    """Mỗi bản sao PDF đã cấp cho một bên nhận: số bản sao, SHA-256 của chính tệp PDF, mã đồng ý."""
    __tablename__ = "passport_issuances"
    __table_args__ = (Index("ix_piss_doc", "document_id"), Index("ix_piss_sha", "pdf_sha256"))
    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(String(32))
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    recipient: Mapped[str] = mapped_column(String(200), default="")
    recipient_bank_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    copy_no: Mapped[int] = mapped_column(Integer, default=1)
    lang: Mapped[str] = mapped_column(String(2), default="vi")
    pdf_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime)
    actor_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    consent_id: Mapped[str | None] = mapped_column(String(24), nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class DebtDeclaration(Base):
    """Tự khai báo khoản vay hiện có (nhóm nợ theo Thông tư 11/2021/TT-NHNN). lender='' và monthly_payment=0: khai báo không có khoản vay."""
    __tablename__ = "debt_declarations"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    lender: Mapped[str] = mapped_column(String(200), default="")
    monthly_payment: Mapped[int] = mapped_column(BigInteger, default=0)
    outstanding: Mapped[int] = mapped_column(BigInteger, default=0)
    debt_group: Mapped[int] = mapped_column(Integer, default=1)
    declared_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class Representation(Base):
    """Cam kết của chủ hộ (tương tự thư giải trình ISA 580) trước khi phát hành hộ chiếu."""
    __tablename__ = "representations"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    version: Mapped[str] = mapped_column(String(20))
    ip: Mapped[str] = mapped_column(String(64), default="")
    at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class CicReport(Base):
    """Báo cáo tín dụng CIC do chủ hộ tự tra cứu và tải lên / nhập tay, hoặc yêu cầu tra cứu hỗ trợ (có đồng ý theo NĐ 13/2023).
    Không bao giờ lưu tài khoản/mật khẩu CIC. source: upload | manual | assisted."""
    __tablename__ = "cic_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id"), index=True)
    source: Mapped[str] = mapped_column(String(10), default="manual")
    report_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    cic_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_band: Mapped[str | None] = mapped_column(String(20), nullable=True)
    debt_group: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_outstanding: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    lenders_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    monthly_debt_service: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    has_bad_debt_5y: Mapped[bool] = mapped_column(Boolean, default=False)
    card_overdue: Mapped[bool] = mapped_column(Boolean, default=False)
    file_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    parsed_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    request_status: Mapped[str | None] = mapped_column(String(12), nullable=True)
    consent_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    consent_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


def audit_hash(prev: str | None, a: "AuditLog") -> str:
    import hashlib
    at = a.at.replace(microsecond=0).isoformat() if a.at else ""
    return hashlib.sha256(f"{prev or ''}|{at}|{a.actor_user_id}|{a.business_id}|{a.action}|{a.detail}".encode()).hexdigest()


def _chain_audit(session, flush_context, instances):
    """Nhật ký chỉ ghi thêm, nối chuỗi băm: prev_hash = băm của bản ghi liền trước."""
    new = [o for o in session.new if isinstance(o, AuditLog) and o.prev_hash is None]
    if not new:
        return
    from sqlalchemy import select
    with session.no_autoflush:
        last = session.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(1)).scalars().first()
    prev = audit_hash(last.prev_hash, last) if last else "genesis"
    for o in new:
        if o.at is None:
            o.at = now_utc()
        o.at = o.at.replace(microsecond=0)
        o.prev_hash = prev
        prev = audit_hash(prev, o)


def verify_audit_chain(db, limit: int = 200_000) -> dict:
    """Duyệt nhật ký theo id, tính lại băm. Trả {ok, checked, first_broken_id}."""
    prev, checked = None, 0
    q = db.query(AuditLog).order_by(AuditLog.id).yield_per(1000)
    for a in q.limit(limit):
        expect = "genesis" if prev is None else audit_hash(prev.prev_hash, prev)
        if a.prev_hash is not None and a.prev_hash != expect:
            return {"ok": False, "checked": checked, "first_broken_id": a.id}
        if a.prev_hash is None and prev is not None:
            return {"ok": False, "checked": checked, "first_broken_id": a.id}
        prev, checked = a, checked + 1
    return {"ok": True, "checked": checked, "first_broken_id": None}


def rebuild_audit_chain(db):
    """Chỉ dùng khi dọn dữ liệu demo cũ: nối lại chuỗi băm theo thứ tự id sau khi xóa bản ghi demo."""
    prev = None
    for a in db.query(AuditLog).order_by(AuditLog.id).all():
        a.prev_hash = "genesis" if prev is None else audit_hash(prev.prev_hash, prev)
        prev = a
    db.commit()


from sqlalchemy import event as _event  # noqa: E402
from sqlalchemy.orm import Session as _Session  # noqa: E402
_event.listen(_Session, "before_flush", _chain_audit)


class Job(Base):
    """Hàng đợi việc nền cho agent (chạy từng bước dưới 45s). status: queued | running | done | error."""
    __tablename__ = "jobs"
    __table_args__ = (Index("ix_jobs_status_created", "status", "created_at"), Index("ix_jobs_biz_kind", "business_id", "kind"))
    id: Mapped[int] = mapped_column(primary_key=True)
    business_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    kind: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(10), default="queued")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(String(400), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
