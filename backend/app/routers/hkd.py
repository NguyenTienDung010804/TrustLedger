import json
from datetime import timedelta
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import or_, func
from sqlalchemy.orm import Session
from ..db import engine, get_db
from ..models import Transaction, Consent, Bank, AuditLog, User, DebtDeclaration, Representation, Business, now_utc, iso_z
from ..security import current_hkd, bearer, current_user
from ..services import analytics as A, ingest as I, ai, passport as PS
from ..services.classifier import CATEGORIES

router = APIRouter()

SCOPES = ("passport", "monthly", "health", "stress")
AI_LIMIT_PER_HOUR = 30


@router.get("/health")
def health(cred: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    import os
    base = {"status": "degraded" if os.getenv("BOOT_ERROR") else "ok"}
    if not cred:
        return base
    u = current_user(cred, db)
    if u.role != "hkd":
        return base
    return {**A.health(db, u.business_id), "status": "ok"}


@router.get("/dashboard")
def dashboard(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.dashboard(db, u.business_id)


@router.get("/transactions")
def transactions(q: str = Query("", max_length=100), category: str = "", page: int = Query(1, ge=1, le=100000),
                 u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    qq = db.query(Transaction).filter_by(business_id=u.business_id)
    if q:
        like = f"%{q}%"
        qq = qq.filter(or_(Transaction.description.ilike(like), Transaction.counterparty.ilike(like)))
    if category:
        qq = qq.filter(Transaction.category == category)
    total = qq.count()
    items = qq.order_by(Transaction.date.desc(), Transaction.id.desc()).offset((page - 1) * 20).limit(20).all()
    return {"items": [A.tx_out(t) for t in items], "total": total}


class CatIn(BaseModel):
    category: str = Field(max_length=60)


@router.patch("/transactions/{tid}")
def patch_tx(tid: int, body: CatIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    t = db.get(Transaction, tid)
    if not t or t.business_id != u.business_id:
        raise HTTPException(404, "Không tìm thấy giao dịch")
    if body.category not in CATEGORIES:
        raise HTTPException(422, "Danh mục không hợp lệ")
    old = t.category
    t.category, t.category_by = body.category, "user"
    t.edited_count = (t.edited_count or 0) + 1
    if old != body.category:
        db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="tx.recategorize",
                        detail=f"Giao dịch #{tid}: {old} → {body.category}"))
    db.commit()
    return A.tx_out(t)


@router.get("/categories")
def categories(u: User = Depends(current_hkd)):
    return CATEGORIES


MAX_FILE = 2 * 1024 * 1024


@router.post("/ingest/file")
async def ingest_file(file: UploadFile = File(...), u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    data = await file.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise HTTPException(413, "Tệp quá lớn (tối đa 2 MB)")
    try:
        rows = I.read_file(file.filename or "", data)
    except I.FileTooLarge:
        raise HTTPException(413, f"Tệp có quá nhiều dòng (tối đa {I.MAX_ROWS})")
    except ValueError as e:
        if type(e).__module__.startswith(("defusedxml", "xml")):  # XXE, entity bomb: không lộ chi tiết parser
            print(f"[ingest] XML bị chặn: {type(e).__name__}", flush=True)
            raise HTTPException(422, "Không đọc được tệp, vui lòng kiểm tra định dạng")
        raise HTTPException(422, str(e))
    except Exception as e:  # tệp hỏng, zip bomb, XML lồng quá sâu...: không lộ chi tiết
        print(f"[ingest] tệp không hợp lệ: {type(e).__name__}", flush=True)
        raise HTTPException(422, "Không đọc được tệp, vui lòng kiểm tra định dạng")
    if not rows:
        raise HTTPException(422, "Không tìm thấy cột Ngày và Số tiền trong tệp")
    if len(rows) > I.MAX_ROWS:
        raise HTTPException(413, f"Tệp có quá nhiều dòng (tối đa {I.MAX_ROWS})")
    added, dup = I.insert_rows(db, u.business_id, rows, "file")
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="ingest.file",
                    detail=f"Nhập tệp {(file.filename or '')[:200]}: thêm {added}, trùng {dup}"))
    db.commit()
    return {"added": added, "duplicates": dup}


def ai_guard(db, u: User, action: str, detail: str):
    """Giới hạn lượt gọi AI theo người dùng (đếm AuditLog, chạy được trên serverless) và ghi nhật ký."""
    n = db.query(func.count(AuditLog.id)).filter(AuditLog.actor_user_id == u.id, AuditLog.action.like("ai.%"),
                                                 AuditLog.at > now_utc() - timedelta(hours=1)).scalar()
    if n >= AI_LIMIT_PER_HOUR:
        raise HTTPException(429, "Bạn đã dùng AI quá nhiều, thử lại sau ít phút")
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action=action, detail=detail))
    db.commit()


MAX_IMG = 5 * 1024 * 1024
MAGIC = [(b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"), (b"GIF87a", "image/gif"), (b"GIF89a", "image/gif")]


def sniff_image(data: bytes) -> str | None:
    for sig, mt in MAGIC:
        if data.startswith(sig):
            return mt
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@router.post("/ingest/photo")
async def ingest_photo(image: UploadFile = File(None), file: UploadFile = File(None), u: User = Depends(current_hkd),
                       db: Session = Depends(get_db)):
    up = image or file
    if not up:
        raise HTTPException(422, "Thiếu ảnh tải lên")
    ai.client()  # 503 sớm nếu thiếu key
    data = await up.read(MAX_IMG + 1)
    if len(data) > MAX_IMG:
        raise HTTPException(413, "Ảnh quá lớn (tối đa 5 MB)")
    mt = sniff_image(data)
    if not mt:
        raise HTTPException(415, "Định dạng ảnh không hỗ trợ")
    ai_guard(db, u, "ai.photo", "Đọc ảnh chứng từ bằng AI")
    return {"draft": ai.photo(data, mt)}


class PhotoItem(BaseModel):
    date: str = Field(max_length=30)
    amount: float = Field(gt=0, le=10_000_000_000)
    direction: Literal["in", "out"] = "in"
    description: str = Field("", max_length=400)


class ConfirmIn(BaseModel):
    items: list[PhotoItem] = Field(min_length=1, max_length=200)


@router.post("/ingest/photo/confirm")
def photo_confirm(body: ConfirmIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    try:
        rows = [{"date": I.parse_date(i.date), "amount": int(round(i.amount)), "direction": i.direction,
                 "description": i.description, "counterparty": ""} for i in body.items]
    except ValueError as e:
        raise HTTPException(422, str(e))
    added, dup = I.insert_rows(db, u.business_id, rows, "photo")
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="ingest.photo_confirm", detail=f"Xác nhận giao dịch từ ảnh: thêm {added}"))
    db.commit()
    return {"added": added}


@router.get("/forecast")
def forecast(days: int = 30, opening_balance: int | None = Query(None, ge=-1_000_000_000_000, le=1_000_000_000_000),
             u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.forecast(db, u.business_id, 90 if days >= 90 else 30, opening_balance)


@router.get("/trust")
def trust(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.trust(db, u.business_id)


@router.get("/books/s1a")
def s1a(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.books_s1a(db, u.business_id)


@router.get("/books/s2a")
def s2a(year: int | None = Query(None, ge=2000, le=2100), quarter: int | None = Query(None, ge=1, le=4),
        u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.books_s2a(db, u.business_id, year, quarter)


LANG_Q = Query("vi", pattern="^(vi|en)$")


def pdf_response(data: bytes, doc_id: str, lang: str):
    from fastapi.responses import Response
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="TrustLedger-{doc_id}-{lang}.pdf"',
                             "Cache-Control": "no-store"})


def _owner_core(db, bid, lang):
    c = A.ctx(db, bid)
    cx = PS.load_ctx(db, bid)
    p, sg = PS.cached_core_and_suggest(*c, cx, lang)
    return p, sg, c, cx


@router.get("/passport")
def passport(request: Request, lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Góc nhìn chủ hộ: kèm suggestions (không nằm trong mã băm, không gửi cho ngân hàng)."""
    p, sg, _, _ = _owner_core(db, u.business_id, lang)
    out = PS.issue(db, u.business_id, p, request, u.id)
    out["suggestions"] = sg
    return out


@router.get("/passport/suggestions")
def passport_suggestions(lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    p, sg, _, _ = _owner_core(db, u.business_id, lang)
    return {"score": p["score"], "grade": p["grade"], "items": sg}


@router.get("/passport/issuances")
def passport_issuances(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Danh sách các bản sao đã cấp (mới nhất trước) kèm trạng thái xác minh hiện tại của từng bản."""
    from ..models import PassportIssuance, PassportDocument
    out = []
    for iss in (db.query(PassportIssuance).filter(PassportIssuance.business_id == u.business_id)
                .order_by(PassportIssuance.issued_at.desc(), PassportIssuance.id.desc()).limit(50)):
        doc = db.get(PassportDocument, iss.document_id)
        st = "revoked" if iss.revoked else (PS.doc_status(db, doc) if doc else "invalid")
        out.append({"id": f"{iss.document_id}#{iss.copy_no}", "document_id": iss.document_id, "recipient": iss.recipient,
                    "copy_no": iss.copy_no, "lang": iss.lang, "issued_at": PS.iso_z(iss.issued_at), "status": st,
                    "pdf_sha256": iss.pdf_sha256})
    return out


@router.get("/passport/summary")
def passport_summary(lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Bản nhẹ cho màn hình chính: không phát hành tài liệu, không ghi nhật ký."""
    p, sg, (rows, today), cx = _owner_core(db, u.business_id, lang)
    prev_end = today.replace(day=1) - timedelta(days=1)
    delta = None
    prev_rows = [r for r in rows if r.date <= prev_end]
    if prev_rows:
        q = PS.cached_core(prev_rows, prev_end, cx, lang)
        delta = {"as_of": prev_end.isoformat(), "score": p["score"] - q["score"], "grade_prev": q["grade"],
                 "limit": p["suggested_limit"] - q["suggested_limit"]}
    return {"grade": p["grade"], "grade_label": p["grade_label"], "score": p["score"], "financial_score": p["financial_score"],
            "evidence_score": p["evidence_score"], "integrity_I": p["integrity_I"], "integrity_status": p["integrity"]["status"],
            "integrity_label": p["integrity"]["label"], "status": p["status"], "status_label": p["status_label"],
            "status_reasons": p["status_reasons"], "shareable": p["shareable"], "suggested_limit": p["suggested_limit"],
            "simplified_appraisal": p["simplified_appraisal"], "pd_band": p["pd_band"],
            "reason_codes": [r for r in p["reason_codes"] if r["polarity"] == "negative"][:3],
            "positive_codes": [r for r in p["reason_codes"] if r["polarity"] == "positive"][:3],
            "suggestions": sg[:3], "suggestions_total": len(sg), "delta_vs_last_month": delta,
            "months_of_data": p["metrics"]["months_of_data"], "model_version": p["model_version"], "cic": p["cic"]}


# ---- cam kết của chủ hộ (ISA 580 style) và tự khai báo nợ (Thông tư 11/2021)
@router.get("/representation")
def get_representation(lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    from ..i18n import t
    r = db.query(Representation).filter_by(business_id=u.business_id).order_by(Representation.at.desc()).first()
    return {"version": PS.REPRESENTATION_VERSION, "title": t(lang, "rep.title"), "items": [t(lang, f"rep.{i}") for i in range(1, 5)],
            "accepted": bool(r and r.version == PS.REPRESENTATION_VERSION), "accepted_at": iso_z(r.at) if r else None}


class RepIn(BaseModel):
    version: str = Field(max_length=20)
    accept_all: bool


@router.post("/representation")
def post_representation(body: RepIn, request: Request, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    if not body.accept_all or body.version != PS.REPRESENTATION_VERSION:
        raise HTTPException(422, "Cần xác nhận toàn bộ cam kết phiên bản hiện hành")
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()[:64]
    r = Representation(business_id=u.business_id, user_id=u.id, version=body.version, ip=ip, at=now_utc())
    db.add(r)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="representation.accept", detail=f"Xác nhận cam kết {body.version}"))
    db.commit()
    return {"accepted": True, "version": r.version, "accepted_at": iso_z(r.at)}


def debt_out(d):
    return {"id": d.id, "lender": d.lender, "monthly_payment": d.monthly_payment, "outstanding": d.outstanding,
            "debt_group": d.debt_group, "declared_at": iso_z(d.declared_at), "none": not d.lender and not d.monthly_payment}


@router.get("/debts")
def list_debts(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return [debt_out(d) for d in db.query(DebtDeclaration).filter_by(business_id=u.business_id).order_by(DebtDeclaration.id).all()]


class DebtIn(BaseModel):
    lender: str = Field("", max_length=200)
    monthly_payment: int = Field(0, ge=0, le=50_000_000_000)
    outstanding: int = Field(0, ge=0, le=500_000_000_000)
    debt_group: int = Field(1, ge=1, le=5)
    none: bool = False


@router.post("/debts")
def add_debt(body: DebtIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """none=true: khai báo không có khoản vay nào. Nhóm nợ 3-5 là điều kiện loại trực tiếp."""
    if not body.none and not body.lender.strip():
        raise HTTPException(422, "Cần tên bên cho vay")
    d = DebtDeclaration(business_id=u.business_id, lender="" if body.none else body.lender.strip(),
                        monthly_payment=0 if body.none else body.monthly_payment, outstanding=0 if body.none else body.outstanding,
                        debt_group=1 if body.none else body.debt_group, declared_at=now_utc())
    db.add(d)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="debt.declare",
                    detail="Khai báo không có khoản vay" if body.none else f"Khai báo khoản vay {d.lender[:80]}, nhóm {d.debt_group}"))
    db.commit()
    return debt_out(d)


@router.delete("/debts/{did}")
def delete_debt(did: int, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    d = db.get(DebtDeclaration, did)
    if not d or d.business_id != u.business_id:
        raise HTTPException(404, "Không tìm thấy khai báo")
    db.delete(d)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="debt.delete", detail=f"Xóa khai báo khoản vay #{did}"))
    db.commit()
    return {"deleted": did}


def render_copy(db, bid, p, lang, request, actor_id, recipient, bank_id=None, consent=None):
    """Cấp bản sao theo bên nhận, kiểm tra cộng sổ và chuỗi cấm, vẽ PDF rồi lưu SHA-256 của chính tệp PDF."""
    from ..services import pdf as PDF
    try:
        PS.assert_footing(p)
    except PS.FootingError as e:
        db.rollback()
        raise HTTPException(409, {"code": "footing_failed", "errors": e.errors,
                                  "message": "Số liệu hộ chiếu không cộng khớp, chưa thể phát hành PDF"})
    iss = PS.start_copy(db, bid, p, recipient, request, actor_id, bank_id=bank_id, consent=consent)
    try:
        data = PDF.render(p, lang, consent)
    except (PS.FootingError, PDF.ExportBlocked) as e:
        db.rollback()
        raise HTTPException(409, {"code": "export_blocked", "errors": e.errors, "message": "PDF bị chặn phát hành"})
    PS.finish_copy(db, bid, iss, data, actor_id)
    r = pdf_response(data, p["document"]["id"], lang)
    r.headers["X-Copy-No"] = str(iss["copy_no"])
    r.headers["X-PDF-SHA256"] = iss["pdf_sha256"]
    r.headers["X-Consent-Id"] = iss["consent_id"]
    return r


@router.get("/passport/pdf")
def passport_pdf(request: Request, lang: str = LANG_Q, recipient: str = Query("", max_length=120),
                 u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """recipient: tên hoặc mã ngân hàng nhận bản sao; in "Cấp cho: X (bản sao #n)" và watermark, ghi nhận lượt cấp."""
    from ..models import Bank
    p = PS.issue(db, u.business_id, A.passport(db, u.business_id, lang=lang), request, u.id, action="passport.pdf")
    bank_id, name = None, recipient.strip()
    if name.isdigit() and db.get(Bank, int(name)):
        bank_id, name = int(name), db.get(Bank, int(name)).name
    return render_copy(db, u.business_id, p, lang, request, u.id, name, bank_id=bank_id)


class StressIn(BaseModel):
    loan_amount: float = Field(gt=0, le=50_000_000_000)
    months: int = Field(ge=1, le=360)
    rate_pct: float = Field(ge=0, le=50)


@router.post("/passport/stress")
def stress(body: StressIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.stress(db, u.business_id, body.loan_amount, body.months, body.rate_pct)


def consent_out(c: Consent):
    return {"id": c.id, "bank_id": c.bank_id, "bank_name": c.bank.name, "scopes": c.scopes, "purpose": c.purpose,
            "created_at": iso_z(c.created_at), "expires_at": iso_z(c.expires_at), "revoked_at": iso_z(c.revoked_at), "active": c.active}


@router.get("/consents")
def list_consents(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    cs = db.query(Consent).filter_by(business_id=u.business_id).order_by(Consent.id.desc()).all()
    return [consent_out(c) for c in cs]


class ConsentIn(BaseModel):
    bank_id: int
    scopes: list[str] = Field(default_factory=list, max_length=10)
    purpose: str = Field("", max_length=300)
    days: int


SCOPE_VI = {"passport": "hộ chiếu tín dụng", "monthly": "thu chi theo tháng", "health": "sức khỏe tài chính", "stress": "thử sức chịu tải khoản vay"}


@router.post("/consents")
def create_consent(body: ConsentIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    if body.days > 180:
        raise HTTPException(422, "Thời hạn chia sẻ tối đa là 180 ngày")
    if body.days < 1:
        raise HTTPException(422, "Thời hạn chia sẻ phải từ 1 ngày trở lên")
    scopes = list(dict.fromkeys(body.scopes))
    if not scopes or any(s not in SCOPES for s in scopes):
        raise HTTPException(422, "Phạm vi chia sẻ không hợp lệ")
    bank = db.get(Bank, body.bank_id)
    if not bank:
        raise HTTPException(404, "Không tìm thấy ngân hàng")
    if "passport" in scopes:
        p = A.passport(db, u.business_id)
        if not p["shareable"]:
            db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="consent.blocked",
                            detail=f"Chặn chia sẻ hộ chiếu ({p['status']}): " + ", ".join(p["status_reasons"])))
            db.commit()
            from ..i18n import t
            raise HTTPException(409, {"code": "passport_blocked", "status": p["status"], "reasons": p["status_reasons"],
                                      "message": t("vi", "err.passport_blocked")})
    now = now_utc()
    # Mỗi ngân hàng chỉ có 1 quyền đang hiệu lực: thu hồi quyền cũ
    olds = db.query(Consent).filter(Consent.business_id == u.business_id, Consent.bank_id == body.bank_id,
                                    Consent.revoked_at.is_(None), Consent.expires_at > now).all()
    for o in olds:
        o.revoked_at = now
    c = Consent(business_id=u.business_id, bank_id=body.bank_id, scopes_json=json.dumps(scopes), purpose=body.purpose.strip(),
                created_at=now, expires_at=now + timedelta(days=body.days))
    db.add(c)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="consent.create",
                    detail=f"Cấp quyền cho {bank.name} ({body.days} ngày): " + ", ".join(SCOPE_VI[s] for s in scopes)
                    + (f"; thay thế {len(olds)} quyền cũ" if olds else "")))
    db.commit()
    return consent_out(c)


@router.post("/consents/{cid}/revoke")
def revoke(cid: int, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    c = db.get(Consent, cid)
    if not c or c.business_id != u.business_id:
        raise HTTPException(404, "Không tìm thấy quyền chia sẻ")
    if not c.revoked_at:
        c.revoked_at = now_utc()
        db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="consent.revoke", detail=f"Thu hồi quyền của {c.bank.name}"))
        db.commit()
    return consent_out(c)


ACTION_VI = {"auth.login": "Đăng nhập", "auth.login_fail": "Đăng nhập thất bại", "auth.register": "Đăng ký tài khoản",
             "consent.create": "Cấp quyền chia sẻ", "consent.revoke": "Thu hồi quyền chia sẻ", "tx.recategorize": "Đổi danh mục giao dịch",
             "ingest.file": "Nhập tệp giao dịch", "ingest.photo_confirm": "Nhập giao dịch từ ảnh", "ai.chat": "Hỏi trợ lý AI",
             "ai.photo": "Đọc ảnh bằng AI", "bank.view_profile": "Ngân hàng xem hồ sơ", "bank.list_profiles": "Ngân hàng xem danh sách",
             "bank.stress": "Ngân hàng thử sức chịu tải", "bank.access_denied": "Ngân hàng bị từ chối truy cập",
             "passport.issue": "Phát hành hộ chiếu", "passport.pdf": "Xuất PDF hộ chiếu", "representation.accept": "Xác nhận cam kết",
             "debt.declare": "Khai báo khoản vay", "debt.delete": "Xóa khai báo khoản vay", "consent.blocked": "Chặn chia sẻ hộ chiếu"}


@router.get("/audit")
def audit(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    rows = (db.query(AuditLog, User, Bank).outerjoin(User, User.id == AuditLog.actor_user_id).outerjoin(Bank, Bank.id == User.bank_id)
            .filter(AuditLog.business_id == u.business_id).order_by(AuditLog.at.desc(), AuditLog.id.desc()).limit(50).all())
    out = []
    for a, usr, bank in rows:
        actor = bank.name if bank else (usr.name if usr else "Hệ thống")
        detail = a.detail if a.action != "auth.login_fail" else "Sai mật khẩu"
        out.append({"at": iso_z(a.at), "action": a.action, "label": ACTION_VI.get(a.action, a.action), "actor_name": actor,
                    "is_bank": bool(bank), "detail": detail})
    return out


class Msg(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatIn(BaseModel):
    messages: list[Msg] = Field(min_length=1, max_length=20)


@router.post("/ai/chat")
def chat(body: ChatIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    if body.messages[-1].role != "user":
        raise HTTPException(422, "Tin nhắn cuối phải là câu hỏi của bạn")
    ai.client()
    ai_guard(db, u, "ai.chat", "Hỏi trợ lý AI")
    c = A.ctx(db, u.business_id)
    d, p = A.dashboard(db, u.business_id, c), A.passport(db, u.business_id, c)
    h = A.health(db, u.business_id, c)
    summary = (f"Doanh nghiệp: {p['business']['name']}. Thu 30 ngày: {d['income']} đ, chi: {d['expense']} đ, ròng: {d['net']} đ. "
               f"Doanh thu 12 tháng: {d['revenue_12m']} đ ({d['threshold_pct']}% ngưỡng 1 tỷ). Điểm sức khỏe tài chính: {h['score']}/100 hạng {p['grade']}. "
               + " ".join(f"{x['name']} {x['score']}/{x['max']}: {x['reason']}" for x in h["pillars"])
               + f" Theo tháng: {json.dumps(d['monthly'], ensure_ascii=False)}")
    return {"reply": ai.chat(summary, [m.model_dump() for m in body.messages])}


# ---- Báo cáo CIC: chủ hộ tự tra cứu và tải lên / nhập tay, hoặc yêu cầu tra cứu hỗ trợ có đồng ý (NĐ 13/2023)
MAX_CIC_PDF = 5 * 1024 * 1024


def _demo_user(u: User | None) -> bool:
    from ..seed import DOMAIN
    return bool(u and (u.email or "").lower().endswith("@" + DOMAIN))


def _cic_state(db, bid, lang, u: User | None = None):
    from ..i18n import t
    from ..services import cic as CIC
    from ..models import CicReport
    rep, req = PS.cic_ctx(db, bid)
    rows = db.query(CicReport).filter_by(business_id=bid).order_by(CicReport.id.desc()).all()
    return {"cic": CIC.view({"cic": rep, "cic_request": req}, A.today_vn(), lang),
            "reports": [PS.cic_out(r) for r in rows if r.source != "assisted" or r.request_status == "done"],
            "requests": [PS.cic_out(r) for r in rows if r.source == "assisted"],
            "consent_version": CIC.CONSENT_VERSION, "consent_text": t(lang, "cic.consent"), "privacy_note": t(lang, "cic.privacy"),
            "max_age_days": CIC.MAX_AGE_DAYS, "demo_mode": CIC.demo_mode() and _demo_user(u)}


def _own_cic(db, bid, rid):
    from ..models import CicReport
    r = db.get(CicReport, rid)
    if not r or r.business_id != bid:
        raise HTTPException(404, "Không tìm thấy báo cáo CIC")
    return r


@router.get("/cic")
def get_cic(lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return _cic_state(db, u.business_id, lang, u)


@router.post("/cic/upload")
async def cic_upload(file: UploadFile = File(...), lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Tải PDF báo cáo CIC do chủ hộ tự tra cứu. Tệp tải lên KHÔNG có chữ ký số được kiểm chứng nên luôn verified=false
    (tính là tự khai); đọc được thì điền sẵn số liệu, không đọc được thì chủ hộ xác nhận qua POST /cic/manual với report_id."""
    import hashlib
    from ..services import cic as CIC
    from ..models import CicReport
    data = await file.read(MAX_CIC_PDF + 1)
    if len(data) > MAX_CIC_PDF:
        raise HTTPException(413, "Tệp quá lớn (tối đa 5 MB)")
    if not data.startswith(b"%PDF"):
        raise HTTPException(422, "Cần tệp PDF báo cáo CIC")
    sha = hashlib.sha256(data).hexdigest()
    today = A.today_vn()
    res = CIC.parse_pdf(data, today)
    f = res["fields"]
    r = db.query(CicReport).filter_by(business_id=u.business_id, file_sha256=sha).first()
    if not r:
        r = CicReport(business_id=u.business_id, source="upload", file_sha256=sha, created_at=now_utc())
        db.add(r)
    r.report_date = date_or_none(f.get("report_date"))
    for k in ("cic_score", "score_band", "debt_group", "total_outstanding", "monthly_debt_service", "lenders_count"):
        setattr(r, k, f.get(k))
    r.has_bad_debt_5y, r.card_overdue = bool(f.get("has_bad_debt_5y")), bool(f.get("card_overdue"))
    r.parsed_ok, r.verified = res["parsed_ok"], False  # không tin tệp do người dùng tải lên là "đã xác thực"
    if not res["parsed_ok"]:
        r.debt_group = None  # chưa đủ số liệu: chưa được tính cho đến khi chủ hộ xác nhận
    db.flush()
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="cic.upload",
                    detail=f"Tải báo cáo CIC #{r.id} (đọc được: {'có' if res['parsed_ok'] else 'không'}, dấu hiệu CIC: {'có' if res['verified'] else 'không'})"))
    db.commit()
    return {"report": PS.cic_out(r), "parsed_ok": res["parsed_ok"], "verified": False, "looks_like_cic": res["verified"], "missing": res["missing"],
            "needs_confirmation": not res["parsed_ok"], "prefill": f, **_cic_state(db, u.business_id, lang, u)}


def date_or_none(v):
    from datetime import date as _date
    try:
        return _date.fromisoformat(v) if v else None
    except ValueError:
        return None


class CicManualIn(BaseModel):
    report_id: int | None = None
    report_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    cic_score: int | None = Field(None, ge=150, le=850)
    debt_group: int = Field(ge=1, le=5)
    total_outstanding: int = Field(0, ge=0, le=500_000_000_000)
    monthly_debt_service: int = Field(0, ge=0, le=50_000_000_000)
    lenders_count: int = Field(0, ge=0, le=50)
    has_bad_debt_5y: bool = False
    card_overdue: bool = False


@router.post("/cic/manual")
def cic_manual(body: CicManualIn, lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Nhập tay số liệu CIC (hoặc xác nhận bản nháp từ tệp tải lên qua report_id). Luôn verified=false (chủ hộ tự khai)."""
    from ..services import cic as CIC
    from ..models import CicReport
    rd = date_or_none(body.report_date)
    today = A.today_vn()
    if not rd or rd > today or (today - rd).days > 5 * 365:
        raise HTTPException(422, "Ngày báo cáo không hợp lệ")
    if body.report_id:
        r = _own_cic(db, u.business_id, body.report_id)
        if r.source == "assisted":
            raise HTTPException(422, "Không sửa được kết quả tra cứu hỗ trợ")
    else:
        r = CicReport(business_id=u.business_id, source="manual", created_at=now_utc())
        db.add(r)
    for k in ("cic_score", "debt_group", "total_outstanding", "monthly_debt_service", "lenders_count", "has_bad_debt_5y", "card_overdue"):
        setattr(r, k, getattr(body, k))
    r.report_date, r.score_band, r.verified = rd, CIC.score_band(body.cic_score), False
    db.flush()
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="cic.manual",
                    detail=f"Nhập số liệu CIC #{r.id}: nhóm {r.debt_group}, ngày {rd.isoformat()}"))
    db.commit()
    return {"report": PS.cic_out(r), **_cic_state(db, u.business_id, lang, u)}


class CicRequestIn(BaseModel):
    consent: bool
    consent_version: str = Field(max_length=20)


@router.post("/cic/request")
def cic_request(body: CicRequestIn, lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Yêu cầu TrustLedger tra cứu CIC hỗ trợ (qua đối tác được cấp phép). Bắt buộc đồng ý rõ ràng; không nhận mật khẩu CIC."""
    from ..i18n import t
    from ..services import cic as CIC
    from ..models import CicReport
    if not body.consent or body.consent_version != CIC.CONSENT_VERSION:
        raise HTTPException(422, "Cần đồng ý chia sẻ dữ liệu CIC (phiên bản hiện hành)")
    open_ = db.query(CicReport).filter(CicReport.business_id == u.business_id, CicReport.source == "assisted",
                                       CicReport.request_status.in_(("pending", "processing"))).first()
    if open_:
        raise HTTPException(409, "Đã có yêu cầu đang xử lý")
    now = now_utc()
    r = CicReport(business_id=u.business_id, source="assisted", request_status="pending", consent_version=body.consent_version,
                  consent_text=t(lang, "cic.consent"), consent_at=now, created_at=now)
    db.add(r)
    db.flush()
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="cic.request",
                    detail=f"Yêu cầu tra cứu CIC hỗ trợ #{r.id}, đồng ý {body.consent_version}"))
    db.commit()
    return {"request": PS.cic_out(r), **_cic_state(db, u.business_id, lang, u)}


@router.post("/cic/request/{rid}/simulate")
def cic_request_simulate(rid: int, lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    """Chỉ ở DEMO_MODE: mô phỏng đối tác hoàn tất tra cứu (pending -> processing -> done). Số liệu suy ra từ khai báo nợ."""
    from ..services import cic as CIC
    if not CIC.demo_mode() or not _demo_user(u):  # chỉ tài khoản demo mới mô phỏng được kết quả tra cứu
        raise HTTPException(404, "Không tìm thấy")
    r = _own_cic(db, u.business_id, rid)
    if r.source != "assisted" or r.request_status not in ("pending", "processing"):
        raise HTTPException(409, "Yêu cầu không ở trạng thái chờ")
    if r.request_status == "pending":
        r.request_status = "processing"
    else:
        ds = [d for d in db.query(DebtDeclaration).filter_by(business_id=u.business_id).all() if d.lender or d.monthly_payment]
        r.request_status, r.report_date, r.verified, r.parsed_ok = "done", A.today_vn(), True, True
        r.debt_group = max((d.debt_group for d in ds), default=1)
        r.total_outstanding = sum(d.outstanding for d in ds)
        r.monthly_debt_service = sum(d.monthly_payment for d in ds)
        r.lenders_count = len({d.lender for d in ds})
        r.cic_score = {1: 640, 2: 540}.get(r.debt_group, 450)
        r.score_band = CIC.score_band(r.cic_score)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="cic.request_status",
                    detail=f"Yêu cầu CIC #{r.id}: {r.request_status} (demo)"))
    db.commit()
    return {"request": PS.cic_out(r), **_cic_state(db, u.business_id, lang, u)}


@router.delete("/cic/{rid}")
def cic_delete(rid: int, lang: str = LANG_Q, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    r = _own_cic(db, u.business_id, rid)
    db.delete(r)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="cic.delete", detail=f"Xóa báo cáo/yêu cầu CIC #{rid}"))
    db.commit()
    return {"deleted": rid, **_cic_state(db, u.business_id, lang, u)}


@router.get("/audit/verify")
def audit_verify(u: User = Depends(current_user), db: Session = Depends(get_db)):
    """Kiểm tra toàn vẹn chuỗi băm của nhật ký (chỉ trả kết quả, không lộ nội dung nhật ký của người khác)."""
    from ..models import verify_audit_chain
    from .. import ratelimit as RL
    RL.hit(db, None, "audit_verify", 20, 3600, ident=str(u.id))
    return verify_audit_chain(db)
