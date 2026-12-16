from fastapi import APIRouter, Depends, HTTPException
from datetime import timedelta
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User, Bank, Business, AuditLog, now_utc
from ..security import hash_pw, verify_pw, make_token, current_user, user_out

router = APIRouter()


EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class LoginIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)


class RegisterIn(BaseModel):
    email: str = Field(max_length=200, pattern=EMAIL_RE)
    password: str = Field(max_length=72)
    name: str = Field(min_length=1, max_length=200)
    business_name: str = Field(min_length=1, max_length=200)
    tax_code: str = Field(pattern=r"^\d{10}(\d{3})?$")
    industry_group: int
    agree: bool


def token_resp(u):
    return {"access_token": make_token(u), "user": user_out(u)}


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    fails = db.query(func.count(AuditLog.id)).filter(AuditLog.action == "auth.login_fail", AuditLog.detail == email,
                                                     AuditLog.at > now_utc() - timedelta(minutes=15)).scalar()
    if fails >= 10:
        raise HTTPException(429, "Đăng nhập sai quá nhiều lần, thử lại sau 15 phút")
    u = db.query(User).filter_by(email=email).first()
    if not u or not verify_pw(body.password, u.password_hash):
        db.add(AuditLog(actor_user_id=u.id if u else None, business_id=u.business_id if u else None, action="auth.login_fail", detail=email))
        db.commit()
        raise HTTPException(401, "Email hoặc mật khẩu không đúng")
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="auth.login", detail="Đăng nhập thành công"))
    db.commit()
    return token_resp(u)


@router.post("/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if not body.agree:
        raise HTTPException(422, "Bạn cần đồng ý với điều khoản sử dụng")
    if not 1 <= body.industry_group <= 4:
        raise HTTPException(422, "Nhóm ngành phải từ 1 đến 4")
    if len(body.password) < 8:
        raise HTTPException(422, "Mật khẩu phải có ít nhất 8 ký tự")
    email = body.email.strip().lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(409, "Email đã được đăng ký")
    b = Business(name=body.business_name, tax_code=body.tax_code, industry_group=body.industry_group)
    db.add(b)
    db.flush()
    u = User(email=email, password_hash=hash_pw(body.password), role="hkd", name=body.name, business_id=b.id)
    db.add(u)
    db.flush()
    db.add(AuditLog(actor_user_id=u.id, business_id=b.id, action="auth.register", detail="Đăng ký tài khoản hộ kinh doanh"))
    db.commit()
    return token_resp(u)


@router.get("/auth/me")
def me(u: User = Depends(current_user)):
    return user_out(u)


@router.get("/banks")
def banks(db: Session = Depends(get_db)):
    return [{"id": b.id, "name": b.name} for b in db.query(Bank).all()]
