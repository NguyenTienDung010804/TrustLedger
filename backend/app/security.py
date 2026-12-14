import os
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .db import get_db
from .models import User

SECRET = os.getenv("JWT_SECRET") or "dev-secret-change-me-trustledger-v2-32bytes"
bearer = HTTPBearer(auto_error=False)


def hash_pw(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_pw(p: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(p.encode(), h.encode())
    except Exception:
        return False


def make_token(user: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(hours=12)
    return jwt.encode({"sub": str(user.id), "exp": exp}, SECRET, algorithm="HS256")


def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not cred:
        raise HTTPException(401, "Chưa đăng nhập")
    try:
        data = jwt.decode(cred.credentials, SECRET, algorithms=["HS256"])
        user = db.get(User, int(data["sub"]))
    except Exception:
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn")
    if not user:
        raise HTTPException(401, "Tài khoản không tồn tại")
    return user


def current_hkd(user: User = Depends(current_user)) -> User:
    if user.role != "hkd" or not user.business_id:
        raise HTTPException(403, "Chỉ dành cho hộ kinh doanh")
    return user


def current_bank(user: User = Depends(current_user)) -> User:
    if user.role != "bank" or not user.bank_id:
        raise HTTPException(403, "Chỉ dành cho cán bộ ngân hàng")
    return user


def user_out(u: User) -> dict:
    d = {"id": u.id, "email": u.email, "role": u.role, "name": u.name}
    if u.business_id:
        d["business_id"] = u.business_id
    if u.bank_id:
        d["bank_id"] = u.bank_id
    return d
