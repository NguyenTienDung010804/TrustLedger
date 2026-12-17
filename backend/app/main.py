import logging
import os
import re
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from .db import Base, engine, SessionLocal, ensure_schema, migrate, DATABASE_URL
from . import models  # noqa
from .seed import seed
from .routers import auth, hkd, bank, public, agents
from .errors import request_lang, translate, FIELD_EN

log = logging.getLogger("trustledger")
_BOOTED = False


def boot():
    """Khởi tạo CSDL đúng 1 lần mỗi tiến trình (dùng chung cho uvicorn và Vercel)."""
    global _BOOTED
    if _BOOTED:
        return
    _BOOTED = True
    try:
        from .demo_db import restore
        # Khởi động lạnh: chép CSDL demo dựng sẵn (vài ms) thay vì sinh hàng nghìn giao dịch; seed() bên dưới khi đó chỉ kiểm tra rồi thoát
        restored = DATABASE_URL.startswith("sqlite") and restore(DATABASE_URL)
        ensure_schema()
        if not (os.getenv("SKIP_MIGRATE") == "1" and not DATABASE_URL.startswith("sqlite")):
            Base.metadata.create_all(engine)
            if not restored:  # tệp dựng sẵn đã migrate sẵn
                migrate()
        with SessionLocal() as db:
            seed(db)
            from .seed import seed_cic
            seed_cic(db)
        _warm_async()
    except Exception as e:  # không làm sập app; chỉ ghi log (đã che mật khẩu)
        err = re.sub(r"://[^@]*@", "://***@", f"{type(e).__name__}: {e}")[:400]
        os.environ["BOOT_ERROR"] = err
        print(f"[boot] BOOT_ERROR {err}", flush=True)


def _warm_async():
    """Tính sẵn hộ chiếu + gợi ý cho các tài khoản demo ở luồng nền (chỉ khi WARM_CACHE=1 hoặc trên Vercel),
    để lần mở trang đầu tiên sau khởi động lạnh lấy ngay từ bộ đệm."""
    if os.getenv("WARM_CACHE", "1" if os.getenv("VERCEL") else "0") != "1":
        return
    import threading

    def run():
        try:
            from .seed import PROFILES, demo_email
            from .models import User
            from .services import analytics as A, passport as PS
            with SessionLocal() as db:
                for k in PROFILES:
                    u = db.query(User).filter_by(email=demo_email(k)).first()
                    if not u or not u.business_id:
                        continue
                    c = A.ctx(db, u.business_id)
                    cx = PS.load_ctx(db, u.business_id)
                    for lang in ("vi", "en"):
                        PS.cached_core_and_suggest(*c, cx, lang)
        except Exception as e:
            print(f"[warm] {type(e).__name__}: {e}", flush=True)
    threading.Thread(target=run, daemon=True).start()


@asynccontextmanager
async def lifespan(app):
    boot()
    yield


app = FastAPI(title="TrustLedger v2", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["*"], allow_headers=["*"], allow_credentials=True)

FIELD_VI = {"email": "Email", "password": "Mật khẩu", "name": "Họ tên", "business_name": "Tên cơ sở kinh doanh",
            "tax_code": "Mã số thuế", "industry_group": "Nhóm ngành", "agree": "Đồng ý điều khoản", "bank_id": "Ngân hàng",
            "scopes": "Phạm vi chia sẻ", "purpose": "Mục đích", "days": "Thời hạn", "loan_amount": "Số tiền vay",
            "months": "Kỳ hạn (tháng)", "rate_pct": "Lãi suất", "messages": "Tin nhắn", "content": "Nội dung tin nhắn",
            "role": "Vai trò tin nhắn", "items": "Danh sách giao dịch", "amount": "Số tiền", "date": "Ngày",
            "direction": "Loại thu/chi", "description": "Mô tả", "category": "Danh mục", "file": "Tệp", "image": "Ảnh",
            "year": "Năm", "quarter": "Quý", "opening_balance": "Số dư đầu kỳ", "page": "Trang"}


@app.exception_handler(RequestValidationError)
async def _validation(request: Request, exc: RequestValidationError):
    errs = exc.errors()
    lang = request_lang(request)
    fields = []
    for e in errs:
        loc = [str(x) for x in e.get("loc", []) if not isinstance(x, int) and x not in ("body", "query", "path")]
        if lang == "en":
            f = FIELD_EN.get(loc[-1], loc[-1]) if loc else "request"
        else:
            f = FIELD_VI.get(loc[-1], loc[-1]) if loc else "yêu cầu"
        if f not in fields:
            fields.append(f)
    clean = [{"loc": e.get("loc"), "type": e.get("type")} for e in errs]
    head = "Invalid input: " if lang == "en" else "Dữ liệu không hợp lệ: "
    return JSONResponse(status_code=422, content={"detail": head + ", ".join(fields or ["request" if lang == "en" else "yêu cầu"]), "errors": clean})


@app.exception_handler(StarletteHTTPException)
async def _http(request: Request, exc: StarletteHTTPException):
    d = exc.detail
    if exc.status_code == 404 and d in (None, "Not Found"):
        d = "Không tìm thấy"
    elif exc.status_code == 405:
        d = "Phương thức không hỗ trợ"
    return JSONResponse(status_code=exc.status_code, content={"detail": translate(d, request_lang(request))},
                        headers=getattr(exc, "headers", None))


@app.exception_handler(Exception)
async def _any(request: Request, exc: Exception):
    print("[error] " + "".join(traceback.format_exception(exc))[-2000:], flush=True)
    return JSONResponse(status_code=500, content={"detail": translate("Hệ thống đang bận, vui lòng thử lại", request_lang(request))})


API_HEADERS = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "strict-origin-when-cross-origin",
               "Cache-Control": "no-store", "X-Robots-Tag": "noindex", "Cross-Origin-Resource-Policy": "same-origin",
               "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'"}


@app.middleware("http")
async def _security_headers(request: Request, call_next):
    resp = await call_next(request)
    for k, v in API_HEADERS.items():
        if k == "Cache-Control" and k.lower() in resp.headers:
            continue  # giữ chính sách cache riêng nếu endpoint đã đặt
        resp.headers.setdefault(k, v)
    return resp


@app.middleware("http")
async def _etag(request: Request, call_next):
    """ETag + 304 cho GET công khai có Cache-Control public (không áp cho dữ liệu cần đăng nhập, vốn là no-store)."""
    resp = await call_next(request)
    if request.method != "GET" or resp.status_code != 200 or not resp.headers.get("cache-control", "").startswith("public"):
        return resp
    import hashlib
    from fastapi.responses import Response
    body = b"".join([c async for c in resp.body_iterator])
    tag = 'W/"' + hashlib.sha1(body).hexdigest()[:20] + '"'
    hdrs = {k: v for k, v in resp.headers.items() if k.lower() != "content-length"}
    hdrs["ETag"] = tag
    if tag in (request.headers.get("if-none-match") or ""):
        return Response(status_code=304, headers=hdrs)
    return Response(content=body, status_code=200, headers=hdrs, media_type=resp.media_type)


# Nén JSON lớn (giao dịch, hộ chiếu): thêm sau cùng nên bọc ngoài cùng
from starlette.middleware.gzip import GZipMiddleware  # noqa: E402
app.add_middleware(GZipMiddleware, minimum_size=1000)

for r in (auth.router, hkd.router, bank.router, public.router, agents.router):
    app.include_router(r, prefix="/api/v1")


@app.get("/api/v1/ping", include_in_schema=False)
def ping():
    """Đánh thức function, không chạm DB."""
    from starlette.responses import Response as R
    return R(content="{\"ok\":true}", media_type="application/json", headers={"Cache-Control": "no-store"})
