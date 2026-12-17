from fastapi import APIRouter, Depends, HTTPException, Request, Query, UploadFile, File
from sqlalchemy.orm import Session
from ..db import get_db
from ..services import passport as PS
from .. import ratelimit as RL

router = APIRouter()
LIMIT, WINDOW = 30, 60.0


def _rate(request: Request, db=None):
    RL.hit(db, request, "verify", LIMIT, WINDOW, message="Quá nhiều yêu cầu xác minh, vui lòng thử lại sau")


@router.get("/verify/{doc_id}")
def verify(doc_id: str, request: Request, copy: int | None = Query(None, ge=1, le=100000), db: Session = Depends(get_db)):
    """Công khai, không cần đăng nhập: chỉ trả dữ liệu tối thiểu để đối chiếu tài liệu (và bản sao nếu có ?copy=n)."""
    _rate(request, db)
    did = doc_id.strip().upper()[:32]
    r = PS.verify(db, did, copy) if len(doc_id) <= 32 else None
    return r or {"valid": False, "status": "unknown", "id": did, "issued_to": None, "copy_no": None, "copy_issued_at": None,
                 "pdf_sha256": None, "copies_issued": 0, "business_name_masked": None, "issued_at": None, "valid_until": None,
                 "sha256": None, "grade": None, "revoked": False, "expired": None, "model_version": None,
                 "methodology_version": None, "supersedes": None, "superseded_by": None}


MAX_PDF = 10 * 1024 * 1024


@router.post("/verify/{doc_id}/check")
async def verify_check(doc_id: str, request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Tải tệp PDF lên: máy chủ tính SHA-256 của tệp và so với SHA-256 đã lưu khi cấp từng bản sao."""
    _rate(request, db)
    if len(doc_id) > 32:
        raise HTTPException(404, "Không tìm thấy tài liệu")
    data = await file.read(MAX_PDF + 1)
    if len(data) > MAX_PDF:
        raise HTTPException(413, "Tệp quá lớn (tối đa 10 MB)")
    if not data.startswith(b"%PDF"):
        raise HTTPException(422, "Tệp không phải PDF")
    return PS.check_pdf(db, doc_id.strip().upper(), data)
