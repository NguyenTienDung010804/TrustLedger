from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User, Bank, Business, AuditLog
from .. import ratelimit as RL
from ..security import hash_pw, verify_pw, make_token, DUMMY_HASH, pw_too_long, current_user, user_out

router = APIRouter()


EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class LoginIn(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)


class RegisterIn(BaseModel):
    email: str = Field(max_length=200, pattern=EMAIL_RE)
    password: str = Field(max_length=200)
    name: str = Field(min_length=1, max_length=200)
    business_name: str = Field(min_length=1, max_length=200)
    tax_code: str = Field(pattern=r"^\d{10}(\d{3})?$")
    industry_group: int
    agree: bool


def token_resp(u):
    return {"access_token": make_token(u), "user": user_out(u)}


@router.post("/auth/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    ip = RL.client_ip(request)
    # Giới hạn theo IP và theo cặp IP + email: kẻ xấu không khóa được tài khoản của người khác (kể cả tài khoản demo)
    RL.hit(db, request, "login_ip", 60, 900, message="Đăng nhập sai quá nhiều lần, thử lại sau 15 phút")
    pair = f"{ip}|{email}"
    if RL.blocked(db, "login_fail", pair, 10, 900):
        raise HTTPException(429, "Đăng nhập sai quá nhiều lần, thử lại sau 15 phút", headers={"Retry-After": "900"})
    u = db.query(User).filter_by(email=email).first()
    ok = verify_pw(body.password, u.password_hash if u else DUMMY_HASH)
    if not u or not ok:
        if u:  # chỉ ghi nhật ký cho tài khoản có thật để bảng không phình vô hạn
            db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="auth.login_fail", detail="Đăng nhập sai mật khẩu"))
            db.commit()
        try:
            RL.hit(db, request, "login_fail", 10, 900, ident=pair)
        except HTTPException:
            pass
        raise HTTPException(401, "Email hoặc mật khẩu không đúng")
    db.add(AuditLog(actor_user_id=u.id, business_id=u.business_id, action="auth.login", detail="Đăng nhập thành công"))
    db.commit()
    return token_resp(u)


@router.post("/auth/register")
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    RL.hit(db, request, "register_ip", 5, 3600, message="Đăng ký quá nhiều lần, thử lại sau")
    if not body.agree:
        raise HTTPException(422, "Bạn cần đồng ý với điều khoản sử dụng")
    if not 1 <= body.industry_group <= 4:
        raise HTTPException(422, "Nhóm ngành phải từ 1 đến 4")
    if len(body.password) < 8:
        raise HTTPException(422, "Mật khẩu phải có ít nhất 8 ký tự")
    if pw_too_long(body.password):
        raise HTTPException(422, "Mật khẩu tối đa 72 byte")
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
def banks(response: Response, db: Session = Depends(get_db)):
    # Danh sách ngân hàng công khai, hầu như không đổi: cho CDN và trình duyệt lưu đệm (kèm ETag)
    response.headers["Cache-Control"] = "public, max-age=300, s-maxage=3600, stale-while-revalidate=86400"
    return [{"id": b.id, "name": b.name} for b in db.query(Bank).all()]
