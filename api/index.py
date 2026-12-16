# Vercel serverless entry: khởi tạo CSDL 1 lần khi khởi động lạnh (cùng hàm boot với uvicorn).
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/trustledger.db")
from app.main import app, boot  # noqa: E402

boot()
