"""Giới hạn tần suất đơn giản, chạy được trên serverless.

Hai lớp: bộ đếm trong bộ nhớ (chặn nhanh trong cùng instance) và bảng rate_hits trong CSDL (dùng chung mọi instance,
cửa sổ cố định). Lỗi CSDL không làm hỏng yêu cầu: khi đó chỉ còn lớp trong bộ nhớ."""
import os
import random
import time
from collections import defaultdict, deque
from datetime import timedelta
from fastapi import HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError
from .models import RateHit, now_utc

_MEM: dict[str, deque] = defaultdict(deque)


def _scale() -> float:
    try:
        return max(float(os.getenv("RATE_LIMIT_SCALE") or 1), 0.01)
    except ValueError:
        return 1.0


def client_ip(request: Request) -> str:
    h = request.headers
    ip = h.get("x-vercel-forwarded-for") or h.get("x-real-ip") or (h.get("x-forwarded-for") or "").split(",")[0]
    ip = (ip or (request.client.host if request.client else "") or "unknown").strip()
    return ip[:64]


def _mem_hit(key: str, limit: int, window: float) -> bool:
    now = time.monotonic()
    q = _MEM[key]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    if len(_MEM) > 20000:
        _MEM.clear()
    return True


def _db_hit(db, key: str, limit: int, window: float) -> bool:
    now = now_utc()
    slot = int(time.time() // window)
    k = f"{key}|{slot}"[:200]
    try:
        r = db.get(RateHit, k)
        if r is None:
            r = RateHit(key=k, count=0, expires_at=now + timedelta(seconds=window))
            db.add(r)
        r.count += 1
        ok = r.count <= limit
        if random.random() < 0.02:
            db.query(RateHit).filter(RateHit.expires_at < now).delete(synchronize_session=False)
        db.commit()
        return ok
    except SQLAlchemyError:
        db.rollback()
        return True


def hit(db, request: Request | None, bucket: str, limit: int, window_s: float, ident: str | None = None,
        message: str = "Quá nhiều yêu cầu, vui lòng thử lại sau"):
    """Ném 429 nếu vượt giới hạn. ident mặc định là IP người gọi."""
    limit = max(int(limit * _scale()), 1)
    who = ident if ident is not None else (client_ip(request) if request is not None else "unknown")
    key = f"{bucket}:{who}"
    ok = _mem_hit(key, limit, window_s)
    if ok and db is not None:
        ok = _db_hit(db, key, limit, window_s)
    if not ok:
        raise HTTPException(429, message, headers={"Retry-After": str(int(window_s))})


def blocked(db, bucket: str, ident: str, limit: int, window_s: float) -> bool:
    """Chỉ đọc (không tăng): đã vượt giới hạn chưa."""
    limit = max(int(limit * _scale()), 1)
    key = f"{bucket}:{ident}"
    now = time.monotonic()
    if len([t for t in _MEM.get(key, ()) if now - t <= window_s]) >= limit:
        return True
    if db is None:
        return False
    try:
        r = db.get(RateHit, f"{key}|{int(time.time() // window_s)}"[:200])
        return bool(r and r.count >= limit)
    except SQLAlchemyError:
        db.rollback()
        return False


def reset():
    _MEM.clear()
