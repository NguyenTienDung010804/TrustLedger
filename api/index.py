# Vercel serverless entry: SQLite trong /tmp, tự seed khi khởi động lạnh (dữ liệu demo, reset định kỳ).
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/trustledger.db")
from app.main import app  # noqa: E402
from app.db import Base, engine, SessionLocal, ensure_schema  # noqa: E402
from app.seed import seed  # noqa: E402

try:
    ensure_schema()
    Base.metadata.create_all(engine)
    with SessionLocal() as _db:
        seed(_db)
except Exception as e:  # không làm sập function; /health sẽ báo lỗi (đã che mật khẩu)
    import re
    os.environ["BOOT_ERROR"] = re.sub(r"://[^@]*@", "://***@", f"{type(e).__name__}: {e}")[:400]
