from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session, joinedload
from ..db import get_db
from ..models import Consent, Business, User, AuditLog, Bank, now_utc, iso_z
from ..security import current_bank
from ..services import analytics as A
from .hkd import consent_out, StressIn, SCOPE_VI, LANG_Q, pdf_response, render_copy
from ..services import passport as PS
from ..i18n import t

from ..services.integrity import SECTOR_OF_GROUP

router = APIRouter()


def bank_name(db, u):
    b = db.get(Bank, u.bank_id)
    return b.name if b else "Ngân hàng"


def active_consent(db, u, bid):
    c = (db.query(Consent).filter(Consent.business_id == bid, Consent.bank_id == u.bank_id, Consent.revoked_at.is_(None),
                                  Consent.expires_at > now_utc()).order_by(Consent.expires_at.desc()).first())
    if not c:
        db.add(AuditLog(actor_user_id=u.id, business_id=bid, action="bank.access_denied",
                        detail=f"{bank_name(db, u)} truy cập khi chưa có quyền"))
        db.commit()
        raise HTTPException(403, "Doanh nghiệp chưa cấp quyền hoặc đã thu hồi quyền chia sẻ dữ liệu")
    return c


@router.get("/bank/profiles")
def profiles(lang: str = LANG_Q, u: User = Depends(current_bank), db: Session = Depends(get_db)):
    cs = (db.query(Consent, Business).join(Business, Business.id == Consent.business_id).options(joinedload(Consent.bank))
          .filter(Consent.bank_id == u.bank_id, Consent.revoked_at.is_(None), Consent.expires_at > now_utc())
          .order_by(Consent.business_id, Consent.expires_at.desc()).all())
    out, seen = [], set()
    name = bank_name(db, u)
    for c, b in cs:
        if b.id in seen:
            continue
        seen.add(b.id)
        row = {"business_id": b.id, "name": b.name, "industry": t(lang, f"sector.{getattr(b, 'sector', None) or SECTOR_OF_GROUP.get(b.industry_group or 4, 'other')}"),
               "industry_full": t(lang, f"industry.{b.industry_group or 4}"), "score": None, "grade": None,
               "scopes": c.scopes, "expires_at": iso_z(c.expires_at)}
        if "passport" in c.scopes:
            p = A.passport(db, b.id, lang=lang)
            row["score"], row["grade"] = p["score"], p["grade"]
            row["industry"] = p["business"]["sector_label"]
            row["cic_badge"], row["cic_status"] = p["cic"]["badge"], p["cic"]["status"]
        out.append(row)
        db.add(AuditLog(actor_user_id=u.id, business_id=b.id, action="bank.list_profiles", detail=f"{name} xem danh sách hồ sơ"))
    db.commit()
    return out


@router.get("/bank/profiles/{bid}")
def profile(bid: int, request: Request, lang: str = LANG_Q, u: User = Depends(current_bank), db: Session = Depends(get_db)):
    c = active_consent(db, u, bid)
    sc = c.scopes
    db.add(AuditLog(actor_user_id=u.id, business_id=bid, action="bank.view_profile",
                    detail=f"{bank_name(db, u)} xem " + ", ".join(SCOPE_VI.get(s, s) for s in sc if s != "stress")))
    db.commit()
    out = {"consent": consent_out(c)}
    ctx = A.ctx(db, bid)
    if "passport" in sc:
        out["passport"] = PS.issue(db, bid, A.passport(db, bid, ctx, lang), request, u.id)
    if "monthly" in sc:
        out["monthly"] = A.monthly_rows(*ctx)
    if "health" in sc:
        out["health"] = A.health(db, bid, ctx)
    return out


@router.post("/bank/profiles/{bid}/stress")
def bank_stress(bid: int, body: StressIn, u: User = Depends(current_bank), db: Session = Depends(get_db)):
    c = active_consent(db, u, bid)
    if "stress" not in c.scopes:
        raise HTTPException(403, "Doanh nghiệp không chia sẻ phạm vi này")
    db.add(AuditLog(actor_user_id=u.id, business_id=bid, action="bank.stress",
                    detail=f"{bank_name(db, u)} thử khoản vay " + f"{round(body.loan_amount):,}".replace(",", ".") + " đ"))
    db.commit()
    return A.stress(db, bid, body.loan_amount, body.months, body.rate_pct)


@router.get("/bank/profiles/{bid}/pdf")
def bank_pdf(bid: int, request: Request, lang: str = LANG_Q, u: User = Depends(current_bank), db: Session = Depends(get_db)):
    c = active_consent(db, u, bid)
    if "passport" not in c.scopes:
        raise HTTPException(403, "Doanh nghiệp không chia sẻ phạm vi này")
    p = PS.issue(db, bid, A.passport(db, bid, lang=lang), request, u.id, action="bank.passport_pdf")
    return render_copy(db, bid, p, lang, request, u.id, bank_name(db, u), bank_id=u.bank_id, consent=consent_out(c))
