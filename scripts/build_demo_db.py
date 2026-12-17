"""Dựng CSDL demo dựng sẵn: backend/app/assets/demo.db (chạy lại khi đổi seed.py hoặc models.py).
Chạy: backend/.venv/bin/python scripts/build_demo_db.py"""
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "backend", "app", "assets", "demo.db")
TMP = OUT + ".build"
if os.path.exists(TMP):
    os.remove(TMP)
os.environ["DATABASE_URL"] = f"sqlite:///{TMP}"
os.environ["DEMO_PREBUILT"] = "0"
sys.path.insert(0, os.path.join(ROOT, "backend"))
from app.demo_db import build  # noqa: E402

build(TMP)
os.replace(TMP, OUT)
print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB)")
