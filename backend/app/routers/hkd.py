import os
import json
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..db import engine, get_db
from ..models import Transaction, Consent, Bank, AuditLog, User
from ..security import current_hkd, bearer, current_user
from ..services import analytics as A, ingest as I, ai
from ..services.classifier import CATEGORIES

router = APIRouter()


@router.get("/health")
def health(cred: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)):
    if not cred:
        return {"status": "ok", "db": engine.dialect.name, "boot_error": os.getenv("BOOT_ERROR")}
    u = current_user(cred, db)
    if u.role != "hkd":
        return {"status": "ok", "db": engine.dialect.name, "boot_error": os.getenv("BOOT_ERROR")}
    return {**A.health(db, u.business_id), "status": "ok"}


@router.get("/dashboard")
def dashboard(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.dashboard(db, u.business_id)


@router.get("/transactions")
def transactions(q: str = "", category: str = "", page: int = 1, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    qq = db.query(Transaction).filter_by(business_id=u.business_id)
    if q:
        like = f"%{q}%"
        qq = qq.filter(or_(Transaction.description.ilike(like), Transaction.counterparty.ilike(like)))
    if category:
        qq = qq.filter(Transaction.category == category)
    total = qq.count()
    items = qq.order_by(Transaction.date.desc(), Transaction.id.desc()).offset((max(page, 1) - 1) * 20).limit(20).all()
    return {"items": [A.tx_out(t) for t in items], "total": total}


class CatIn(BaseModel):
    category: str


@router.patch("/transactions/{tid}")
def patch_tx(tid: int, body: CatIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    t = db.get(Transaction, tid)
    if not t or t.business_id != u.business_id:
        raise HTTPException(404, "Không tìm thấy giao dịch")
    if body.category not in CATEGORIES:
        raise HTTPException(422, "Danh mục không hợp lệ")
    t.category, t.category_by = body.category, "user"
    db.commit()
    return A.tx_out(t)


@router.get("/categories")
def categories(u: User = Depends(current_hkd)):
    return CATEGORIES


@router.post("/ingest/file")
async def ingest_file(file: UploadFile = File(...), u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    data = await file.read()
    try:
        rows = I.read_file(file.filename or "", data)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(422, "Không đọc được tệp, vui lòng kiểm tra định dạng")
    added, dup = I.insert_rows(db, u.business_id, rows, "file")
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="ingest.file", detail=f"{file.filename}: +{added}"))
    db.commit()
    return {"added": added, "duplicates": dup}


@router.post("/ingest/photo")
async def ingest_photo(image: UploadFile = File(None), file: UploadFile = File(None), u: User = Depends(current_hkd)):
    up = image or file
    if not up:
        raise HTTPException(422, "Thiếu ảnh tải lên")
    ai.client()  # 503 sớm nếu thiếu key
    mt = up.content_type if (up.content_type or "").startswith("image/") else "image/jpeg"
    return {"draft": ai.photo(await up.read(), mt)}


class PhotoItem(BaseModel):
    date: str
    amount: float
    direction: str = "in"
    description: str = ""


class ConfirmIn(BaseModel):
    items: list[PhotoItem]


@router.post("/ingest/photo/confirm")
def photo_confirm(body: ConfirmIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    try:
        rows = [{"date": I.parse_date(i.date), "amount": int(abs(i.amount)), "direction": "out" if i.direction == "out" else "in",
                 "description": i.description, "counterparty": ""} for i in body.items]
    except ValueError as e:
        raise HTTPException(422, str(e))
    added, _ = I.insert_rows(db, u.business_id, rows, "photo")
    return {"added": added}


@router.get("/forecast")
def forecast(days: int = 30, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.forecast(db, u.business_id, 90 if days >= 90 else 30)


@router.get("/trust")
def trust(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.trust(db, u.business_id)


@router.get("/books/s1a")
def s1a(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.books_s1a(db, u.business_id)


@router.get("/books/s2a")
def s2a(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.books_s2a(db, u.business_id)


@router.get("/passport")
def passport(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.passport(db, u.business_id)


class StressIn(BaseModel):
    loan_amount: float
    months: int
    rate_pct: float


@router.post("/passport/stress")
def stress(body: StressIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    return A.stress(db, u.business_id, body.loan_amount, body.months, body.rate_pct)


def consent_out(c: Consent):
    return {"id": c.id, "bank_id": c.bank_id, "bank_name": c.bank.name, "scopes": c.scopes, "purpose": c.purpose,
            "expires_at": c.expires_at.isoformat(), "revoked_at": c.revoked_at.isoformat() if c.revoked_at else None, "active": c.active}


@router.get("/consents")
def list_consents(u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    cs = db.query(Consent).filter_by(business_id=u.business_id).order_by(Consent.id.desc()).all()
    return [consent_out(c) for c in cs]


class ConsentIn(BaseModel):
    bank_id: int
    scopes: list[str] = Field(default_factory=list)
    purpose: str = ""
    days: int


@router.post("/consents")
def create_consent(body: ConsentIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    if body.days > 180:
        raise HTTPException(422, "Thời hạn chia sẻ tối đa là 180 ngày")
    if body.days < 1:
        raise HTTPException(422, "Thời hạn chia sẻ phải từ 1 ngày trở lên")
    if not db.get(Bank, body.bank_id):
        raise HTTPException(404, "Không tìm thấy ngân hàng")
    now = datetime.utcnow()
    c = Consent(business_id=u.business_id, bank_id=body.bank_id, scopes_json=json.dumps(body.scopes), purpose=body.purpose,
                created_at=now, expires_at=now + timedelta(days=body.days))
    db.add(c)
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="consent.create", detail=f"bank {body.bank_id}, {body.days} ngày"))
    db.commit()
    return consent_out(c)


@router.post("/consents/{cid}/revoke")
def revoke(cid: int, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    c = db.get(Consent, cid)
    if not c or c.business_id != u.business_id:
        raise HTTPException(404, "Không tìm thấy quyền chia sẻ")
    if not c.revoked_at:
        c.revoked_at = datetime.utcnow()
        db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="consent.revoke", detail=f"consent {cid}"))
        db.commit()
    return consent_out(c)


class ChatIn(BaseModel):
    messages: list[dict]


@router.post("/ai/chat")
def chat(body: ChatIn, u: User = Depends(current_hkd), db: Session = Depends(get_db)):
    ai.client()
    d, h, p = A.dashboard(db, u.business_id), A.health(db, u.business_id), A.passport(db, u.business_id)
    summary = (f"Doanh nghiệp: {p['business']['name']}. Thu 30 ngày: {d['income']} đ, chi: {d['expense']} đ, ròng: {d['net']} đ. "
               f"Doanh thu 12 tháng: {d['revenue_12m']} đ ({d['threshold_pct']}% ngưỡng 1 tỷ). Điểm sức khỏe tài chính: {h['score']}/100 hạng {h['grade']}. "
               + " ".join(f"{x['name']} {x['score']}/{x['max']}: {x['reason']}" for x in h["pillars"])
               + f" Theo tháng: {json.dumps(d['monthly'], ensure_ascii=False)}")
    return {"reply": ai.chat(summary, body.messages)}
