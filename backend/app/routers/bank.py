from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Consent, Business, User, AuditLog
from ..security import current_bank
from ..services import analytics as A
from .hkd import consent_out, StressIn

router = APIRouter()


def active_consent(db, u, bid):
    c = (db.query(Consent).filter(Consent.business_id == bid, Consent.bank_id == u.bank_id, Consent.revoked_at.is_(None),
                                  Consent.expires_at > datetime.utcnow()).order_by(Consent.expires_at.desc()).first())
    if not c:
        db.add(AuditLog(actor_user_id=u.id, business_id=bid, action="bank.access_denied", detail=f"bank {u.bank_id}"))
        db.commit()
        raise HTTPException(403, "Doanh nghiệp chưa cấp quyền hoặc đã thu hồi quyền chia sẻ dữ liệu")
    return c


@router.get("/bank/profiles")
def profiles(u: User = Depends(current_bank), db: Session = Depends(get_db)):
    cs = db.query(Consent).filter(Consent.bank_id == u.bank_id, Consent.revoked_at.is_(None), Consent.expires_at > datetime.utcnow()).all()
    out, seen = [], set()
    for c in cs:
        if c.business_id in seen:
            continue
        seen.add(c.business_id)
        b = db.get(Business, c.business_id)
        p = A.passport(db, b.id)
        out.append({"business_id": b.id, "name": b.name, "industry": p["business"]["industry"], "score": p["score"], "grade": p["grade"],
                    "expires_at": c.expires_at.isoformat()})
    return out


@router.get("/bank/profiles/{bid}")
def profile(bid: int, u: User = Depends(current_bank), db: Session = Depends(get_db)):
    c = active_consent(db, u, bid)
    db.add(AuditLog(actor_user_id=u.id, business_id=bid, action="bank.view_profile", detail=f"bank {u.bank_id}"))
    db.commit()
    return {"passport": A.passport(db, bid), "monthly": A.monthly(db, bid), "health": A.health(db, bid), "consent": consent_out(c)}


@router.post("/bank/profiles/{bid}/stress")
def bank_stress(bid: int, body: StressIn, u: User = Depends(current_bank), db: Session = Depends(get_db)):
    active_consent(db, u, bid)
    db.add(AuditLog(actor_user_id=u.id, business_id=bid, action="bank.stress", detail=f"{body.loan_amount}"))
    db.commit()
    return A.stress(db, bid, body.loan_amount, body.months, body.rate_pct)
