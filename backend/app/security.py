import os
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import hashlib
import hmac
import secrets
from .db import get_db, DATABASE_URL
from .models import User

_DEV_SECRET = "dev-secret-change-me-trustledger-v2-32bytes"


def _load_secret() -> str:
    """JWT_SECRET (>= 32 ký tự) bắt buộc khi triển khai. Không bao giờ dùng khóa suy ra từ chuỗi công khai."""
    s = os.getenv("JWT_SECRET") or ""
    if len(s) >= 32:
        return s
    url = os.getenv("DATABASE_URL") or DATABASE_URL
    if url.startswith("sqlite") and not os.getenv("VERCEL"):
        return _DEV_SECRET  # chỉ dùng khi chạy máy cá nhân
    if not url.startswith("sqlite") and "@" in url:
        # Dẫn xuất HMAC từ chuỗi kết nối CSDL (chứa mật khẩu, không nằm trong repo); vẫn nên đặt JWT_SECRET riêng
        print("[security] Cảnh báo: chưa đặt JWT_SECRET (>=32 ký tự); dùng khóa dẫn xuất từ cấu hình bí mật.", flush=True)
        return hmac.new(url.encode(), b"trustledger-jwt-v2", hashlib.sha256).hexdigest()
    # Triển khai mà thiếu cả hai: dùng khóa ngẫu nhiên theo tiến trình (không ai đoán được; phiên hết hạn khi khởi động lại)
    print("[security] CẢNH BÁO: thiếu JWT_SECRET; dùng khóa ngẫu nhiên tạm thời. Hãy đặt JWT_SECRET.", flush=True)
    return secrets.token_hex(32)


SECRET = _load_secret()
bearer = HTTPBearer(auto_error=False)


def hash_pw(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()


# Băm giả để thời gian phản hồi giống nhau khi email không tồn tại (chống dò tài khoản qua thời gian)
DUMMY_HASH = bcrypt.hashpw(b"trustledger-dummy-password", bcrypt.gensalt()).decode()


def pw_too_long(p: str) -> bool:
    return len(p.encode()) > 72


def verify_pw(p: str, h: str) -> bool:
    try:
        if pw_too_long(p):
            return False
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
