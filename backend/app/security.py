import os
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import hashlib
from .db import get_db, DATABASE_URL
from .models import User

_DEV_SECRET = "dev-secret-change-me-trustledger-v2-32bytes"


def _load_secret() -> str:
    s = os.getenv("JWT_SECRET") or ""
    if len(s) >= 32:
        return s
    url = os.getenv("DATABASE_URL") or DATABASE_URL
    if url.startswith("sqlite") and not os.getenv("VERCEL"):
        return _DEV_SECRET  # chỉ dùng khi chạy máy cá nhân
    if not url.startswith("sqlite") and "@" in url:
        # Chưa đặt JWT_SECRET: dẫn xuất từ chuỗi kết nối CSDL (bí mật, không nằm trong repo) để không dùng khóa công khai
        print("[security] Cảnh báo: chưa đặt JWT_SECRET (>=32 ký tự); dùng khóa dẫn xuất.", flush=True)
        return hashlib.sha256(("trustledger-jwt|" + url).encode()).hexdigest()
    # Không làm sập web: dùng khóa dẫn xuất tạm (kém an toàn) và cảnh báo — nên đặt JWT_SECRET thật
    print("[security] CẢNH BÁO: thiếu JWT_SECRET và DATABASE_URL; dùng khóa tạm chỉ cho demo.", flush=True)
    return hashlib.sha256(("trustledger-demo|" + os.getenv("VERCEL_PROJECT_ID", "local")).encode()).hexdigest()


SECRET = _load_secret()
bearer = HTTPBearer(auto_error=False)


def hash_pw(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


def verify_pw(p: str, h: str) -> bool:
    try:
        return bcrypt.checkpw(p.encode(), h.encode())
    except Exception:
        return False


def make_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user.id), "role": user.role, "iat": now, "exp": now + timedelta(hours=12)}, SECRET, algorithm="HS256")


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
    if data.get("role") != user.role:
        raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn")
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
