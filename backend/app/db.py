import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{BASE / 'trustledger.db'}"
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    # Serverless + Supabase pooler: không giữ pool, tắt prepared statements (transaction mode)
    from sqlalchemy.pool import NullPool
    engine = create_engine(DATABASE_URL, poolclass=NullPool, pool_pre_ping=True, connect_args={"prepare_threshold": None})
    # Thử kết nối 1 lần; lỗi (sai mật khẩu, mạng) thì quay về SQLite tạm để web vẫn chạy
    try:
        with engine.connect() as _c:
            _c.execute(text("select 1"))
    except Exception as e:
        import re
        os.environ["BOOT_ERROR"] = re.sub(r"://[^@]*@", "://***@", f"{type(e).__name__}: {e}")[:400]
        DATABASE_URL = "sqlite:////tmp/trustledger.db"
        engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


# Postgres: đặt mọi bảng vào schema riêng (mặc định "trustledger") để dùng chung project Supabase an toàn
SCHEMA = None if DATABASE_URL.startswith("sqlite") else (os.getenv("DB_SCHEMA") or "trustledger")


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA)


def ensure_schema():
    if SCHEMA:
        with engine.begin() as c:
            c.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
