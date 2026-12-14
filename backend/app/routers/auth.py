from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User, Bank, Business
from ..security import hash_pw, verify_pw, make_token, current_user, user_out

router = APIRouter()


class LoginIn(BaseModel):
    email: str
    password: str


class RegisterIn(BaseModel):
    email: str
    password: str
    name: str
    business_name: str
    tax_code: str
    industry_group: int
    agree: bool


def token_resp(u):
    return {"access_token": make_token(u), "user": user_out(u)}


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(email=body.email.strip().lower()).first()
    if not u or not verify_pw(body.password, u.password_hash):
        raise HTTPException(401, "Email hoặc mật khẩu không đúng")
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
    db.commit()
    return token_resp(u)


@router.get("/auth/me")
def me(u: User = Depends(current_user)):
    return user_out(u)


@router.get("/banks")
def banks(db: Session = Depends(get_db)):
    return [{"id": b.id, "name": b.name} for b in db.query(Bank).all()]
