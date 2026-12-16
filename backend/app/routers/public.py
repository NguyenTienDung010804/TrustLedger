import time
from collections import defaultdict, deque
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ..db import get_db
from ..services import passport as PS

router = APIRouter()
_HITS: dict[str, deque] = defaultdict(deque)
LIMIT, WINDOW = 30, 60.0


def _rate(request: Request):
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
    now = time.monotonic()
    q = _HITS[ip]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        raise HTTPException(429, "Quá nhiều yêu cầu xác minh, vui lòng thử lại sau")
    q.append(now)
    if len(_HITS) > 10000:
        _HITS.clear()


@router.get("/verify/{doc_id}")
def verify(doc_id: str, request: Request, db: Session = Depends(get_db)):
    """Công khai, không cần đăng nhập: chỉ trả dữ liệu tối thiểu để đối chiếu tài liệu."""
    _rate(request)
    did = doc_id.strip().upper()[:32]
    r = PS.verify(db, did) if len(doc_id) <= 32 else None
    return r or {"valid": False, "id": did, "business_name_masked": None, "issued_at": None, "valid_until": None,
                 "sha256": None, "grade": None, "revoked": False, "expired": None, "model_version": None}
